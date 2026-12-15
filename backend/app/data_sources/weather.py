import logging
from typing import Optional

import httpx

logger = logging.getLogger(__name__)

_MOCK_CONDITION = "partly cloudy"
_MOCK_TEMP_C = 22.0


def _mock_result(city: Optional[str], lat: Optional[float], lon: Optional[float]) -> dict:
    label = city or f"({lat}, {lon})"
    return {
        "location": label,
        "condition": _MOCK_CONDITION,
        "temp_c": _MOCK_TEMP_C,
        "summary": f"Partly cloudy, {_MOCK_TEMP_C}°C in {label} (mock data)",
        "source": "mock",
    }


class MockWeatherSource:
    def fetch(
        self,
        city: Optional[str] = None,
        lat: Optional[float] = None,
        lon: Optional[float] = None,
    ) -> dict:
        return _mock_result(city, lat, lon)


class LiveWeatherSource:
    def __init__(self, api_key: str):
        self._api_key = api_key

    def fetch(
        self,
        city: Optional[str] = None,
        lat: Optional[float] = None,
        lon: Optional[float] = None,
    ) -> dict:
        params = {"appid": self._api_key, "units": "metric"}
        if city:
            params["q"] = city
        else:
            params["lat"] = lat
            params["lon"] = lon

        try:
            resp = httpx.get(
                "https://api.openweathermap.org/data/2.5/weather",
                params=params,
                timeout=5.0,
            )
            resp.raise_for_status()
            data = resp.json()
            condition = data["weather"][0]["description"]
            temp_c = data["main"]["temp"]
            location = data.get("name") or city or f"({lat}, {lon})"
            return {
                "location": location,
                "condition": condition,
                "temp_c": temp_c,
                "summary": f"{condition}, {temp_c}°C in {location}",
                "source": "live",
            }
        except Exception as exc:
            # Log only the exception type, never str(exc): httpx's
            # HTTPStatusError message includes the full request URL, which
            # carries the API key as a query parameter.
            logger.warning(
                "Live weather fetch failed (%s), falling back to mock",
                type(exc).__name__,
            )
            return _mock_result(city, lat, lon)
