import logging
from typing import List

import feedparser

logger = logging.getLogger(__name__)

DEFAULT_FEEDS = [
    "http://feeds.bbci.co.uk/news/world/rss.xml",
    "http://feeds.reuters.com/reuters/topNews",
    "https://techcrunch.com/feed/",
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


class LiveNewsSource:
    def fetch(self, interests: List[str]) -> dict:
        matched = []
        try:
            for feed_url in DEFAULT_FEEDS:
                parsed = feedparser.parse(feed_url)
                if parsed.bozo and not parsed.entries:
                    continue
                for entry in parsed.entries[:20]:
                    title = entry.get("title", "")
                    summary = entry.get("summary", "")
                    text = f"{title} {summary}".lower()
                    for interest in interests:
                        if interest.lower() in text:
                            matched.append({"title": title, "summary": summary, "interest": interest})
                            break
        except Exception as exc:
            logger.warning("News feed fetch failed (%s), falling back to mock", exc)

        if not matched:
            return MockNewsSource().fetch(interests)

        return {"articles": matched[:5], "source": "live"}
