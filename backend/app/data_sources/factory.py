from typing import Optional

from app.config import Settings
from app.data_sources.protocols import DataSource
from app.data_sources.weather import LiveWeatherSource, MockWeatherSource
from app.data_sources.news import LiveNewsSource
from app.data_sources.search import SerpApiNewsSearch


def make_weather_source(settings: Settings) -> DataSource:
    if settings.openweather_api_key:
        return LiveWeatherSource(api_key=settings.openweather_api_key)
    return MockWeatherSource()


def make_news_source(settings: Settings) -> DataSource:
    return LiveNewsSource()


def make_search_source(settings: Settings) -> Optional[SerpApiNewsSearch]:
    if settings.serpapi_api_key:
        return SerpApiNewsSearch(api_key=settings.serpapi_api_key)
    return None
