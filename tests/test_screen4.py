"""Acceptance tests for Screen 4: package comparison (Issue #25)."""

import pandas as pd

from dashboard import charts


def test_ac15_screen4_packages():
    packages = pd.DataFrame([
        {"package": "Two midfielders", "position_group": "midfielder", "extra_points": 3.28, "largest": True},
        {"package": "A new back line", "position_group": "defender", "extra_points": 1.69, "largest": False},
        {"package": "One forward", "position_group": "forward", "extra_points": 1.06, "largest": False},
    ])

    display, headline = charts.prepare_screen4_packages(packages)
    assert headline == "Two midfielders add the most: +3.28 points a season"
    assert display.iloc[0].package == "Two midfielders"
    assert display.extra_points.tolist() == [3.28, 1.69, 1.06]


def test_ac16_screen4_assumptions_shown():
    assumptions = charts.package_assumptions()
    assert "benchmark" in assumptions[0].lower()
    assert "average starter" in assumptions[1].lower()
    assert "straight-line" in assumptions[2].lower()
