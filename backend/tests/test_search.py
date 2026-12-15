import httpx

from app.data_sources.search import SerpApiNewsSearch


def test_serpapi_news_search_returns_matching_articles(monkeypatch):
    def fake_get(*args, **kwargs):
        request = httpx.Request("GET", "https://serpapi.com/search.json")
        payload = {
            "news_results": [
                {
                    "title": "India's IPO rush shifts into high gear",
                    "snippet": "Six issues line up for one day",
                    "source": {"name": "Reuters"},
                },
                {"title": "IPO Calendar: this week's mainboard issues", "source": {"name": "ET"}},
            ]
        }
        return httpx.Response(200, request=request, json=payload)

    monkeypatch.setattr(httpx, "get", fake_get)

    result = SerpApiNewsSearch(api_key="test-key").fetch("IPOs opening this week in Indian market")

    assert result["source"] == "serpapi"
    assert len(result["articles"]) == 2
    assert result["articles"][0]["title"] == "India's IPO rush shifts into high gear"
    assert result["articles"][0]["summary"] == "Six issues line up for one day"
    assert result["articles"][0]["source_name"] == "Reuters"


def test_serpapi_news_search_returns_empty_articles_when_nothing_found(monkeypatch):
    def fake_get(*args, **kwargs):
        request = httpx.Request("GET", "https://serpapi.com/search.json")
        return httpx.Response(200, request=request, json={"news_results": []})

    monkeypatch.setattr(httpx, "get", fake_get)

    result = SerpApiNewsSearch(api_key="test-key").fetch("a query with no results")

    assert result["articles"] == []


def test_serpapi_news_search_never_logs_api_key_on_failure(monkeypatch, caplog):
    secret_key = "super-secret-serpapi-key"

    def fake_get(*args, **kwargs):
        request = httpx.Request(
            "GET", "https://serpapi.com/search.json", params={"api_key": secret_key}
        )
        response = httpx.Response(401, request=request, text="Invalid API key")
        response.raise_for_status()

    monkeypatch.setattr(httpx, "get", fake_get)

    with caplog.at_level("WARNING"):
        result = SerpApiNewsSearch(api_key=secret_key).fetch("anything")

    assert result["articles"] == []
    assert secret_key not in caplog.text
