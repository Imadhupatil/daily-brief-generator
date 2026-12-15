"""LLM quality evals: regression tests for the ranking/composition stages'
actual reasoning, not just the plumbing around them. Unit tests elsewhere
use fakes to prove the code calls the LLM correctly; these run the real
model against a small golden dataset (app/evals/dataset.py) and check
behavior that can't be pinned to an exact string - ranking order, factual
grounding, tone - via structural checks or an LLM-as-judge call.
"""

import os

import pytest
from langchain_openai import ChatOpenAI

from app.evals.dataset import GROUNDING_CASE, RANKING_CASES, TONE_CASE
from app.guards.ranking_guard import GuardrailsRankingGuard
from app.prompts.compose_brief import COMPOSE_PROMPT
from app.prompts.rank_priorities import RANK_PROMPT


def _has_real_openai_key() -> bool:
    key = os.environ.get("OPENAI_API_KEY", "")
    return key.startswith("sk-") and key != "sk-test" and len(key) > 20


def _judge(llm, question: str) -> str:
    response = llm.invoke(question)
    return response.content.strip().strip("\"'. ").upper()


def _rank(llm, case: dict) -> dict:
    guard = GuardrailsRankingGuard(llm=llm)
    prompt = RANK_PROMPT.format(
        weather=case["weather"], news=case["news"], calendar_events=case["calendar_events"]
    )
    return guard.validate(prompt)


def _compose(llm, case: dict, ranking: dict, tone: str) -> str:
    prompt = COMPOSE_PROMPT.format(
        tone=tone,
        ranking=ranking,
        user_name="Alex",
        greeting="Good morning",
        date="Monday, January 1, 2026",
        time="8:00 AM",
        weather=case["weather"],
        calendar_events=case["calendar_events"],
    )
    return llm.invoke(prompt).content


@pytest.mark.integration
@pytest.mark.skipif(not _has_real_openai_key(), reason="requires a real OPENAI_API_KEY")
@pytest.mark.parametrize("case", RANKING_CASES, ids=[c["id"] for c in RANKING_CASES])
def test_ranking_eval_orders_items_as_expected(case):
    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
    ranking = _rank(llm, case)["ranking"]

    def priority_of(contains: str) -> int:
        needle = contains.lower()
        for item in ranking:
            haystack = f"{item['item']} {item.get('reason', '')}".lower()
            if needle in haystack:
                return item["priority"]
        raise AssertionError(f"no ranked item mentions {contains!r}: {ranking}")

    higher = priority_of(case["higher_priority_item_contains"])
    lower = priority_of(case["lower_priority_item_contains"])
    assert higher < lower, (
        f"expected priority({case['higher_priority_item_contains']!r}) < "
        f"priority({case['lower_priority_item_contains']!r}), got {ranking}"
    )


@pytest.mark.integration
@pytest.mark.skipif(not _has_real_openai_key(), reason="requires a real OPENAI_API_KEY")
def test_compose_brief_eval_stays_grounded_in_source_data():
    case = GROUNDING_CASE
    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
    ranking = _rank(llm, case)
    brief = _compose(llm, case, ranking, tone="professional")

    judge_question = (
        "Source data:\n"
        f"Weather: {case['weather']}\n"
        f"News: {case['news']}\n"
        f"Calendar: {case['calendar_events']}\n\n"
        f"Brief:\n{brief}\n\n"
        "Does the brief state any specific fact (a name, number, date, or "
        "event) that is not present in the source data above? Reply with "
        "exactly one word: GROUNDED if every fact in the brief traces back "
        "to the source data, or HALLUCINATED if it invents something not "
        "there."
    )
    verdict = _judge(llm, judge_question)
    assert verdict.startswith("GROUNDED"), f"brief:\n{brief}\n\njudge verdict: {verdict}"


@pytest.mark.integration
@pytest.mark.skipif(not _has_real_openai_key(), reason="requires a real OPENAI_API_KEY")
def test_compose_brief_eval_casual_tone_reads_more_casual_than_professional():
    case = TONE_CASE
    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
    ranking = _rank(llm, case)
    casual_brief = _compose(llm, case, ranking, tone="casual")
    professional_brief = _compose(llm, case, ranking, tone="professional")

    judge_question = (
        "Here are two versions of the same daily brief.\n\n"
        f"Version A:\n{casual_brief}\n\n"
        f"Version B:\n{professional_brief}\n\n"
        "Which version uses more casual, conversational language? Reply "
        "with exactly one word: A or B."
    )
    verdict = _judge(llm, judge_question)
    assert verdict.startswith("A"), (
        f"A (casual):\n{casual_brief}\n\nB (professional):\n{professional_brief}"
        f"\n\njudge verdict: {verdict}"
    )
