from langchain_openai import ChatOpenAI

from app.config import Settings


def make_llm(settings: Settings) -> ChatOpenAI:
    # api_key is passed explicitly rather than relying on ChatOpenAI's own
    # OPENAI_API_KEY env-var lookup: Settings loads the key from .env into
    # this process's Settings object, not into os.environ, so ChatOpenAI
    # would otherwise find no credentials unless the shell separately
    # exported OPENAI_API_KEY.
    return ChatOpenAI(model=settings.llm_model, api_key=settings.openai_api_key)
