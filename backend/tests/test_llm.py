from app.config import Settings
from app.llm import make_llm


def test_make_llm_uses_settings_api_key_not_os_environ(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    settings = Settings(_env_file=None, openai_api_key="sk-from-settings")
    llm = make_llm(settings)
    assert llm.openai_api_key.get_secret_value() == "sk-from-settings"
