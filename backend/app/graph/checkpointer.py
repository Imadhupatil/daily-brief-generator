import sqlite3

from langgraph.checkpoint.sqlite import SqliteSaver


def make_checkpointer(db_path: str) -> SqliteSaver:
    conn = sqlite3.connect(db_path, check_same_thread=False)
    return SqliteSaver(conn)
