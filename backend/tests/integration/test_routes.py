import json
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


def mock_graph_with_response(itinerary: str) -> MagicMock:
    """Return a mock LangGraph that always produces the given itinerary."""
    mock = MagicMock()
    mock.invoke.return_value = {"itinerary": itinerary}
    return mock


# ─── Health ───────────────────────────────────────────────────────────────────

class TestHealth:
    def test_returns_200(self, client):
        resp = client.get("/api/health")
        assert resp.status_code == 200

    def test_returns_ok_status(self, client):
        resp = client.get("/api/health")
        body = resp.json()
        assert body["status"] == "ok"
        assert body["service"] == "traveldo"


# ─── POST /api/chat ───────────────────────────────────────────────────────────

class TestChat:
    def test_valid_request_returns_200(self, client):
        mock_graph = mock_graph_with_response("Day 1: Tokyo")
        with patch("app.api.routes.get_graph", return_value=mock_graph):
            resp = client.post(
                "/api/chat",
                json={"message": "I want to visit Japan", "session_id": "test-session"},
            )
        assert resp.status_code == 200

    def test_response_contains_itinerary(self, client):
        mock_graph = mock_graph_with_response("Day 1: Tokyo arrival")
        with patch("app.api.routes.get_graph", return_value=mock_graph):
            resp = client.post(
                "/api/chat",
                json={"message": "Japan trip", "session_id": "sess-001"},
            )
        body = resp.json()
        assert body["response"] == "Day 1: Tokyo arrival"

    def test_response_echoes_session_id(self, client):
        mock_graph = mock_graph_with_response("Some itinerary")
        with patch("app.api.routes.get_graph", return_value=mock_graph):
            resp = client.post(
                "/api/chat",
                json={"message": "Hello", "session_id": "my-session-xyz"},
            )
        assert resp.json()["session_id"] == "my-session-xyz"

    def test_empty_message_returns_422(self, client):
        resp = client.post(
            "/api/chat",
            json={"message": "", "session_id": "sess-001"},
        )
        assert resp.status_code == 422

    def test_message_too_long_returns_422(self, client):
        resp = client.post(
            "/api/chat",
            json={"message": "x" * 2001, "session_id": "sess-001"},
        )
        assert resp.status_code == 422

    def test_missing_session_id_returns_422(self, client):
        resp = client.post(
            "/api/chat",
            json={"message": "Hello"},
        )
        assert resp.status_code == 422

    def test_graph_error_returns_500(self, client):
        mock_graph = MagicMock()
        mock_graph.invoke.side_effect = RuntimeError("LLM unavailable")
        with patch("app.api.routes.get_graph", return_value=mock_graph):
            resp = client.post(
                "/api/chat",
                json={"message": "Hello", "session_id": "sess-err"},
            )
        assert resp.status_code == 500

    def test_fallback_response_when_itinerary_missing(self, client):
        mock_graph = MagicMock()
        mock_graph.invoke.return_value = {}  # no "itinerary" key
        with patch("app.api.routes.get_graph", return_value=mock_graph):
            resp = client.post(
                "/api/chat",
                json={"message": "Hello", "session_id": "sess-fallback"},
            )
        assert resp.status_code == 200
        assert "travel" in resp.json()["response"].lower()

    def test_graph_invoked_with_correct_thread_id(self, client):
        mock_graph = mock_graph_with_response("Itinerary")
        with patch("app.api.routes.get_graph", return_value=mock_graph):
            client.post(
                "/api/chat",
                json={"message": "Hello", "session_id": "unique-thread"},
            )
        call_args = mock_graph.invoke.call_args
        config = call_args[1] if call_args[1] else call_args[0][1]
        assert config["configurable"]["thread_id"] == "unique-thread"


# ─── POST /api/chat/stream ────────────────────────────────────────────────────

class TestChatStream:
    def test_returns_200(self, client):
        mock_graph = mock_graph_with_response("Hello world")
        with patch("app.api.routes.get_graph", return_value=mock_graph):
            resp = client.post(
                "/api/chat/stream",
                json={"message": "Japan trip", "session_id": "stream-sess"},
            )
        assert resp.status_code == 200

    def test_content_type_is_event_stream(self, client):
        mock_graph = mock_graph_with_response("Hello world")
        with patch("app.api.routes.get_graph", return_value=mock_graph):
            resp = client.post(
                "/api/chat/stream",
                json={"message": "Japan", "session_id": "stream-sess"},
            )
        assert "text/event-stream" in resp.headers["content-type"]

    def test_stream_contains_sse_data_lines(self, client):
        mock_graph = mock_graph_with_response("Day 1 Tokyo")
        with patch("app.api.routes.get_graph", return_value=mock_graph):
            resp = client.post(
                "/api/chat/stream",
                json={"message": "Japan", "session_id": "stream-sess"},
            )
        assert b"data:" in resp.content

    def test_stream_ends_with_done_event(self, client):
        mock_graph = mock_graph_with_response("Short response")
        with patch("app.api.routes.get_graph", return_value=mock_graph):
            resp = client.post(
                "/api/chat/stream",
                json={"message": "Japan", "session_id": "stream-sess"},
            )
        lines = resp.text.strip().split("\n")
        data_lines = [l[6:] for l in lines if l.startswith("data: ")]
        assert len(data_lines) > 0
        last = json.loads(data_lines[-1])
        assert last["type"] == "done"

    def test_stream_tokens_cover_full_response(self, client):
        mock_graph = mock_graph_with_response("Hello world")
        with patch("app.api.routes.get_graph", return_value=mock_graph):
            resp = client.post(
                "/api/chat/stream",
                json={"message": "Japan", "session_id": "stream-sess"},
            )
        lines = resp.text.strip().split("\n")
        data_lines = [l[6:] for l in lines if l.startswith("data: ")]
        chunks = [json.loads(d) for d in data_lines]
        token_text = "".join(c["content"] for c in chunks if c["type"] == "token")
        assert "Hello" in token_text
        assert "world" in token_text

    def test_empty_message_returns_422(self, client):
        resp = client.post(
            "/api/chat/stream",
            json={"message": "", "session_id": "stream-sess"},
        )
        assert resp.status_code == 422
