"""Tests for weather risk analysis. Run: python -m unittest"""
import unittest

from tools.risk_analysis import analyze_day


def day(**overrides):
    base = {
        "temperature_min": 5,
        "temperature_max": 12,
        "precipitation_probability": 0,
        "precipitation_mm": 0,
        "wind_max_kmh": 10,
    }
    base.update(overrides)
    return base


class TestAnalyzeDay(unittest.TestCase):
    def test_mild_day_has_no_risks(self):
        self.assertEqual(analyze_day(day()), [])

    def test_frost_below_zero(self):
        self.assertIn("frost", analyze_day(day(temperature_min=-2)))

    def test_dry_cold_day_is_not_black_ice(self):
        self.assertNotIn("black_ice", analyze_day(day(temperature_min=-2)))

    def test_black_ice_near_zero_with_precipitation(self):
        risks = analyze_day(day(temperature_min=0.5, precipitation_probability=70))
        self.assertIn("black_ice", risks)
        self.assertNotIn("frost", risks)

    def test_heavy_precipitation(self):
        self.assertIn("heavy_precipitation", analyze_day(day(precipitation_mm=25)))

    def test_strong_wind(self):
        self.assertIn("strong_wind", analyze_day(day(wind_max_kmh=60)))

    def test_missing_values_do_not_crash(self):
        self.assertEqual(
            analyze_day({"temperature_min": None, "precipitation_probability": None}),
            [],
        )


if __name__ == "__main__":
    unittest.main()
