from typing import Tuple

from guardrails import Guard
from guardrails_ai.detect_pii import DetectPII

SENSITIVE_PII_ENTITIES = ["PHONE_NUMBER", "EMAIL_ADDRESS", "US_SSN", "CREDIT_CARD"]

_FALLBACK_TEXT = "[Content withheld: content guard flagged this output.]"


class GuardrailsContentGuard:
    def __init__(self):
        self._guard = Guard().use(
            DetectPII(pii_entities=SENSITIVE_PII_ENTITIES, on_fail="fix")
        )

    def check(self, text: str) -> Tuple[bool, str]:
        outcome = self._guard.validate(text)
        if not outcome.validation_passed:
            return False, outcome.validated_output or _FALLBACK_TEXT
        # DetectPII with on_fail="fix" always reports validation_passed=True
        # (it silently redacts rather than failing), so a redaction is
        # detected by the validated output differing from the input.
        if outcome.validated_output and outcome.validated_output != text:
            return False, outcome.validated_output
        return True, text
