from typing import List, Optional

from pydantic import BaseModel, field_validator


class BriefRequest(BaseModel):
    user_name: Optional[str] = None
    location: dict
    timezone: Optional[str] = None
    interests: List[str]
    tone: str = "professional"
    calendar_events: Optional[List[dict]] = None

    @field_validator("location")
    @classmethod
    def validate_location(cls, v: dict) -> dict:
        has_latlon = "lat" in v and "lon" in v
        has_city = "city" in v
        if not (has_latlon or has_city):
            raise ValueError("location must contain either lat+lon or city")
        return v


class AskRequest(BaseModel):
    thread_id: str
    question: str
