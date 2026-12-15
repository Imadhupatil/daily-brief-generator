import pytest
from app.config import Settings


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
