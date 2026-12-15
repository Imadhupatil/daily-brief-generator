from app.config import Settings
from app.tools.fetch_tools import build_fetch_tools


def test_build_fetch_tools_returns_two_invocable_tools(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    settings = Settings(_env_file=None)
    tools = build_fetch_tools(settings)
    names = {t.name for t in tools}
    assert names == {"get_weather", "get_news"}
    weather_tool = next(t for t in tools if t.name == "get_weather")
    weather_result = weather_tool.invoke({"city": "New York"})
    assert "source" in weather_result
