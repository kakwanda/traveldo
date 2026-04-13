from pydantic import BaseModel, Field
from typing import Literal


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    session_id: str = Field(..., description="Unique session identifier for conversation continuity")


class ChatResponse(BaseModel):
    response: str
    session_id: str


class StreamChunk(BaseModel):
    type: Literal["token", "done", "error"]
    content: str = ""
