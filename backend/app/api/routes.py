import asyncio
import json
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from langchain_core.messages import HumanMessage

from app.models.schemas import ChatRequest, ChatResponse
from app.graph.itinerary_graph import get_graph

router = APIRouter()


def _build_config(session_id: str) -> dict:
    return {"configurable": {"thread_id": session_id}}


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Send a message and receive a complete response."""
    graph = get_graph()
    config = _build_config(request.session_id)

    try:
        result = await graph.ainvoke(
            {"messages": [HumanMessage(content=request.message)]},
            config,
        )
        return ChatResponse(
            response=result.get("itinerary", "I'm not sure how to help with that. Try telling me where you'd like to travel!"),
            session_id=request.session_id,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/chat/stream")
async def chat_stream(request: ChatRequest):
    """Send a message and receive a token-streamed SSE response."""
    graph = get_graph()
    config = _build_config(request.session_id)

    async def event_generator():
        try:
            result = await graph.ainvoke(
                {"messages": [HumanMessage(content=request.message)]},
                config,
            )
            text = result.get(
                "itinerary",
                "I'm not sure how to help with that. Try telling me where you'd like to travel!",
            )
            # Stream word-by-word for a typewriter effect
            for word in text.split(" "):
                chunk = json.dumps({"type": "token", "content": word + " "})
                yield f"data: {chunk}\n\n"
                await asyncio.sleep(0.03)

            done = json.dumps({"type": "done", "content": ""})
            yield f"data: {done}\n\n"

        except Exception as exc:
            error = json.dumps({"type": "error", "content": str(exc)})
            yield f"data: {error}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/health")
async def health():
    return {"status": "ok", "service": "traveldo"}
