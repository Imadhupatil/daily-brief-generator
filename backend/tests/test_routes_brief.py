import pytest

from app.api.routes_brief import post_brief
from app.schemas.requests import BriefRequest


class FakeContext:
    graph = "the-graph"
    content_guard = "the-content-guard"
    graph_recursion_limit = 7


class FakeAppState:
    context = FakeContext()


class FakeApp:
    state = FakeAppState()


class FakeRequest:
    app = FakeApp()


@pytest.mark.asyncio
async def test_post_brief_sets_recursion_limit_from_context(monkeypatch):
    # A linear 3-node graph never needs anywhere near this many steps, but
    # bounding it defensively (instead of relying on LangGraph's generic
    # default) documents the intent and protects against a future cyclic
    # edge looping forever.
    captured = {}

    def fake_stream_brief(graph, state, config, content_guard):
        captured["config"] = config

        async def _gen():
            yield "event: done\ndata: {}\n\n"

        return _gen()

    monkeypatch.setattr("app.api.routes_brief.stream_brief", fake_stream_brief)

    request = BriefRequest(location={"city": "Pune"}, interests=["tech"], tone="casual")
    await post_brief(request, FakeRequest())

    assert captured["config"]["recursion_limit"] == 7
