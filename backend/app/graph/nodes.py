from datetime import datetime
from zoneinfo import ZoneInfo

from app.llm import with_resilience
from app.prompts.compose_brief import COMPOSE_PROMPT
from app.prompts.rank_priorities import RANK_PROMPT


def _now_for_timezone(timezone):
    try:
        return datetime.now(ZoneInfo(timezone)) if timezone else datetime.now()
    except Exception:
        return datetime.now()


def _compute_greeting(timezone):
    now = _now_for_timezone(timezone)
    if now.hour < 12:
        return "Good morning"
    if now.hour < 18:
        return "Good afternoon"
    return "Good evening"


def _compute_date_time(timezone):
    now = _now_for_timezone(timezone)
    return now.strftime("%A, %B %d, %Y"), now.strftime("%I:%M %p").lstrip("0")


def make_fetch_data_node(tools, llm, calendar_source, fallback_llm=None):
    llm_with_tools = llm.bind_tools(tools)
    if fallback_llm is not None:
        llm_with_tools = with_resilience(llm_with_tools, fallback_llm.bind_tools(tools))
    tools_by_name = {t.name: t for t in tools}

    def fetch_data(state: dict) -> dict:
        location = state.get("location", {})
        interests = state.get("interests", [])
        # Calendar events are simulated server-side, never taken from the
        # client - there is no real calendar integration (see spec
        # non-goals), so anything the client sent under this key is ignored.
        calendar_events = calendar_source.fetch()["events"]
        prompt = (
            f"Fetch today's weather for location {location} and news for interests "
            f"{interests}. Call both get_weather and get_news."
        )
        response = llm_with_tools.invoke(prompt)
        fetched = {"weather": {}, "news": {}, "calendar_events": calendar_events}
        for call in response.tool_calls:
            tool = tools_by_name[call["name"]]
            result = tool.invoke(call["args"])
            if call["name"] == "get_weather":
                fetched["weather"] = result
            elif call["name"] == "get_news":
                fetched["news"] = result
        return {"fetched": fetched}

    return fetch_data


def make_rank_priorities_node(schema_guard):
    def rank_priorities(state: dict) -> dict:
        fetched = state["fetched"]
        prompt = RANK_PROMPT.format(
            weather=fetched.get("weather", {}),
            news=fetched.get("news", {}),
            calendar_events=fetched.get("calendar_events", []),
        )
        ranking = schema_guard.validate(prompt)
        return {"ranking": ranking}

    return rank_priorities


def make_compose_brief_node(llm):
    def compose_brief(state: dict) -> dict:
        timezone = state.get("timezone")
        greeting = _compute_greeting(timezone)
        date_str, time_str = _compute_date_time(timezone)
        fetched = state.get("fetched", {})
        prompt = COMPOSE_PROMPT.format(
            tone=state.get("tone", "neutral"),
            ranking=state["ranking"],
            user_name=state.get("user_name") or "",
            greeting=greeting,
            date=date_str,
            time=time_str,
            weather=fetched.get("weather", {}),
            calendar_events=fetched.get("calendar_events", []),
        )
        response = llm.invoke(prompt)
        return {"brief": response.content}

    return compose_brief
