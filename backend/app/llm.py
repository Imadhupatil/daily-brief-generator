from langchain_openai import ChatOpenAI

from app.config import Settings

RETRY_ATTEMPTS = 3


def make_llm(settings: Settings) -> ChatOpenAI:
    # api_key is passed explicitly rather than relying on ChatOpenAI's own
    # OPENAI_API_KEY env-var lookup: Settings loads the key from .env into
    # this process's Settings object, not into os.environ, so ChatOpenAI
    # would otherwise find no credentials unless the shell separately
    # exported OPENAI_API_KEY.
    return ChatOpenAI(model=settings.llm_model, api_key=settings.openai_api_key)


def make_fallback_llm(settings: Settings) -> ChatOpenAI:
    # A distinct, separately-named model from the primary - so a primary
    # model outage, deprecation or rate limit has somewhere real to fall
    # back to, not just another handle on the same failing model.
    return ChatOpenAI(model=settings.llm_fallback_model, api_key=settings.openai_api_key)


def with_resilience(llm, fallback_llm):
    """Wrap an LLM Runnable with retry, then a fallback model.

    Call bind_tools() on both llm and fallback_llm BEFORE passing them
    here: with_retry()/with_fallbacks() return a plain Runnable that no
    longer exposes bind_tools()."""
    return llm.with_retry(
        stop_after_attempt=RETRY_ATTEMPTS, wait_exponential_jitter=True
    ).with_fallbacks([fallback_llm])
