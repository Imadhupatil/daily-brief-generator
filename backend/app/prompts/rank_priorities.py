from app.prompts.safety import SAFETY_INSTRUCTIONS

RANK_PROMPT = SAFETY_INSTRUCTIONS + """
You are ranking today's items (weather, news, calendar events) by priority for a personal daily brief.
Rank breaking/urgent news above routine items, and routine calendar events above low-relevance news.
Return your ranking by calling the ranking schema — do not add commentary.

Weather: {weather}
News articles: {news}
Calendar events: {calendar_events}
"""
