from typing import List, Optional, TypedDict


class BriefState(TypedDict):
    user_name: Optional[str]
    location: dict
    timezone: Optional[str]
    interests: List[str]
    tone: str
    calendar_events: Optional[List[dict]]
    fetched: Optional[dict]
    ranking: Optional[dict]
    brief: Optional[str]
