"""
Unit tests for weather_nodes.py — the handle_weather LangGraph node.
All MCP subprocess calls and LLM calls are mocked.
"""
import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from langchain_core.messages import HumanMessage


def make_state(message="What's the weather in Tokyo?", preferences=None):
    return {
        "messages": [HumanMessage(content=message)],
        "preferences": preferences or {},
        "itinerary": "",
        "needs_clarification": False,
        "interview_active": False,
    }


def make_llm_response(content: str) -> MagicMock:
    mock = MagicMock()
    mock.content = content
    return mock


SAMPLE_WEATHER = {
    "location": "Tokyo, Japan",
    "current": {
        "condition": "Mainly clear",
        "temperature_c": 20.5,
        "feels_like_c": 19.0,
        "humidity_pct": 60,
        "wind_speed_kmh": 10.0,
        "precipitation_mm": 0.0,
    },
    "forecast": [
        {"date": "2026-04-14", "condition": "Overcast",     "max_c": 21.0, "min_c": 12.0, "precipitation_mm": 0.0},
        {"date": "2026-04-15", "condition": "Slight rain",  "max_c": 18.0, "min_c": 11.0, "precipitation_mm": 4.4},
        {"date": "2026-04-16", "condition": "Dense drizzle","max_c": 19.0, "min_c": 10.0, "precipitation_mm": 2.6},
    ],
}


class TestHandleWeather:
    @pytest.mark.asyncio
    async def test_returns_itinerary_string(self):
        from app.graph.weather_nodes import handle_weather

        with patch("app.graph.weather_nodes.get_llm") as mock_llm, \
             patch("app.graph.weather_nodes._fetch_weather", new_callable=AsyncMock) as mock_fetch:

            mock_llm.return_value.invoke.side_effect = [
                make_llm_response('{"location": "Tokyo"}'),
                make_llm_response("Tokyo is mainly clear at 20°C. Pack a light jacket."),
            ]
            mock_fetch.return_value = SAMPLE_WEATHER

            result = await handle_weather(make_state())

        assert isinstance(result["itinerary"], str)
        assert len(result["itinerary"]) > 0

    @pytest.mark.asyncio
    async def test_needs_clarification_false_when_weather_found(self):
        from app.graph.weather_nodes import handle_weather

        with patch("app.graph.weather_nodes.get_llm") as mock_llm, \
             patch("app.graph.weather_nodes._fetch_weather", new_callable=AsyncMock) as mock_fetch:

            mock_llm.return_value.invoke.side_effect = [
                make_llm_response('{"location": "Paris"}'),
                make_llm_response("Paris is partly cloudy."),
            ]
            mock_fetch.return_value = SAMPLE_WEATHER

            result = await handle_weather(make_state("Weather in Paris?"))

        assert result["needs_clarification"] is False

    @pytest.mark.asyncio
    async def test_asks_for_location_when_none_extracted(self):
        from app.graph.weather_nodes import handle_weather

        with patch("app.graph.weather_nodes.get_llm") as mock_llm:
            mock_llm.return_value.invoke.return_value = make_llm_response('{"location": null}')

            result = await handle_weather(make_state("What's the weather like?"))

        assert result["needs_clarification"] is True
        assert isinstance(result["itinerary"], str)

    @pytest.mark.asyncio
    async def test_asks_for_location_on_invalid_json_from_llm(self):
        from app.graph.weather_nodes import handle_weather

        with patch("app.graph.weather_nodes.get_llm") as mock_llm:
            mock_llm.return_value.invoke.return_value = make_llm_response("not json at all")

            result = await handle_weather(make_state("Weather?"))

        assert result["needs_clarification"] is True

    @pytest.mark.asyncio
    async def test_graceful_response_when_mcp_returns_none(self):
        from app.graph.weather_nodes import handle_weather

        with patch("app.graph.weather_nodes.get_llm") as mock_llm, \
             patch("app.graph.weather_nodes._fetch_weather", new_callable=AsyncMock) as mock_fetch:

            mock_llm.return_value.invoke.return_value = make_llm_response('{"location": "Nowhere"}')
            mock_fetch.return_value = None

            result = await handle_weather(make_state())

        assert result["needs_clarification"] is False
        assert isinstance(result["itinerary"], str)

    @pytest.mark.asyncio
    async def test_graceful_response_when_mcp_returns_error(self):
        from app.graph.weather_nodes import handle_weather

        with patch("app.graph.weather_nodes.get_llm") as mock_llm, \
             patch("app.graph.weather_nodes._fetch_weather", new_callable=AsyncMock) as mock_fetch:

            mock_llm.return_value.invoke.return_value = make_llm_response('{"location": "XYZ"}')
            mock_fetch.return_value = {"error": "Location not found"}

            result = await handle_weather(make_state())

        assert result["needs_clarification"] is False
        assert isinstance(result["itinerary"], str)

    @pytest.mark.asyncio
    async def test_fetches_with_extracted_location(self):
        from app.graph.weather_nodes import handle_weather

        with patch("app.graph.weather_nodes.get_llm") as mock_llm, \
             patch("app.graph.weather_nodes._fetch_weather", new_callable=AsyncMock) as mock_fetch:

            mock_llm.return_value.invoke.side_effect = [
                make_llm_response('{"location": "Lisbon"}'),
                make_llm_response("Lisbon is sunny."),
            ]
            mock_fetch.return_value = SAMPLE_WEATHER

            await handle_weather(make_state("What's the weather in Lisbon?"))

        mock_fetch.assert_called_once_with("Lisbon")

    @pytest.mark.asyncio
    async def test_uses_destination_preference_as_fallback(self):
        """LLM receives preference context — if message has no city it can use preferences."""
        from app.graph.weather_nodes import handle_weather

        with patch("app.graph.weather_nodes.get_llm") as mock_llm, \
             patch("app.graph.weather_nodes._fetch_weather", new_callable=AsyncMock) as mock_fetch:

            mock_llm.return_value.invoke.side_effect = [
                make_llm_response('{"location": "Kyoto"}'),
                make_llm_response("Kyoto is mild."),
            ]
            mock_fetch.return_value = SAMPLE_WEATHER

            result = await handle_weather(
                make_state("How's the weather there?", preferences={"destination": "Kyoto"})
            )

        assert result["needs_clarification"] is False
