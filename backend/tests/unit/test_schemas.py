import pytest
from pydantic import ValidationError

from app.models.schemas import ChatMessage, ChatRequest, ChatResponse, StreamChunk


class TestChatMessage:
    def test_valid_user_message(self):
        msg = ChatMessage(role="user", content="Hello")
        assert msg.role == "user"
        assert msg.content == "Hello"

    def test_valid_assistant_message(self):
        msg = ChatMessage(role="assistant", content="Hi there!")
        assert msg.role == "assistant"

    def test_invalid_role_raises(self):
        with pytest.raises(ValidationError) as exc_info:
            ChatMessage(role="system", content="oops")
        assert "role" in str(exc_info.value)

    def test_missing_content_raises(self):
        with pytest.raises(ValidationError):
            ChatMessage(role="user")


class TestChatRequest:
    def test_valid_request(self):
        req = ChatRequest(message="I want to visit Japan", session_id="abc-123")
        assert req.message == "I want to visit Japan"
        assert req.session_id == "abc-123"

    def test_empty_message_raises(self):
        with pytest.raises(ValidationError) as exc_info:
            ChatRequest(message="", session_id="abc-123")
        assert "message" in str(exc_info.value)

    def test_message_too_long_raises(self):
        with pytest.raises(ValidationError):
            ChatRequest(message="x" * 2001, session_id="abc-123")

    def test_max_length_message_is_valid(self):
        req = ChatRequest(message="x" * 2000, session_id="abc-123")
        assert len(req.message) == 2000

    def test_missing_session_id_raises(self):
        with pytest.raises(ValidationError):
            ChatRequest(message="Hello")


class TestChatResponse:
    def test_valid_response(self):
        resp = ChatResponse(response="Day 1: Tokyo", session_id="abc-123")
        assert resp.response == "Day 1: Tokyo"
        assert resp.session_id == "abc-123"


class TestStreamChunk:
    def test_token_chunk(self):
        chunk = StreamChunk(type="token", content="Hello ")
        assert chunk.type == "token"
        assert chunk.content == "Hello "

    def test_done_chunk(self):
        chunk = StreamChunk(type="done")
        assert chunk.type == "done"
        assert chunk.content == ""

    def test_error_chunk(self):
        chunk = StreamChunk(type="error", content="Something went wrong")
        assert chunk.type == "error"

    def test_invalid_type_raises(self):
        with pytest.raises(ValidationError):
            StreamChunk(type="unknown")
