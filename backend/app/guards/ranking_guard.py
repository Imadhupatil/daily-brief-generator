from guardrails import Guard

from app.schemas.ranking import RankingSchema
from app.guards.exceptions import RankingValidationError


class GuardrailsRankingGuard:
    def __init__(self, llm):
        self._llm = llm
        self._guard = Guard.for_pydantic(output_class=RankingSchema)

    def _call_llm(self, messages, **kwargs) -> str:
        response = self._llm.invoke(messages)
        return response.content

    def validate(self, prompt: str) -> dict:
        outcome = self._guard(
            llm_api=self._call_llm,
            messages=[{"role": "user", "content": prompt}],
            num_reasks=2,
        )
        if not outcome.validation_passed or outcome.validated_output is None:
            raise RankingValidationError(
                f"rank_priorities: Guardrails validation failed - {outcome.error}"
            )
        return outcome.validated_output
