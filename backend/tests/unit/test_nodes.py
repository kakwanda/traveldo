from unittest.mock import MagicMock, patch

import pytest
from langchain_core.messages import HumanMessage

from app.graph.nodes import (
    classify_intent,
    generate_itinerary,
    handle_off_topic,
    refine_itinerary,
    route_intent,
)


def make_llm_response(content: str) -> MagicMock:
    mock = MagicMock()
    mock.content = content
    return mock


def make_state(messages=None, preferences=None, itinerary="", intent="new_request"):
    return {
        "messages": messages or [HumanMessage(content="test")],
        "preferences": preferences or {},
        "itinerary": itinerary,
        "intent": intent,
        "needs_clarification": False,
    }


# ─── classify_intent ──────────────────────────────────────────────────────────

class TestClassifyIntent:
    def test_extracts_new_request_with_preferences(self):
        json_response = '{"intent": "new_request", "preferences": {"destination": "Japan", "duration": "2 weeks"}}'
        with patch("app.graph.nodes.get_llm") as mock_get_llm:
            mock_get_llm.return_value.invoke.return_value = make_llm_response(json_response)
            result = classify_intent(make_state())

        assert result["intent"] == "new_request"
        assert result["preferences"]["destination"] == "Japan"
        assert result["preferences"]["duration"] == "2 weeks"

    def test_extracts_refinement_intent(self):
        json_response = '{"intent": "refinement", "preferences": {}}'
        with patch("app.graph.nodes.get_llm") as mock_get_llm:
            mock_get_llm.return_value.invoke.return_value = make_llm_response(json_response)
            result = classify_intent(make_state())

        assert result["intent"] == "refinement"

    def test_merges_with_existing_preferences(self):
        json_response = '{"intent": "clarification", "preferences": {"interests": ["food", "hiking"]}}'
        existing = {"destination": "Japan", "duration": "2 weeks"}
        with patch("app.graph.nodes.get_llm") as mock_get_llm:
            mock_get_llm.return_value.invoke.return_value = make_llm_response(json_response)
            result = classify_intent(make_state(preferences=existing))

        assert result["preferences"]["destination"] == "Japan"
        assert result["preferences"]["interests"] == ["food", "hiking"]

    def test_falls_back_on_invalid_json(self):
        with patch("app.graph.nodes.get_llm") as mock_get_llm:
            mock_get_llm.return_value.invoke.return_value = make_llm_response("not json at all")
            result = classify_intent(make_state())

        assert result["intent"] == "new_request"

    def test_preserves_existing_preferences_on_json_error(self):
        existing = {"destination": "Paris"}
        with patch("app.graph.nodes.get_llm") as mock_get_llm:
            mock_get_llm.return_value.invoke.return_value = make_llm_response("{bad}")
            result = classify_intent(make_state(preferences=existing))

        assert result["preferences"]["destination"] == "Paris"

    def test_ignores_null_preference_values(self):
        json_response = '{"intent": "new_request", "preferences": {"destination": "Japan", "budget": null}}'
        with patch("app.graph.nodes.get_llm") as mock_get_llm:
            mock_get_llm.return_value.invoke.return_value = make_llm_response(json_response)
            result = classify_intent(make_state())

        assert "budget" not in result["preferences"] or not result["preferences"].get("budget")


# ─── generate_itinerary ───────────────────────────────────────────────────────

class TestGenerateItinerary:
    def test_generates_itinerary_when_preferences_complete(self):
        prefs = {"destination": "Japan", "duration": "2 weeks"}
        with patch("app.graph.nodes.get_llm") as mock_get_llm:
            mock_get_llm.return_value.invoke.return_value = make_llm_response("Day 1: Tokyo arrival")
            result = generate_itinerary(make_state(preferences=prefs))

        assert result["itinerary"] == "Day 1: Tokyo arrival"
        assert result["needs_clarification"] is False

    def test_asks_for_destination_when_missing(self):
        prefs = {"duration": "1 week"}
        with patch("app.graph.nodes.get_llm") as mock_get_llm:
            mock_get_llm.return_value.invoke.return_value = make_llm_response("Where would you like to go?")
            result = generate_itinerary(make_state(preferences=prefs))

        assert result["needs_clarification"] is True

    def test_asks_for_duration_when_missing(self):
        prefs = {"destination": "Paris"}
        with patch("app.graph.nodes.get_llm") as mock_get_llm:
            mock_get_llm.return_value.invoke.return_value = make_llm_response("How long is your trip?")
            result = generate_itinerary(make_state(preferences=prefs))

        assert result["needs_clarification"] is True

    def test_asks_for_both_when_no_preferences(self):
        with patch("app.graph.nodes.get_llm") as mock_get_llm:
            mock_get_llm.return_value.invoke.return_value = make_llm_response("Where and for how long?")
            result = generate_itinerary(make_state())

        assert result["needs_clarification"] is True

    def test_returns_string_itinerary(self):
        prefs = {"destination": "Tokyo", "duration": "3 days"}
        with patch("app.graph.nodes.get_llm") as mock_get_llm:
            mock_get_llm.return_value.invoke.return_value = make_llm_response("Day 1...")
            result = generate_itinerary(make_state(preferences=prefs))

        assert isinstance(result["itinerary"], str)
        assert len(result["itinerary"]) > 0


# ─── refine_itinerary ─────────────────────────────────────────────────────────

class TestRefineItinerary:
    def test_returns_updated_itinerary(self):
        state = make_state(itinerary="Day 1: Tokyo")
        with patch("app.graph.nodes.get_llm") as mock_get_llm:
            mock_get_llm.return_value.invoke.return_value = make_llm_response("Day 1: Tokyo (updated)")
            result = refine_itinerary(state)

        assert result["itinerary"] == "Day 1: Tokyo (updated)"
        assert result["needs_clarification"] is False

    def test_handles_empty_existing_itinerary(self):
        state = make_state(itinerary="")
        with patch("app.graph.nodes.get_llm") as mock_get_llm:
            mock_get_llm.return_value.invoke.return_value = make_llm_response("New itinerary")
            result = refine_itinerary(state)

        assert result["itinerary"] == "New itinerary"


# ─── handle_off_topic ─────────────────────────────────────────────────────────

class TestHandleOffTopic:
    def test_returns_redirect_message(self):
        result = handle_off_topic(make_state())
        assert isinstance(result["itinerary"], str)
        assert len(result["itinerary"]) > 0
        assert result["needs_clarification"] is False

    def test_message_mentions_traveldo(self):
        result = handle_off_topic(make_state())
        assert "Traveldo" in result["itinerary"] or "travel" in result["itinerary"].lower()


# ─── route_intent ─────────────────────────────────────────────────────────────

class TestRouteIntent:
    @pytest.mark.parametrize("intent,expected_node", [
        ("new_request", "generate_itinerary"),
        ("clarification", "generate_itinerary"),
        ("refinement", "refine_itinerary"),
        ("off_topic", "handle_off_topic"),
        ("undecided", "start_interview"),
        ("interview_response", "continue_interview"),
        ("weather_query", "handle_weather"),
    ])
    def test_routes_correctly(self, intent, expected_node):
        state = make_state(intent=intent)
        assert route_intent(state) == expected_node

    def test_unknown_intent_defaults_to_generate(self):
        state = make_state(intent="totally_unknown")
        assert route_intent(state) == "generate_itinerary"
