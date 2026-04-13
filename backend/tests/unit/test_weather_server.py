"""
Unit tests for the Traveldo Weather MCP server.

Tests cover the helper utilities and the tool handler directly,
without starting a subprocess or making real HTTP calls.
"""
import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

# Import the module-level helpers directly
from app.mcp_servers.weather_server import _wmo, call_tool, list_tools


class TestWmoHelper:
    def test_known_code_clear_sky(self):
        assert _wmo(0) == "Clear sky"

    def test_known_code_thunderstorm(self):
        assert _wmo(95) == "Thunderstorm"

    def test_known_code_slight_rain(self):
        assert _wmo(61) == "Slight rain"

    def test_unknown_code_returns_fallback(self):
        result = _wmo(999)
        assert "999" in result

    def test_boundary_code_overcast(self):
        assert _wmo(3) == "Overcast"


class TestListTools:
    @pytest.mark.asyncio
    async def test_returns_one_tool(self):
        tools = await list_tools()
        assert len(tools) == 1

    @pytest.mark.asyncio
    async def test_tool_name_is_get_weather(self):
        tools = await list_tools()
        assert tools[0].name == "get_weather"

    @pytest.mark.asyncio
    async def test_tool_has_description(self):
        tools = await list_tools()
        assert tools[0].description

    @pytest.mark.asyncio
    async def test_tool_schema_requires_location(self):
        tools = await list_tools()
        schema = tools[0].inputSchema
        assert "location" in schema["properties"]
        assert "location" in schema["required"]


class TestCallTool:
    def _make_geo_response(self, name="Tokyo", country="Japan", lat=35.69, lon=139.69):
        return {
            "results": [{
                "name": name,
                "country": country,
                "latitude": lat,
                "longitude": lon,
                "timezone": "Asia/Tokyo",
            }]
        }

    def _make_weather_response(self):
        return {
            "current": {
                "weather_code": 1,
                "temperature_2m": 20.5,
                "apparent_temperature": 19.0,
                "relative_humidity_2m": 60,
                "wind_speed_10m": 10.0,
                "precipitation": 0.0,
            },
            "daily": {
                "time": ["2026-04-13", "2026-04-14", "2026-04-15", "2026-04-16"],
                "weather_code": [1, 3, 61, 2],
                "temperature_2m_max": [22.0, 20.0, 18.0, 21.0],
                "temperature_2m_min": [15.0, 14.0, 12.0, 13.0],
                "precipitation_sum": [0.0, 0.0, 5.2, 0.0],
            },
        }

    @pytest.mark.asyncio
    async def test_returns_text_content(self):
        geo = MagicMock()
        geo.json.return_value = self._make_geo_response()
        geo.raise_for_status = MagicMock()

        wx = MagicMock()
        wx.json.return_value = self._make_weather_response()
        wx.raise_for_status = MagicMock()

        mock_client = AsyncMock()
        mock_client.get = AsyncMock(side_effect=[geo, wx])
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)

        with patch("app.mcp_servers.weather_server.httpx.AsyncClient", return_value=mock_client):
            result = await call_tool("get_weather", {"location": "Tokyo"})

        assert len(result) == 1
        assert result[0].type == "text"

    @pytest.mark.asyncio
    async def test_response_contains_location(self):
        geo = MagicMock()
        geo.json.return_value = self._make_geo_response()
        geo.raise_for_status = MagicMock()
        wx = MagicMock()
        wx.json.return_value = self._make_weather_response()
        wx.raise_for_status = MagicMock()

        mock_client = AsyncMock()
        mock_client.get = AsyncMock(side_effect=[geo, wx])
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)

        with patch("app.mcp_servers.weather_server.httpx.AsyncClient", return_value=mock_client):
            result = await call_tool("get_weather", {"location": "Tokyo"})

        data = json.loads(result[0].text)
        assert "Tokyo" in data["location"]

    @pytest.mark.asyncio
    async def test_response_has_current_and_forecast(self):
        geo = MagicMock()
        geo.json.return_value = self._make_geo_response()
        geo.raise_for_status = MagicMock()
        wx = MagicMock()
        wx.json.return_value = self._make_weather_response()
        wx.raise_for_status = MagicMock()

        mock_client = AsyncMock()
        mock_client.get = AsyncMock(side_effect=[geo, wx])
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)

        with patch("app.mcp_servers.weather_server.httpx.AsyncClient", return_value=mock_client):
            result = await call_tool("get_weather", {"location": "Tokyo"})

        data = json.loads(result[0].text)
        assert "current" in data
        assert "forecast" in data
        assert len(data["forecast"]) == 3

    @pytest.mark.asyncio
    async def test_current_has_expected_fields(self):
        geo = MagicMock()
        geo.json.return_value = self._make_geo_response()
        geo.raise_for_status = MagicMock()
        wx = MagicMock()
        wx.json.return_value = self._make_weather_response()
        wx.raise_for_status = MagicMock()

        mock_client = AsyncMock()
        mock_client.get = AsyncMock(side_effect=[geo, wx])
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)

        with patch("app.mcp_servers.weather_server.httpx.AsyncClient", return_value=mock_client):
            result = await call_tool("get_weather", {"location": "Tokyo"})

        current = json.loads(result[0].text)["current"]
        for field in ("condition", "temperature_c", "feels_like_c", "humidity_pct", "wind_speed_kmh"):
            assert field in current

    @pytest.mark.asyncio
    async def test_location_not_found_returns_error(self):
        geo = MagicMock()
        geo.json.return_value = {"results": []}
        geo.raise_for_status = MagicMock()

        mock_client = AsyncMock()
        mock_client.get = AsyncMock(return_value=geo)
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)

        with patch("app.mcp_servers.weather_server.httpx.AsyncClient", return_value=mock_client):
            result = await call_tool("get_weather", {"location": "ZZZUnknownCity"})

        data = json.loads(result[0].text)
        assert "error" in data

    @pytest.mark.asyncio
    async def test_unknown_tool_raises(self):
        with pytest.raises(ValueError, match="Unknown tool"):
            await call_tool("nonexistent_tool", {})
