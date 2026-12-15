from app.config import Settings
from app.graph.build_graph import build_graph
from app.graph.checkpointer import make_checkpointer


async def test_build_graph_compiles_with_expected_nodes(monkeypatch, tmp_path):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    settings = Settings(_env_file=None)
    checkpointer = make_checkpointer(str(tmp_path / "test.sqlite"))
    graph = build_graph(settings, checkpointer)
    assert set(graph.nodes.keys()) >= {"fetch_data", "rank_priorities", "compose_brief"}
    await checkpointer.conn.close()
