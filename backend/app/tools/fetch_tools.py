from typing import List, Optional

from langchain_core.tools import tool

from app.config import Settings
from app.data_sources.factory import make_weather_source, make_news_source


def build_fetch_tools(settings: Settings) -> list:
    weather_source = make_weather_source(settings)
    news_source = make_news_source(settings)

    @tool
    def get_weather(
        city: Optional[str] = None,
        lat: Optional[float] = None,
        lon: Optional[float] = None,
    ) -> dict:
        """Fetch current weather conditions for a location, given either a city
        name or lat/lon coordinates. Returns live data when configured, otherwise
        deterministic mock data."""
        return weather_source.fetch(city=city, lat=lat, lon=lon)

    @tool
    def get_news(interests: List[str]) -> dict:
        """Fetch recent news headlines matching the user's interests. Falls back
        to deterministic mock articles if feeds are unreachable or unmatched."""
        return news_source.fetch(interests=interests)

    return [get_weather, get_news]
