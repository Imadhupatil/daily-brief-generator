from langgraph.graph import END, START, StateGraph

from app.config import Settings
from app.data_sources.calendar import MockCalendarSource
from app.graph.nodes import (
    make_compose_brief_node,
    make_fetch_data_node,
    make_rank_priorities_node,
)
from app.graph.state import BriefState
from app.guards.ranking_guard import GuardrailsRankingGuard
from app.llm import make_fallback_llm, make_llm, with_resilience
from app.tools.fetch_tools import build_fetch_tools


def build_graph(settings: Settings, checkpointer):
    tools = build_fetch_tools(settings)
    llm = make_llm(settings)
    fallback_llm = make_fallback_llm(settings)
    # rank_priorities and compose_brief never call bind_tools(), so they can
    # use an already-resilient (retry + fallback-model) LLM directly;
    # fetch_data binds tools first and wraps resilience internally, since
    # with_retry()/with_fallbacks() replace bind_tools() on the result.
    resilient_llm = with_resilience(llm, fallback_llm)
    schema_guard = GuardrailsRankingGuard(llm=resilient_llm)
    calendar_source = MockCalendarSource()

    graph = StateGraph(BriefState)
    graph.add_node(
        "fetch_data",
        make_fetch_data_node(tools, llm, calendar_source, fallback_llm=fallback_llm),
    )
    graph.add_node("rank_priorities", make_rank_priorities_node(schema_guard))
    graph.add_node("compose_brief", make_compose_brief_node(resilient_llm))

    graph.add_edge(START, "fetch_data")
    graph.add_edge("fetch_data", "rank_priorities")
    graph.add_edge("rank_priorities", "compose_brief")
    graph.add_edge("compose_brief", END)

    return graph.compile(checkpointer=checkpointer)
