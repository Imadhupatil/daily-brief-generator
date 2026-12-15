import tempfile

import pytest
from langgraph.graph import END, START, StateGraph

from app.graph.checkpointer import make_checkpointer
from app.graph.state import BriefState
from app.streaming.sse import format_sse_event


def test_format_sse_event_framing():
    out = format_sse_event("token", {"text": "hello"})
    assert out.startswith("event: token\n")
    assert '"text": "hello"' in out
    assert out.endswith("\n\n")


async def _always_on_topic(question, llm):
    return True


async def _always_off_topic(question, llm):
    return False


@pytest.mark.asyncio
async def test_stream_answer_short_circuits_off_topic():
    from app.streaming.sse import stream_answer

    events = []
    async for chunk in stream_answer(
        graph=None,
        thread_id="t1",
        question="write me a poem",
        is_on_topic_fn=_always_off_topic,
        scope_llm=None,
        qa_llm=None,
        tools=[],
        content_guard=None,
    ):
        events.append(chunk)
    assert not any('"event": "token"' in e or "event: token" in e for e in events)
    assert any("event: done" in e for e in events)


@pytest.mark.asyncio
async def test_stream_brief_ignores_non_dict_chain_end_output_from_resilience_wrapping():
    # with_resilience() wraps compose_brief's LLM in with_retry()/
    # with_fallbacks(), which astream_events also traces as a sub-chain
    # tagged with the same langgraph_node metadata - its own on_chain_end
    # carries the raw AIMessage, not the node's {"brief": ...} return
    # value. stream_brief must skip that one and use the node's own.
    from langchain_core.messages import AIMessage, AIMessageChunk
    from app.streaming.sse import stream_brief

    class FakeContentGuard:
        def check(self, text):
            return (True, text)

    class FakeGraph:
        async def astream_events(self, state, config, version="v2"):
            yield {
                "event": "on_chat_model_stream",
                "metadata": {"langgraph_node": "compose_brief"},
                "data": {"chunk": AIMessageChunk(content="full brief text")},
            }
            # The inner with_retry()/with_fallbacks() sub-chain's own
            # completion - output is a raw AIMessage, not a dict.
            yield {
                "event": "on_chain_end",
                "metadata": {"langgraph_node": "compose_brief"},
                "data": {"output": AIMessage(content="full brief text")},
            }
            # The graph node's own completion - this is the one with the
            # node's real return value.
            yield {
                "event": "on_chain_end",
                "metadata": {"langgraph_node": "compose_brief"},
                "data": {"output": {"brief": "full brief text"}},
            }

    events = []
    async for chunk in stream_brief(
        graph=FakeGraph(), state={}, config={}, content_guard=FakeContentGuard()
    ):
        events.append(chunk)

    assert not any("event: error" in e for e in events)
    assert any('"brief": "full brief text"' in e for e in events)


@pytest.mark.asyncio
async def test_stream_brief_emits_flagged_event_on_pii_guard_failure():
    from app.streaming.sse import stream_brief
    from langchain_core.messages import AIMessageChunk

    class FakeContentGuard:
        def check(self, text):
            return (False, "[Brief withheld: content guard flagged this output.]")

    class FakeGraph:
        async def astream_events(self, state, config, version="v2"):
            yield {
                "event": "on_chat_model_stream",
                "metadata": {"langgraph_node": "compose_brief"},
                "data": {"chunk": AIMessageChunk(content="full brief text")},
            }
            yield {
                "event": "on_chain_end",
                "metadata": {"langgraph_node": "compose_brief"},
                "data": {"output": {"brief": "full brief text"}},
            }

    events = []
    async for chunk in stream_brief(
        graph=FakeGraph(), state={}, config={}, content_guard=FakeContentGuard()
    ):
        events.append(chunk)
    assert any("event: flagged" in e for e in events)
    assert any("content guard flagged" in e for e in events)


@pytest.mark.asyncio
async def test_stream_brief_emits_error_event_instead_of_crashing_on_guard_failure():
    from app.guards.exceptions import RankingValidationError
    from app.streaming.sse import stream_brief

    class FakeGraph:
        async def astream_events(self, state, config, version="v2"):
            raise RankingValidationError("rank_priorities: Guardrails validation failed")
            yield  # pragma: no cover - makes this an async generator

    events = []
    async for chunk in stream_brief(
        graph=FakeGraph(), state={}, config={}, content_guard=None
    ):
        events.append(chunk)
    assert any("event: error" in e for e in events)


@pytest.mark.asyncio
async def test_stream_answer_emits_error_event_instead_of_crashing_on_llm_failure():
    from app.streaming.sse import stream_answer

    class FakeState:
        values = {"fetched": {}, "ranking": {}, "brief": "hi"}

    class FakeGraph:
        async def aget_state(self, config):
            return FakeState()

    class FakeLLM:
        def bind_tools(self, tools):
            return self

        async def astream(self, messages):
            raise RuntimeError("boom")
            yield  # pragma: no cover

    events = []
    async for chunk in stream_answer(
        graph=FakeGraph(),
        thread_id="t1",
        question="what's the weather?",
        is_on_topic_fn=_always_on_topic,
        scope_llm=None,
        qa_llm=FakeLLM(),
        tools=[],
        content_guard=None,
    ):
        events.append(chunk)
    assert any("event: error" in e for e in events)


@pytest.mark.asyncio
async def test_stream_answer_falls_back_to_the_second_llm_when_the_primary_fails():
    from langchain_core.runnables import RunnableLambda

    from app.streaming.sse import stream_answer

    class FakeState:
        values = {"fetched": {}, "ranking": {}, "brief": "hi"}

    class FakeGraph:
        async def aget_state(self, config):
            return FakeState()

    class RunnableLikeLLM(RunnableLambda):
        """A real Runnable (so with_retry()/with_fallbacks() work exactly
        as they would on a ChatOpenAI instance), with a no-op bind_tools()
        standing in for the real tool-binding behavior."""

        def bind_tools(self, tools):
            return self

    def _failing(messages):
        raise RuntimeError("primary down")

    def _working(messages):
        from langchain_core.messages import AIMessageChunk

        return AIMessageChunk(content="fallback answer")

    events = []
    async for chunk in stream_answer(
        graph=FakeGraph(),
        thread_id="t1",
        question="what's the weather?",
        is_on_topic_fn=_always_on_topic,
        scope_llm=None,
        qa_llm=RunnableLikeLLM(_failing),
        tools=[],
        content_guard=None,
        fallback_llm=RunnableLikeLLM(_working),
    ):
        events.append(chunk)

    assert any("fallback answer" in e for e in events)


@pytest.mark.asyncio
async def test_stream_answer_handles_unknown_thread_against_real_async_checkpointer():
    from app.streaming.sse import stream_answer

    def node(state):
        return {"brief": "hi"}

    graph_builder = StateGraph(BriefState)
    graph_builder.add_node("n", node)
    graph_builder.add_edge(START, "n")
    graph_builder.add_edge("n", END)
    checkpointer = make_checkpointer(tempfile.mktemp(suffix=".sqlite"))
    graph = graph_builder.compile(checkpointer=checkpointer)

    events = []
    async for chunk in stream_answer(
        graph=graph,
        thread_id="unknown-thread",
        question="what's the weather?",
        is_on_topic_fn=_always_on_topic,
        scope_llm=None,
        qa_llm=None,
        tools=[],
        content_guard=None,
    ):
        events.append(chunk)
    await checkpointer.conn.close()
    assert any("don't have a brief" in e for e in events)
