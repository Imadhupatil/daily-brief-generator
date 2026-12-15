import os

import pytest
from langchain_openai import ChatOpenAI

from app.guards.ranking_guard import GuardrailsRankingGuard
from app.guards.exceptions import RankingValidationError


def _has_real_openai_key() -> bool:
    key = os.environ.get("OPENAI_API_KEY", "")
    return key.startswith("sk-") and key != "sk-test" and len(key) > 20


@pytest.mark.integration
@pytest.mark.skipif(not _has_real_openai_key(), reason="requires a real OPENAI_API_KEY")
def test_ranking_guard_returns_valid_dict_shape():
    guard = GuardrailsRankingGuard(llm=ChatOpenAI(model="gpt-4o-mini", temperature=0))
    result = guard.validate("Rank: weather=sunny, news=[], calendar=[]")
    assert "ranking" in result


def test_ranking_guard_raises_on_validation_failure():
    class FakeOutcome:
        validation_passed = False
        validated_output = None
        error = "schema mismatch"

    class FakeGuard:
        def __call__(self, **kwargs):
            return FakeOutcome()

    guard = GuardrailsRankingGuard.__new__(GuardrailsRankingGuard)
    guard._guard = FakeGuard()
    guard._llm = None
    with pytest.raises(RankingValidationError):
        guard.validate("irrelevant prompt")
