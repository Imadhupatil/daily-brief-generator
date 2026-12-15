import html
import logging
import re
from concurrent.futures import ThreadPoolExecutor
from typing import List, Optional

import feedparser
import httpx

logger = logging.getLogger(__name__)

_HTML_TAG_RE = re.compile(r"<[^>]+>")


def _strip_html(text: str) -> str:
    # RSS summary/description fields are frequently HTML and are fed
    # verbatim into an LLM prompt downstream; stripping tags (and
    # unescaping entities) reduces the surface for hidden markup or
    # script content to influence prompt parsing.
    return html.unescape(_HTML_TAG_RE.sub(" ", text)).strip()

FEED_FETCH_TIMEOUT_SECONDS = 5.0

DEFAULT_FEEDS = [
    "http://feeds.bbci.co.uk/news/world/rss.xml",
    "https://www.theguardian.com/world/rss",
    "https://techcrunch.com/feed/",
    # India-specific coverage: general/politics (timesofindia) and markets
    # (moneycontrol), so interests like "indian politics" or "stock market"
    # can match real articles instead of falling back to generic mock ones.
    "https://timesofindia.indiatimes.com/rssfeedstopstories.cms",
    "https://www.moneycontrol.com/rss/MCtopnews.xml",
]

_MOCK_ARTICLES = [
    {"title": "Markets steady as rate decision looms", "summary": "Mock summary of a markets story.", "interest": "business"},
    {"title": "New AI model released by major lab", "summary": "Mock summary of a tech story.", "interest": "technology"},
    {"title": "Local team wins championship opener", "summary": "Mock summary of a sports story.", "interest": "sports"},
]


class MockNewsSource:
    def fetch(self, interests: List[str]) -> dict:
        wanted = [i.lower() for i in interests]
        matched = [a for a in _MOCK_ARTICLES if a["interest"] in wanted]
        articles = matched or _MOCK_ARTICLES
        return {"articles": articles, "source": "mock"}


def _fetch_feed(feed_url: str) -> Optional[list]:
    try:
        response = httpx.get(feed_url, timeout=FEED_FETCH_TIMEOUT_SECONDS)
        response.raise_for_status()
        parsed = feedparser.parse(response.content)
    except Exception as exc:
        # A timeout, DNS failure, or dead feed must not hang or abort the
        # whole fetch - one bad feed is skipped, not fatal.
        logger.warning(
            "News feed fetch failed for %s (%s), skipping",
            feed_url,
            type(exc).__name__,
        )
        return None

    if parsed.bozo and not parsed.entries:
        return None
    return parsed.entries[:20]


class LiveNewsSource:
    def fetch(self, interests: List[str]) -> dict:
        # Feeds are independent of each other, so fetch them concurrently
        # rather than paying each feed's network latency one after another.
        with ThreadPoolExecutor(max_workers=len(DEFAULT_FEEDS)) as pool:
            all_entries = pool.map(_fetch_feed, DEFAULT_FEEDS)

        matched = []
        for entries in all_entries:
            if not entries:
                continue
            for entry in entries:
                title = _strip_html(entry.get("title", ""))
                summary = _strip_html(entry.get("summary", ""))
                text = f"{title} {summary}".lower()
                for interest in interests:
                    if interest.lower() in text:
                        matched.append({"title": title, "summary": summary, "interest": interest})
                        break

        if not matched:
            return MockNewsSource().fetch(interests)

        return {"articles": matched[:5], "source": "live"}
