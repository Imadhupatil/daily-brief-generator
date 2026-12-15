from datetime import datetime
from zoneinfo import ZoneInfo

from app.guards.scope_guard import is_on_topic
from app.prompts.answer_question import QA_SYSTEM_PROMPT
from app.prompts.compose_brief import COMPOSE_PROMPT
from app.prompts.rank_priorities import RANK_PROMPT


def _compute_greeting(timezone):
    try:
        now = datetime.now(ZoneInfo(timezone)) if timezone else datetime.now()
    except Exception:
        now = datetime.now()
    if now.hour < 12:
        return "Good morning"
    if now.hour < 18:
        return "Good afternoon"
    return "Good evening"


def make_fetch_data_node(tools, llm):
    llm_with_tools = llm.bind_tools(tools)
    tools_by_name = {t.name: t for t in tools}

    def fetch_data(state: dict) -> dict:
        location = state.get("location", {})
        interests = state.get("interests", [])
        calendar_events = state.get("calendar_events") or []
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
        greeting = _compute_greeting(state.get("timezone"))
        prompt = COMPOSE_PROMPT.format(
            tone=state.get("tone", "neutral"),
            ranking=state["ranking"],
            user_name=state.get("user_name") or "",
            greeting=greeting,
        )
        response = llm.invoke(prompt)
        return {"brief": response.content}

    return compose_brief


def answer_question(
    thread_id: str,
    question: str,
    graph,
    tools: list,
    qa_llm,
    scope_llm,
) -> str:
    state = graph.get_state({"configurable": {"thread_id": thread_id}})
    if not state.values:
        return "I don't have a brief for this session yet - please generate one first."

    if not is_on_topic(question, scope_llm):
        return (
            "I can only help with today's weather, news, and calendar brief - "
            "that question is outside what I can answer here."
        )

    values = state.values
    context = (
        f"Fetched data: {values.get('fetched')}\n"
        f"Ranking: {values.get('ranking')}\n"
        f"Brief already generated: {values.get('brief')}"
    )
    messages = [
        {"role": "system", "content": QA_SYSTEM_PROMPT},
        {"role": "user", "content": f"{context}\n\nQuestion: {question}"},
    ]

    llm_with_tools = qa_llm.bind_tools(tools) if tools else qa_llm
    response = llm_with_tools.invoke(messages)

    tool_calls = getattr(response, "tool_calls", None)
    if tool_calls:
        tools_by_name = {t.name: t for t in tools}
        messages.append(response)
        for call in tool_calls:
            tool = tools_by_name[call["name"]]
            result = tool.invoke(call["args"])
            messages.append(
                {"role": "tool", "tool_call_id": call["id"], "content": str(result)}
            )
        response = qa_llm.invoke(messages)

    return response.content
