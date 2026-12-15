import asyncio
import json
import logging
from typing import AsyncIterator

from app.llm import with_resilience
from app.prompts.answer_question import QA_SYSTEM_PROMPT

logger = logging.getLogger(__name__)

GENERIC_ERROR_MESSAGE = (
    "Something went wrong generating this response. Please try again."
)


def format_sse_event(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


async def stream_brief(graph, state: dict, config: dict, content_guard) -> AsyncIterator[str]:
    accumulated = ""
    try:
        async for ev in graph.astream_events(state, config, version="v2"):
            node = ev.get("metadata", {}).get("langgraph_node")
            if ev["event"] == "on_chain_end" and node == "rank_priorities":
                yield format_sse_event("ranking", ev["data"]["output"])
            elif ev["event"] == "on_chat_model_stream" and node == "compose_brief":
                text = ev["data"]["chunk"].content
                if text:
                    accumulated += text
                    yield format_sse_event("token", {"text": text})
            elif ev["event"] == "on_chain_end" and node == "compose_brief":
                output = ev["data"]["output"]
                if not isinstance(output, dict):
                    # A sub-chain inside the node (e.g. with_resilience's
                    # with_retry()/with_fallbacks() wrapping) also reports
                    # on_chain_end under this same node's metadata; its
                    # output is the raw LLM response, not the node's own
                    # {"brief": ...} return value - skip it.
                    continue
                brief_text = output.get("brief", accumulated) or accumulated
                passed, safe_text = await asyncio.to_thread(content_guard.check, brief_text)
                final_brief = brief_text
                if not passed:
                    yield format_sse_event("flagged", {"text": safe_text})
                    final_brief = safe_text
                thread_id = config.get("configurable", {}).get("thread_id")
                yield format_sse_event("done", {"thread_id": thread_id, "brief": final_brief})
    except Exception:
        logger.exception("stream_brief failed")
        yield format_sse_event("error", {"text": GENERIC_ERROR_MESSAGE})


async def stream_answer(
    graph,
    thread_id: str,
    question: str,
    is_on_topic_fn,
    scope_llm,
    qa_llm,
    tools: list,
    content_guard,
    fallback_llm=None,
) -> AsyncIterator[str]:
    if not await is_on_topic_fn(question, scope_llm):
        refusal = (
            "I can only help with today's weather, news, and calendar brief - "
            "that question is outside what I can answer here."
        )
        yield format_sse_event("done", {"thread_id": thread_id, "answer": refusal})
        return

    state = await graph.aget_state({"configurable": {"thread_id": thread_id}})
    if not state.values:
        answer = "I don't have a brief for this session yet - please generate one first."
        yield format_sse_event("done", {"thread_id": thread_id, "answer": answer})
        return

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

    try:
        llm_with_tools = qa_llm.bind_tools(tools) if tools else qa_llm
        plain_llm = qa_llm
        if fallback_llm is not None:
            fallback_bound = fallback_llm.bind_tools(tools) if tools else fallback_llm
            llm_with_tools = with_resilience(llm_with_tools, fallback_bound)
            plain_llm = with_resilience(qa_llm, fallback_llm)
        accumulated = ""
        tool_call_chunks = []
        async for chunk in llm_with_tools.astream(messages):
            if chunk.content:
                accumulated += chunk.content
                yield format_sse_event("token", {"text": chunk.content})
            if getattr(chunk, "tool_call_chunks", None):
                tool_call_chunks.append(chunk)

        if tool_call_chunks:
            merged = tool_call_chunks[0]
            for extra in tool_call_chunks[1:]:
                merged = merged + extra
            tools_by_name = {t.name: t for t in tools}
            messages.append(merged)
            for call in merged.tool_calls:
                tool = tools_by_name[call["name"]]
                result = await tool.ainvoke(call["args"])
                messages.append(
                    {"role": "tool", "tool_call_id": call["id"], "content": str(result)}
                )
            accumulated = ""
            async for chunk in plain_llm.astream(messages):
                if chunk.content:
                    accumulated += chunk.content
                    yield format_sse_event("token", {"text": chunk.content})

        passed, safe_text = await asyncio.to_thread(content_guard.check, accumulated)
        final_answer = accumulated
        if not passed:
            yield format_sse_event("flagged", {"text": safe_text})
            final_answer = safe_text

        yield format_sse_event("done", {"thread_id": thread_id, "answer": final_answer})
    except Exception:
        logger.exception("stream_answer failed")
        yield format_sse_event("error", {"text": GENERIC_ERROR_MESSAGE})
