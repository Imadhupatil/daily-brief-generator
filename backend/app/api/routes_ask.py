from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse

from app.guards.scope_guard import is_on_topic
from app.schemas.requests import AskRequest
from app.streaming.sse import stream_answer

router = APIRouter()


@router.post("/api/ask")
async def post_ask(request: AskRequest, req: Request) -> StreamingResponse:
    ctx = req.app.state.context
    return StreamingResponse(
        stream_answer(
            ctx.graph,
            request.thread_id,
            request.question,
            is_on_topic,
            ctx.scope_llm,
            ctx.qa_llm,
            ctx.tools,
            ctx.content_guard,
            fallback_llm=ctx.fallback_llm,
        ),
        media_type="text/event-stream",
    )
