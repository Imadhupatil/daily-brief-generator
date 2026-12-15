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
from app.llm import make_llm
from app.tools.fetch_tools import build_fetch_tools


def build_graph(settings: Settings, checkpointer):
    tools = build_fetch_tools(settings)
    llm = make_llm(settings)
    schema_guard = GuardrailsRankingGuard(llm=llm)
    calendar_source = MockCalendarSource()

    graph = StateGraph(BriefState)
    graph.add_node("fetch_data", make_fetch_data_node(tools, llm, calendar_source))
    graph.add_node("rank_priorities", make_rank_priorities_node(schema_guard))
    graph.add_node("compose_brief", make_compose_brief_node(llm))

    graph.add_edge(START, "fetch_data")
    graph.add_edge("fetch_data", "rank_priorities")
    graph.add_edge("rank_priorities", "compose_brief")
    graph.add_edge("compose_brief", END)

    return graph.compile(checkpointer=checkpointer)
