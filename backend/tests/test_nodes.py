from app.graph.nodes import (
    make_compose_brief_node,
    make_fetch_data_node,
    make_rank_priorities_node,
)


def test_fetch_data_node_always_generates_calendar_events_server_side():
    class FakeToolCallResponse:
        tool_calls = []

    class FakeLLM:
        def bind_tools(self, tools):
            return self

        def invoke(self, prompt):
            return FakeToolCallResponse()

    class FakeCalendarSource:
        def fetch(self):
            return {"events": [{"title": "Team standup", "time": "09:00"}], "source": "mock"}

    node = make_fetch_data_node(tools=[], llm=FakeLLM(), calendar_source=FakeCalendarSource())
    # Calendar events are never client-supplied (per spec correction) - a
    # client-provided "calendar_events" key must be ignored, not trusted.
    result = node({"location": {}, "interests": [], "calendar_events": [{"title": "injected"}]})

    assert result["fetched"]["calendar_events"] == [{"title": "Team standup", "time": "09:00"}]


def test_rank_priorities_node_writes_ranking_key():
    class FakeSchemaGuard:
        def validate(self, prompt):
            return {"ranking": [{"category": "weather", "item": "sunny", "priority": 1, "reason": "test"}]}

    node = make_rank_priorities_node(FakeSchemaGuard())
    result = node({"fetched": {"weather": {}, "news": {}, "calendar_events": []}})
    assert "ranking" in result and result["ranking"]["ranking"][0]["category"] == "weather"


def test_compose_brief_node_prompt_includes_raw_weather_and_calendar_details():
    # The ranking stage reduces a calendar event to a short label, which
    # loses the time/attendee/location detail compose_brief needs to write
    # "a 2pm 1:1 with your manager" - so compose_brief must read the raw
    # fetched data for that, not just the ranked summary.
    captured = {}

    class FakeResponse:
        content = "the brief"

    class FakeLLM:
        def invoke(self, prompt):
            captured["prompt"] = prompt
            return FakeResponse()

    node = make_compose_brief_node(FakeLLM())
    state = {
        "tone": "professional",
        "user_name": "Madhu",
        "timezone": "Asia/Kolkata",
        "ranking": {"ranking": [{"category": "news", "item": "headline", "priority": 1, "reason": "r"}]},
        "fetched": {
            "weather": {"summary": "sunny, 25°C in Pune"},
            "calendar_events": [
                {"title": "1:1 with manager", "time": "14:00", "type": "meeting", "with": "your manager", "location": "a video call"},
                {"title": "Dentist appointment", "time": "16:00", "type": "reminder"},
            ],
        },
    }

    node(state)

    prompt = captured["prompt"]
    assert "sunny, 25°C in Pune" in prompt
    assert "1:1 with manager" in prompt and "your manager" in prompt and "a video call" in prompt
    assert "Dentist appointment" in prompt
