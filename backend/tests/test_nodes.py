from app.graph.nodes import make_fetch_data_node, make_rank_priorities_node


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
