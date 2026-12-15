from typing import List

from pydantic import BaseModel, Field


class RankedItem(BaseModel):
    category: str = Field(description="One of: weather, news, calendar")
    item: str = Field(description="Short label for the item, e.g. a headline or event title")
    priority: int = Field(description="1 = highest priority, higher numbers = lower priority")
    reason: str = Field(description="One short sentence on why this item got this priority")


class RankingSchema(BaseModel):
    ranking: List[RankedItem]
