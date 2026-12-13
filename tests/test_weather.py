"""Tests for the Open-Meteo weather tools (HTTP is mocked, no network)."""
import unittest
from unittest.mock import MagicMock, patch

from mcp import Client

import mcp_server
from agent import execute_tool
from tools.weather import ToolError, get_weather_forecast

GEO = {"results": [{"name": "Cluj-Napoca", "country": "Romania", "latitude": 46.77, "longitude": 23.6}]}
FORECAST = {
    "daily": {
        "time": ["2026-12-12", "2026-12-13"],
        "temperature_2m_min": [2.0, -3.0],
        "temperature_2m_max": [8.0, 1.0],
        "precipitation_probability_max": [10, 80],
        "precipitation_sum": [0.0, 4.0],
        "wind_speed_10m_max": [12.0, 20.0],
    }
}


def fake_get(*responses):
    mocks = []
    for payload in responses:
        m = MagicMock()
        m.json.return_value = payload
        m.raise_for_status.return_value = None
        mocks.append(m)
    return patch("tools.weather.requests.get", side_effect=mocks)


class TestWeatherForecast(unittest.TestCase):
    def test_forecast_includes_risks(self):
        with fake_get(GEO, FORECAST):
            result = get_weather_forecast("Cluj", days=2)

        self.assertEqual(result["location"]["name"], "Cluj-Napoca")
        self.assertEqual(len(result["forecast"]), 2)
        tomorrow = result["forecast"][1]
        self.assertEqual(tomorrow["temperature_min"], -3.0)
        self.assertIn("frost", tomorrow["risks"])
        self.assertIn("black_ice", tomorrow["risks"])

    def test_unknown_city_raises_tool_error(self):
        with fake_get({}):
            with self.assertRaises(ToolError):
                get_weather_forecast("Xyzabc")

    def test_days_are_clamped_and_string_is_accepted(self):
        with fake_get(GEO, FORECAST) as mock_get:
            get_weather_forecast("Cluj", days="30")
        self.assertEqual(mock_get.call_args.kwargs["params"]["forecast_days"], 7)


class TestCleanPlaceName(unittest.TestCase):
    def test_strips_prefixes(self):
        from tools.weather import _clean_place_name
        self.assertEqual(_clean_place_name("comuna alunu"), "alunu")
        self.assertEqual(_clean_place_name("Municipiul Cluj-Napoca"), "Cluj-Napoca")
        self.assertEqual(_clean_place_name("Timisoara"), "Timisoara")


class TestMcpServer(unittest.IsolatedAsyncioTestCase):
    """Talk to the MCP server in-process (no subprocess, no network)."""

    async def call(self, name, arguments):
        async with Client(mcp_server.mcp) as client:
            return await execute_tool(client, name, arguments)

    async def test_server_lists_both_tools_with_param_descriptions(self):
        async with Client(mcp_server.mcp) as client:
            tools = {t.name: t for t in (await client.list_tools()).tools}
        self.assertEqual(set(tools), {"get_weather_forecast", "get_current_weather"})
        props = tools["get_weather_forecast"].input_schema["properties"]
        self.assertIn("poimaine", props["days"]["description"])

    async def test_tool_call_goes_through_mcp(self):
        with fake_get(GEO, FORECAST):
            result = await self.call("get_weather_forecast", {"city": "Cluj", "days": 2})
        self.assertIn("Cluj-Napoca", result["result"])

    async def test_unknown_tool_returns_error(self):
        result = await self.call("does_not_exist", {})
        self.assertIn("error", result)

    async def test_tool_error_is_returned_not_raised(self):
        with fake_get({}):
            result = await self.call("get_weather_forecast", {"city": "Xyzabc"})
        self.assertIn("nu a fost gasit", result["error"])

    async def test_bad_arguments_return_error(self):
        result = await self.call("get_weather_forecast", {"oras": "Cluj"})
        self.assertIn("error", result)


if __name__ == "__main__":
    unittest.main()
