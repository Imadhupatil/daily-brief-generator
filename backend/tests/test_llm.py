from langchain_core.runnables import RunnableLambda

from app.config import Settings
from app.llm import make_fallback_llm, make_llm, with_resilience


def test_make_llm_uses_settings_api_key_not_os_environ(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    settings = Settings(_env_file=None, openai_api_key="sk-from-settings")
    llm = make_llm(settings)
    assert llm.openai_api_key.get_secret_value() == "sk-from-settings"


def test_make_fallback_llm_uses_the_fallback_model_not_the_primary(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    settings = Settings(
        _env_file=None,
        openai_api_key="sk-from-settings",
        llm_model="gpt-4o-mini",
        llm_fallback_model="gpt-3.5-turbo",
    )
    fallback = make_fallback_llm(settings)
    assert fallback.model_name == "gpt-3.5-turbo"


def test_with_resilience_retries_then_falls_back_to_the_second_llm():
    # The primary always fails; with_resilience must retry it (not fall
    # back immediately) and only then hand off to the fallback, which
    # succeeds - proving both with_retry and with_fallbacks are wired, not
    # just one of them.
    attempts = {"primary": 0}

    def _failing_primary(messages):
        attempts["primary"] += 1
        raise RuntimeError("primary down")

    primary = RunnableLambda(_failing_primary)
    fallback = RunnableLambda(lambda messages: "fallback answer")

    resilient = with_resilience(primary, fallback)
    result = resilient.invoke("hi")

    assert result == "fallback answer"
    assert attempts["primary"] > 1
