from uuid import uuid4

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse

from app.schemas.requests import BriefRequest
from app.streaming.sse import stream_brief

router = APIRouter()


@router.post("/api/brief")
async def post_brief(request: BriefRequest, req: Request) -> StreamingResponse:
    ctx = req.app.state.context
    thread_id = str(uuid4())
    state = {
        "user_name": request.user_name,
        "location": request.location,
        "timezone": request.timezone,
        "interests": request.interests,
        "tone": request.tone,
        "fetched": None,
        "ranking": None,
        "brief": None,
    }
    config = {
        "configurable": {"thread_id": thread_id},
        "recursion_limit": ctx.graph_recursion_limit,
    }
    return StreamingResponse(
        stream_brief(ctx.graph, state, config, ctx.content_guard),
        media_type="text/event-stream",
    )
