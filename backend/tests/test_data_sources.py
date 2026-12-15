import httpx

from app.data_sources.weather import LiveWeatherSource, MockWeatherSource
from app.data_sources.news import DEFAULT_FEEDS, LiveNewsSource, MockNewsSource
from app.data_sources.calendar import EVENT_TEMPLATES, MockCalendarSource
from app.data_sources.factory import make_weather_source
from app.config import Settings


def test_mock_weather_source_returns_valid_shape():
    result = MockWeatherSource().fetch(city="New York")
    assert result["source"] == "mock"
    assert "summary" in result and "New York" in result["summary"]


def test_mock_calendar_source_returns_one_to_three_events_with_titles_and_times():
    result = MockCalendarSource().fetch()
    events = result["events"]
    assert 1 <= len(events) <= 3
    titles = {t["title"] for t in EVENT_TEMPLATES}
    for event in events:
        assert event["title"] in titles
        assert "time" in event and event["time"]


def test_mock_calendar_source_varies_across_calls():
    results = {
        tuple((e["title"], e["time"]) for e in MockCalendarSource().fetch()["events"])
        for _ in range(30)
    }
    assert len(results) > 1


def test_mock_calendar_source_tags_every_event_with_a_type():
    # compose_brief needs to tell a meeting from a personal reminder (e.g.
    # "dentist appointment") to mention each the right way.
    valid_types = {"meeting", "routine", "reminder", "personal"}
    for _ in range(20):
        for event in MockCalendarSource().fetch()["events"]:
            assert event["type"] in valid_types


def test_mock_calendar_source_meeting_events_include_who_and_where():
    meeting_templates = {t["title"] for t in EVENT_TEMPLATES if t["type"] == "meeting"}
    assert meeting_templates, "fixture must include at least one meeting-type event"
    for _ in range(50):
        for event in MockCalendarSource().fetch()["events"]:
            if event["title"] in meeting_templates:
                assert event["with"]
                assert event["location"]


def test_factory_picks_mock_without_key(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    monkeypatch.delenv("OPENWEATHER_API_KEY", raising=False)
    settings = Settings(_env_file=None)
    source = make_weather_source(settings)
    result = source.fetch(city="Boston")
    assert result["source"] == "mock"


def test_mock_news_source_never_empty_for_unmatched_interest():
    result = MockNewsSource().fetch(interests=["underwater basket weaving"])
    assert result["source"] == "mock"
    assert len(result["articles"]) > 0


def test_live_weather_source_never_logs_api_key_on_failure(monkeypatch, caplog):
    secret_key = "super-secret-openweather-key"

    def fake_get(*args, **kwargs):
        request = httpx.Request(
            "GET",
            "https://api.openweathermap.org/data/2.5/weather",
            params={"appid": secret_key},
        )
        response = httpx.Response(401, request=request, text="Invalid API key")
        response.raise_for_status()

    monkeypatch.setattr(httpx, "get", fake_get)

    with caplog.at_level("WARNING"):
        result = LiveWeatherSource(api_key=secret_key).fetch(city="Boston")

    assert result["source"] == "mock"
    assert secret_key not in caplog.text


def test_live_news_source_fetches_with_timeout_and_skips_a_hanging_feed(monkeypatch):
    good_rss = b"""<?xml version="1.0"?>
    <rss><channel>
      <item><title>New AI model released</title><description>AI breakthrough story</description></item>
    </channel></rss>"""

    def fake_get(url, timeout=None):
        assert timeout is not None, "feed fetches must pass an explicit timeout"
        if "bbci" in url:
            raise httpx.TimeoutException("simulated hang")
        response = httpx.Response(200, content=good_rss, request=httpx.Request("GET", url))
        return response

    monkeypatch.setattr(httpx, "get", fake_get)

    result = LiveNewsSource().fetch(interests=["ai"])
    assert result["source"] == "live"
    assert any("AI model" in a["title"] for a in result["articles"])


def test_live_news_source_fetches_feeds_concurrently_not_sequentially(monkeypatch):
    import time

    good_rss = b"""<?xml version="1.0"?>
    <rss><channel>
      <item><title>New AI model released</title><description>AI breakthrough story</description></item>
    </channel></rss>"""

    def fake_get(url, timeout=None):
        time.sleep(0.3)
        return httpx.Response(200, content=good_rss, request=httpx.Request("GET", url))

    monkeypatch.setattr(httpx, "get", fake_get)

    start = time.monotonic()
    LiveNewsSource().fetch(interests=["ai"])
    elapsed = time.monotonic() - start

    # 3 feeds at 0.3s each: ~0.9s+ if sequential, ~0.3-0.5s if concurrent.
    assert elapsed < 0.7, f"feeds were fetched sequentially (took {elapsed:.2f}s)"


def test_default_feeds_do_not_include_dead_reuters_feed():
    assert not any("reuters" in feed for feed in DEFAULT_FEEDS)


def test_default_feeds_include_india_coverage():
    # The original 3 feeds (BBC/Guardian world, TechCrunch) never match
    # interests like "indian politics" or "stock market" - add sources
    # that actually cover India so those interests can surface real
    # articles instead of silently falling back to generic mock ones.
    assert any("timesofindia" in feed for feed in DEFAULT_FEEDS)
    assert any("moneycontrol" in feed for feed in DEFAULT_FEEDS)


def test_live_news_source_strips_html_from_summary(monkeypatch):
    html_rss = b"""<?xml version="1.0"?>
    <rss><channel>
      <item>
        <title>New AI model released</title>
        <description>&lt;p&gt;An &lt;b&gt;AI&lt;/b&gt; breakthrough &lt;script&gt;alert(1)&lt;/script&gt; story.&lt;/p&gt;</description>
      </item>
    </channel></rss>"""

    def fake_get(url, timeout=None):
        return httpx.Response(200, content=html_rss, request=httpx.Request("GET", url))

    monkeypatch.setattr(httpx, "get", fake_get)

    result = LiveNewsSource().fetch(interests=["ai"])
    summary = result["articles"][0]["summary"]
    assert "<" not in summary and ">" not in summary
    assert "AI" in summary
