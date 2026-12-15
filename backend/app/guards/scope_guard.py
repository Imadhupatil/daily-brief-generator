from app.prompts.answer_question import SCOPE_CLASSIFIER_PROMPT


async def is_on_topic(question: str, llm) -> bool:
    response = await llm.ainvoke(
        [{"role": "user", "content": SCOPE_CLASSIFIER_PROMPT.format(question=question)}]
    )
    return response.content.strip().lower().startswith("on_topic")
