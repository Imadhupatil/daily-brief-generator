import json

from app.prompts.safety import SAFETY_INSTRUCTIONS
from app.schemas.ranking import RankingSchema

_RANKING_JSON_SCHEMA = (
    json.dumps(RankingSchema.model_json_schema())
    # RANK_PROMPT is later rendered with str.format(), which treats every
    # { and } as a placeholder marker - the schema's own braces must be
    # escaped so they survive formatting as literal characters.
    .replace("{", "{{")
    .replace("}", "}}")
)

RANK_PROMPT = SAFETY_INSTRUCTIONS + """
You are ranking today's items (weather, news, calendar events) by priority for a personal daily brief.
Rank breaking/urgent news above routine items, and routine calendar events above low-relevance news.
Respond with ONLY a single JSON object matching this schema - no commentary, no markdown fences:

""" + _RANKING_JSON_SCHEMA + """

Weather: {weather}
News articles: {news}
Calendar events: {calendar_events}
"""
