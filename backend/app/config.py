from functools import lru_cache
from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    openai_api_key: str
    openweather_api_key: Optional[str] = None
    llm_model: str = "gpt-4o-mini"
    langchain_tracing_v2: Optional[bool] = None
    langchain_api_key: Optional[str] = None
    langchain_project: Optional[str] = None


@lru_cache
def get_settings() -> Settings:
    return Settings()
