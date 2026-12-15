from app.config import Settings
from app.data_sources.protocols import DataSource
from app.data_sources.weather import LiveWeatherSource, MockWeatherSource
from app.data_sources.news import LiveNewsSource


def make_weather_source(settings: Settings) -> DataSource:
    if settings.openweather_api_key:
        return LiveWeatherSource(api_key=settings.openweather_api_key)
    return MockWeatherSource()


def make_news_source(settings: Settings) -> DataSource:
    return LiveNewsSource()
