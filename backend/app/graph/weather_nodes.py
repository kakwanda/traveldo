"""
Weather Agent nodes.

Invoked when the user asks about weather at any destination.
Spins up the Traveldo Weather MCP server (Python subprocess, stdio transport),
calls get_weather, then has Claude format a natural-language response.
"""
import json
import sys
from pathlib import Path

from langchain_core.messages import HumanMessage, SystemMessage
from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client

from .nodes import get_llm
from .state import TravelState

_WEATHER_SERVER_PATH = Path(__file__).parent.parent / "mcp_servers" / "weather_server.py"

_WEATHER_SERVER_PARAMS = StdioServerParameters(
    command=sys.executable,
    args=[str(_WEATHER_SERVER_PATH)],
)

_EXTRACT_LOCATION_SYSTEM = """You are a location extractor.
Given a user message, return ONLY a JSON object with one key:
  { "location": "<city or destination name>" }

If no specific location is mentioned, use the destination from preferences if available.
If there is truly no location to infer, return:
  { "location": null }

Respond with valid JSON only. No explanation."""

_FORMAT_WEATHER_SYSTEM = """You are Traveldo, a travel assistant.
The user asked about weather. You have been given structured weather data.
Write a friendly, concise plain-text response (3–6 lines) that:
- States the current conditions clearly
- Mentions the 3-day forecast highlights
- Adds one short travel tip relevant to the conditions
Keep it conversational. No markdown. Monospace terminal display."""


async def _fetch_weather(location: str) -> dict | None:
    """Call the weather MCP server and return parsed JSON, or None on failure."""
    try:
        async with stdio_client(_WEATHER_SERVER_PARAMS) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                result = await session.call_tool("get_weather", {"location": location})
                if result.isError or not result.content:
                    return None
                return json.loads(result.content[0].text)
    except Exception:
        return None


async def handle_weather(state: TravelState) -> dict:
    """
    Weather Agent entry point.
    1. Extracts the location from the user's message (LLM).
    2. Fetches live weather via the Python MCP server.
    3. Formats a natural-language response (LLM).
    """
    llm = get_llm()
    prefs = state.get("preferences", {})

    # ── 1. Extract location ──────────────────────────────────────────────────
    extract_messages = [
        SystemMessage(content=_EXTRACT_LOCATION_SYSTEM),
        *state["messages"],
        HumanMessage(
            content=f"Preferences so far: {json.dumps(prefs)}\n\nWhat location is the user asking about?"
        ),
    ]
    loc_response = llm.invoke(extract_messages)

    try:
        location = json.loads(loc_response.content).get("location")
    except (json.JSONDecodeError, AttributeError):
        location = None

    if not location:
        return {
            "itinerary": (
                "Which city or destination would you like the weather for? "
                "Just name the place and I'll pull the current conditions and forecast."
            ),
            "needs_clarification": True,
        }

    # ── 2. Fetch weather from MCP server ─────────────────────────────────────
    weather = await _fetch_weather(location)

    if not weather or "error" in weather:
        return {
            "itinerary": (
                f"I couldn't retrieve weather data for {location!r}. "
                "Please try a more specific city name."
            ),
            "needs_clarification": False,
        }

    # ── 3. Format response ───────────────────────────────────────────────────
    format_messages = [
        SystemMessage(content=_FORMAT_WEATHER_SYSTEM),
        *state["messages"],
        HumanMessage(content=f"Weather data:\n{json.dumps(weather, indent=2)}"),
    ]
    response = llm.invoke(format_messages)

    return {
        "itinerary": response.content,
        "needs_clarification": False,
    }
