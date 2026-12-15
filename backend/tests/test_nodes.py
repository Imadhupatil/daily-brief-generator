from app.graph.nodes import answer_question, make_rank_priorities_node


def test_answer_question_handles_missing_thread_state():
    class FakeEmptyState:
        values = {}

    class FakeGraph:
        def get_state(self, config):
            return FakeEmptyState()

    result = answer_question(
        thread_id="unknown-thread",
        question="what's the weather?",
        graph=FakeGraph(),
        tools=[],
        qa_llm=None,
        scope_llm=None,
    )
    assert "haven't" in result.lower() or "don't have" in result.lower()


def test_rank_priorities_node_writes_ranking_key():
    class FakeSchemaGuard:
        def validate(self, prompt):
            return {"ranking": [{"category": "weather", "item": "sunny", "priority": 1, "reason": "test"}]}

    node = make_rank_priorities_node(FakeSchemaGuard())
    result = node({"fetched": {"weather": {}, "news": {}, "calendar_events": []}})
    assert "ranking" in result and result["ranking"]["ranking"][0]["category"] == "weather"
