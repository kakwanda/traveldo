"""
Traveldo Weather MCP Server.

A self-contained Python MCP server that wraps the Open-Meteo API.
Open-Meteo is free, requires no API key, and covers the entire world.

Run standalone:
    python -m app.mcp_servers.weather_server

Or launched automatically as a subprocess by weather_nodes.py via stdio transport.
"""
import asyncio
import json
import httpx
import mcp.types as types
from mcp.server import Server
from mcp.server.stdio import stdio_server

GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
WEATHER_URL  = "https://api.open-meteo.com/v1/forecast"

# WMO Weather interpretation codes → human-readable strings
_WMO_CODES: dict[int, str] = {
    0: "Clear sky",
    1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
    45: "Foggy", 48: "Icy fog",
    51: "Light drizzle", 53: "Moderate drizzle", 55: "Dense drizzle",
    61: "Slight rain", 63: "Moderate rain", 65: "Heavy rain",
    71: "Slight snow", 73: "Moderate snow", 75: "Heavy snow", 77: "Snow grains",
    80: "Slight rain showers", 81: "Moderate rain showers", 82: "Violent rain showers",
    85: "Slight snow showers", 86: "Heavy snow showers",
    95: "Thunderstorm", 96: "Thunderstorm with hail", 99: "Thunderstorm with heavy hail",
}


def _wmo(code: int) -> str:
    return _WMO_CODES.get(code, f"Unknown ({code})")


server = Server("traveldo-weather")


@server.list_tools()
async def list_tools() -> list[types.Tool]:
    return [
        types.Tool(
            name="get_weather",
            description=(
                "Get current weather conditions and a 3-day forecast for any city "
                "or destination worldwide. Uses Open-Meteo — free, no API key required."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "location": {
                        "type": "string",
                        "description": "City, region, or country name (e.g. 'Tokyo', 'Paris, France', 'New York').",
                    }
                },
                "required": ["location"],
            },
        )
    ]


@server.call_tool()
async def call_tool(name: str, arguments: dict) -> list[types.TextContent]:
    if name != "get_weather":
        raise ValueError(f"Unknown tool: {name!r}")

    location: str = arguments["location"]

    async with httpx.AsyncClient(timeout=10) as client:
        # ── 1. Geocode ───────────────────────────────────────────────────────
        geo = await client.get(
            GEOCODE_URL,
            params={"name": location, "count": 1, "language": "en", "format": "json"},
        )
        geo.raise_for_status()
        geo_json = geo.json()

        if not geo_json.get("results"):
            payload = {"error": f"Location not found: {location!r}"}
            return [types.TextContent(type="text", text=json.dumps(payload))]

        result  = geo_json["results"][0]
        lat     = result["latitude"]
        lon     = result["longitude"]
        city    = result.get("name", location)
        country = result.get("country", "")
        tz      = result.get("timezone", "auto")

        # ── 2. Fetch weather ─────────────────────────────────────────────────
        wx = await client.get(
            WEATHER_URL,
            params={
                "latitude":  lat,
                "longitude": lon,
                "timezone":  tz,
                "current": ",".join([
                    "temperature_2m",
                    "apparent_temperature",
                    "relative_humidity_2m",
                    "precipitation",
                    "weather_code",
                    "wind_speed_10m",
                ]),
                "daily": ",".join([
                    "temperature_2m_max",
                    "temperature_2m_min",
                    "precipitation_sum",
                    "weather_code",
                ]),
                "forecast_days": 4,
            },
        )
        wx.raise_for_status()
        wx_json = wx.json()

        cur   = wx_json.get("current", {})
        daily = wx_json.get("daily", {})

        payload = {
            "location": f"{city}, {country}".strip(", "),
            "current": {
                "condition":       _wmo(cur.get("weather_code", 0)),
                "temperature_c":   cur.get("temperature_2m"),
                "feels_like_c":    cur.get("apparent_temperature"),
                "humidity_pct":    cur.get("relative_humidity_2m"),
                "wind_speed_kmh":  cur.get("wind_speed_10m"),
                "precipitation_mm": cur.get("precipitation"),
            },
            "forecast": [
                {
                    "date":             daily["time"][i],
                    "condition":        _wmo(daily["weather_code"][i]),
                    "max_c":            daily["temperature_2m_max"][i],
                    "min_c":            daily["temperature_2m_min"][i],
                    "precipitation_mm": daily["precipitation_sum"][i],
                }
                for i in range(1, min(4, len(daily.get("time", []))))
            ],
        }

    return [types.TextContent(type="text", text=json.dumps(payload))]


async def main() -> None:
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            server.create_initialization_options(),
        )


if __name__ == "__main__":
    asyncio.run(main())
