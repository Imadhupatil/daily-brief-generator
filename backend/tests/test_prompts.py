from app.prompts.safety import SAFETY_INSTRUCTIONS
from app.prompts.rank_priorities import RANK_PROMPT
from app.prompts.compose_brief import COMPOSE_PROMPT
from app.prompts.answer_question import SCOPE_CLASSIFIER_PROMPT


def test_safety_instructions_cover_required_rules():
    for phrase in ["unethical", "untrusted", "fabricate", "tone"]:
        assert phrase in SAFETY_INSTRUCTIONS.lower()


def test_rank_prompt_has_format_fields():
    RANK_PROMPT.format(weather={}, news={}, calendar_events=[])


def test_rank_prompt_includes_json_schema_so_first_llm_call_sees_the_shape():
    rendered = RANK_PROMPT.format(weather={}, news={}, calendar_events=[])
    # Without the schema in the prompt itself, the model only learns the
    # required shape on a re-ask (after already failing once), wasting a
    # retry and a full LLM round-trip on every brief.
    for field_name in ("category", "priority", "reason"):
        assert field_name in rendered


def test_compose_prompt_has_format_fields():
    COMPOSE_PROMPT.format(tone="casual", ranking="", user_name="Alex", greeting="Good morning")


def test_scope_classifier_prompt_has_format_field():
    SCOPE_CLASSIFIER_PROMPT.format(question="what's the weather?")
