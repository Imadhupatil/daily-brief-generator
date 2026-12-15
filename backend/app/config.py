import os
from functools import lru_cache
from pathlib import Path
from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict

_ENV_FILE = Path(__file__).resolve().parent.parent.parent / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=str(_ENV_FILE), extra="ignore")

    openai_api_key: str
    openweather_api_key: Optional[str] = None
    serpapi_api_key: Optional[str] = None
    llm_model: str = "gpt-4o-mini"
    llm_fallback_model: str = "gpt-3.5-turbo"
    graph_recursion_limit: int = 10
    langchain_tracing_v2: Optional[bool] = None
    langchain_api_key: Optional[str] = None
    langchain_project: Optional[str] = None


def _export_langsmith_env(settings: Settings) -> None:
    # The langsmith SDK (used for LangChain/LangGraph tracing) reads these
    # directly from os.environ, not from this Settings object, so values
    # loaded only from .env (not already exported by the shell) must be
    # pushed into the process environment for tracing to actually activate.
    if settings.langchain_tracing_v2 is not None:
        os.environ["LANGCHAIN_TRACING_V2"] = str(settings.langchain_tracing_v2).lower()
    if settings.langchain_api_key:
        os.environ["LANGCHAIN_API_KEY"] = settings.langchain_api_key
    if settings.langchain_project:
        os.environ["LANGCHAIN_PROJECT"] = settings.langchain_project


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    _export_langsmith_env(settings)
    return settings
