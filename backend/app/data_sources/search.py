import logging

import httpx

logger = logging.getLogger(__name__)

SEARCH_TIMEOUT_SECONDS = 10.0
SEARCH_RESULTS_LIMIT = 5


class SerpApiNewsSearch:
    """Live web search for news, via SerpApi's Google News engine.

    Unlike LiveNewsSource (a fixed set of RSS feeds), this answers an
    arbitrary query - "IPOs opening this week in the Indian market" has no
    single RSS article, but a search for it does.
    """

    def __init__(self, api_key: str):
        self._api_key = api_key

    def fetch(self, query: str) -> dict:
        try:
            response = httpx.get(
                "https://serpapi.com/search.json",
                params={"engine": "google_news", "q": query, "api_key": self._api_key},
                timeout=SEARCH_TIMEOUT_SECONDS,
            )
            response.raise_for_status()
            data = response.json()
        except Exception as exc:
            # Log only the exception type, never str(exc): a request error
            # can embed the full request URL, which carries the API key as
            # a query parameter.
            logger.warning("SerpApi news search failed (%s), returning no results", type(exc).__name__)
            return {"articles": [], "source": "search_error"}

        articles = [
            {
                "title": item.get("title", ""),
                "summary": item.get("snippet") or "",
                "source_name": (item.get("source") or {}).get("name", ""),
            }
            for item in data.get("news_results", [])[:SEARCH_RESULTS_LIMIT]
        ]
        return {"articles": articles, "source": "serpapi"}
