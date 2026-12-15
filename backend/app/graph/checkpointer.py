import aiosqlite
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver


def make_checkpointer(db_path: str) -> AsyncSqliteSaver:
    # AsyncSqliteSaver (not the sync SqliteSaver) is required because the
    # streaming layer (Task 10) drives the graph via the async
    # `astream_events`, which needs an async-capable checkpointer. This
    # must be called from within a running event loop (AsyncSqliteSaver
    # binds to the current loop at construction) - see main.py's lifespan.
    conn = aiosqlite.connect(db_path)
    return AsyncSqliteSaver(conn)
