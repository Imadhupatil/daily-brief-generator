import os

import pytest
from app.config import Settings, _export_langsmith_env

_ENV_KEYS = [
    "OPENAI_API_KEY",
    "OPENWEATHER_API_KEY",
    "LANGCHAIN_API_KEY",
    "LANGCHAIN_TRACING_V2",
    "LANGCHAIN_PROJECT",
]


def test_settings_requires_openai_api_key(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(Exception):
        Settings(_env_file=None)


def test_settings_defaults_llm_model(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    monkeypatch.delenv("OPENWEATHER_API_KEY", raising=False)
    s = Settings(_env_file=None)
    assert s.llm_model == "gpt-4o-mini"
    assert s.openweather_api_key is None


def test_settings_defaults_resilience_fields(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    s = Settings(_env_file=None)
    # A model distinct from llm_model, so a primary-model outage/rate-limit
    # has somewhere real to fall back to.
    assert s.llm_fallback_model and s.llm_fallback_model != s.llm_model
    # The brief graph is a short fixed pipeline (3 nodes, no cycles) - this
    # bounds runaway execution defensively without being so tight it could
    # ever reject a legitimate run.
    assert s.graph_recursion_limit >= 3


def test_settings_env_file_resolves_regardless_of_cwd(tmp_path, monkeypatch):
    # The repo's real .env lives at the repo root; this must be found via
    # Settings' own configured env_file even when the process cwd is
    # somewhere else entirely (e.g. `backend/`, as the README instructs).
    for key in _ENV_KEYS:
        monkeypatch.delenv(key, raising=False)
    monkeypatch.chdir(tmp_path)
    settings = Settings()
    assert settings.openai_api_key


def test_export_langsmith_env_pushes_values_to_os_environ(monkeypatch):
    for key in _ENV_KEYS:
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    settings = Settings(
        _env_file=None,
        langchain_tracing_v2=True,
        langchain_api_key="lsv2-test-key",
        langchain_project="test-project",
    )
    _export_langsmith_env(settings)
    assert os.environ["LANGCHAIN_TRACING_V2"] == "true"
    assert os.environ["LANGCHAIN_API_KEY"] == "lsv2-test-key"
    assert os.environ["LANGCHAIN_PROJECT"] == "test-project"
