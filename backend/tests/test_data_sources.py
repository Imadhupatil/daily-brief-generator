from app.data_sources.weather import MockWeatherSource
from app.data_sources.news import MockNewsSource
from app.data_sources.factory import make_weather_source
from app.config import Settings


def test_mock_weather_source_returns_valid_shape():
    result = MockWeatherSource().fetch(city="New York")
    assert result["source"] == "mock"
    assert "summary" in result and "New York" in result["summary"]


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
