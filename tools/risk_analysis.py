"""Weather risk analysis.

Deterministic rules live in plain Python, not in the prompt: they are
reliable, testable and the model only has to explain the result.
"""

FROST_TEMP = 0.0
BLACK_ICE_TEMP = 1.0          # roads can freeze slightly above 0 C
BLACK_ICE_PRECIP_PROB = 40    # %
HEAVY_RAIN_MM = 20.0
STRONG_WIND_KMH = 50.0


def analyze_day(day: dict) -> list[str]:
    """Return the list of risks for one forecast day.

    Expects the keys produced by tools.weather.get_weather_forecast.
    Missing values (None) are treated as "no data" and never raise.
    """
    risks = []

    t_min = day.get("temperature_min")
    precip_prob = day.get("precipitation_probability") or 0
    precip_mm = day.get("precipitation_mm") or 0
    wind = day.get("wind_max_kmh") or 0

    if t_min is not None and t_min < FROST_TEMP:
        risks.append("frost")

    wet = precip_prob >= BLACK_ICE_PRECIP_PROB or precip_mm > 0
    if t_min is not None and t_min <= BLACK_ICE_TEMP and wet:
        risks.append("black_ice")

    if precip_mm >= HEAVY_RAIN_MM:
        risks.append("heavy_precipitation")

    if wind >= STRONG_WIND_KMH:
        risks.append("strong_wind")

    return risks
