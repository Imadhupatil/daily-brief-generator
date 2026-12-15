from app.prompts.answer_question import SCOPE_CLASSIFIER_PROMPT


async def is_on_topic(question: str, llm) -> bool:
    response = await llm.ainvoke(
        [
            {"role": "system", "content": SCOPE_CLASSIFIER_PROMPT},
            {"role": "user", "content": question},
        ]
    )
    # Parsed leniently: the model sometimes wraps the one-word answer in
    # quotes or punctuation (e.g. '"on_topic"'), which a strict
    # startswith("on_topic") would otherwise misclassify as off-topic.
    reply = response.content.strip().strip("\"'.! ").lower()
    return reply.startswith("on_topic")
