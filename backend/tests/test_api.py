import os

import pytest


def _has_real_openai_key() -> bool:
    key = os.environ.get("OPENAI_API_KEY", "")
    return key.startswith("sk-") and key != "sk-test" and len(key) > 20


@pytest.mark.integration
@pytest.mark.skipif(not _has_real_openai_key(), reason="requires a real OPENAI_API_KEY")
def test_brief_endpoint_streams_sse():
    from fastapi.testclient import TestClient

    from app.main import app

    with TestClient(app) as client:
        response = client.post(
            "/api/brief",
            json={
                "location": {"city": "New York"},
                "interests": ["technology"],
                "tone": "casual",
            },
        )
        checkpointer = app.state.checkpointer
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    # Lifespan shutdown (TestClient's __exit__) must close the aiosqlite
    # connection rather than leaking it.
    assert checkpointer.conn._connection is None
