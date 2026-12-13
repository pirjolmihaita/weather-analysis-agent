"""Open-Meteo weather tools, served to the agent by mcp_server.py.

Tool design notes (what the LLM actually sees):
- The function name, the docstring and the Field(description=...) of each
  parameter become the tool schema sent to the model. Write them for the
  model, not for humans.
- Tools take a city name, not coordinates: small models are bad at
  chaining "geocode -> forecast", so the tool does that internally.
- Tools return compact, already-interpreted data (with risks computed),
  not the raw API response.
"""
from typing import Annotated

import requests
from mcp.server.mcpserver.exceptions import ToolError as McpToolError
from pydantic import Field

import config
from tools.risk_analysis import analyze_day

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
TIMEOUT = 15


class ToolError(McpToolError):
    """An error the model should see and can react to (e.g. unknown city).

    It inherits MCP's ToolError on purpose: MCP hides the message of any
    OTHER exception (it may leak internals) and the model only sees
    "Error executing tool ...". A ToolError means "expected, safe to show"."""


# Words people put before a place name that the geocoding API does not understand.
PLACE_PREFIXES = ("comuna", "com.", "satul", "sat", "orasul", "oras", "municipiul", "judetul")


def _clean_place_name(city: str) -> str:
    """'comuna alunu' -> 'alunu'. Make the tool forgiving instead of
    expecting the model to always send a perfectly clean name."""
    words = city.strip().split()
    while len(words) > 1 and words[0].lower() in PLACE_PREFIXES:
        words = words[1:]
    return " ".join(words)


def _geocode(city: str) -> dict:
    city = _clean_place_name(city)
    response = requests.get(
        GEOCODING_URL,
        params={"name": city, "count": 1, "language": "ro"},
        timeout=TIMEOUT,
    )
    response.raise_for_status()
    results = response.json().get("results")
    if not results:
        raise ToolError(f"Orasul '{city}' nu a fost gasit. Verifica numele.")
    place = results[0]
    return {
        "name": place["name"],
        "country": place.get("country"),
        "latitude": place["latitude"],
        "longitude": place["longitude"],
    }


CityArg = Annotated[str, Field(description=(
    'Place name exactly as the user wrote it: city, town or village '
    '(e.g. "Timisoara", "Cluj-Napoca", "Alunu").'
))]

DaysArg = Annotated[int, Field(description=(
    "How many days to return, starting with today (1-7). "
    "today = 1, tomorrow (maine) = 2, day after tomorrow (poimaine) = 3."
))]


def get_weather_forecast(city: CityArg, days: DaysArg = 2) -> dict:
    """Get the daily weather forecast for a place, with risks already analyzed
    (frost, black ice, heavy rain, strong wind). Use this for questions about
    today, tomorrow or the next days. Returns the location and a list of days
    with temperatures, precipitation, wind and risks."""
    days = max(1, min(int(days), 7))
    place = _geocode(city)

    response = requests.get(
        FORECAST_URL,
        params={
            "latitude": place["latitude"],
            "longitude": place["longitude"],
            "daily": [
                "temperature_2m_min",
                "temperature_2m_max",
                "precipitation_probability_max",
                "precipitation_sum",
                "wind_speed_10m_max",
            ],
            "timezone": config.TIMEZONE,
            "forecast_days": days,
        },
        timeout=TIMEOUT,
    )
    response.raise_for_status()
    daily = response.json()["daily"]

    forecast = []
    for i, date in enumerate(daily["time"]):
        day = {
            "date": date,
            "temperature_min": daily["temperature_2m_min"][i],
            "temperature_max": daily["temperature_2m_max"][i],
            "precipitation_probability": daily["precipitation_probability_max"][i],
            "precipitation_mm": daily["precipitation_sum"][i],
            "wind_max_kmh": daily["wind_speed_10m_max"][i],
        }
        day["risks"] = analyze_day(day)
        forecast.append(day)

    return {"location": place, "forecast": forecast}


def get_current_weather(city: CityArg) -> dict:
    """Get the weather right now in a place. Use this only for questions about
    the current moment ("acum", "in momentul asta"), not for forecasts.
    Returns temperature, feels-like temperature, precipitation and wind."""
    place = _geocode(city)

    response = requests.get(
        FORECAST_URL,
        params={
            "latitude": place["latitude"],
            "longitude": place["longitude"],
            "current": [
                "temperature_2m",
                "apparent_temperature",
                "precipitation",
                "wind_speed_10m",
            ],
            "timezone": config.TIMEZONE,
        },
        timeout=TIMEOUT,
    )
    response.raise_for_status()
    current = response.json()["current"]

    return {
        "location": place,
        "time": current["time"],
        "temperature": current["temperature_2m"],
        "feels_like": current["apparent_temperature"],
        "precipitation_mm": current["precipitation"],
        "wind_kmh": current["wind_speed_10m"],
    }
