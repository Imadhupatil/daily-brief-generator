from app.graph.nodes import make_rank_priorities_node


def test_rank_priorities_node_writes_ranking_key():
    class FakeSchemaGuard:
        def validate(self, prompt):
            return {"ranking": [{"category": "weather", "item": "sunny", "priority": 1, "reason": "test"}]}

    node = make_rank_priorities_node(FakeSchemaGuard())
    result = node({"fetched": {"weather": {}, "news": {}, "calendar_events": []}})
    assert "ranking" in result and result["ranking"]["ranking"][0]["category"] == "weather"
