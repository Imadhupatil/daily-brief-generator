from contextlib import asynccontextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import List

from fastapi import FastAPI

from app.api.routes_ask import router as ask_router
from app.api.routes_brief import router as brief_router
from app.config import get_settings
from app.graph.build_graph import build_graph
from app.graph.checkpointer import make_checkpointer
from app.guards.content_guard import GuardrailsContentGuard
from app.llm import make_fallback_llm, make_llm, with_resilience
from app.logging_config import configure_logging
from app.tools.fetch_tools import build_fetch_tools

CHECKPOINT_DB_PATH = str(
    Path(__file__).resolve().parent.parent / "daily_brief_checkpoints.sqlite"
)


@dataclass
class AppContext:
    graph: object
    tools: List[object]
    qa_llm: object
    fallback_llm: object
    scope_llm: object
    content_guard: object
    graph_recursion_limit: int


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging()
    settings = get_settings()
    # make_checkpointer must run inside a running event loop: AsyncSqliteSaver
    # binds to the current loop at construction, which module-level/import-time
    # code cannot provide.
    checkpointer = make_checkpointer(CHECKPOINT_DB_PATH)
    app.state.checkpointer = checkpointer
    fallback_llm = make_fallback_llm(settings)
    app.state.context = AppContext(
        graph=build_graph(settings, checkpointer),
        tools=build_fetch_tools(settings),
        qa_llm=make_llm(settings),
        fallback_llm=fallback_llm,
        # scope_llm never calls bind_tools(), so it can be wrapped directly.
        scope_llm=with_resilience(make_llm(settings), fallback_llm),
        content_guard=GuardrailsContentGuard(),
        graph_recursion_limit=settings.graph_recursion_limit,
    )
    yield
    await checkpointer.conn.close()


app = FastAPI(title="Daily Brief Generator", lifespan=lifespan)
app.include_router(brief_router)
app.include_router(ask_router)
