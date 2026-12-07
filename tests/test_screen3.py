"""Acceptance tests for Screen 3: slopes and skill gaps (Issue #23)."""

import pandas as pd

from dashboard import charts


def test_ac11_screen3_slopes():
    slopes = pd.DataFrame([
        {"position_group": "forward", "slope": 0.0671, "correlation": 0.706, "team_seasons": 784},
        {"position_group": "midfielder", "slope": 0.0799, "correlation": 0.754, "team_seasons": 784},
        {"position_group": "defender", "slope": 0.0831, "correlation": 0.741, "team_seasons": 784},
    ])

    display, headline = charts.prepare_screen3_slopes(slopes)
    assert headline == "Defenders turn rating into points fastest: 0.083 points per match"
    assert display.set_index("position_group").loc["forward", "slope"] == 0.0671
    assert display.set_index("position_group").loc["midfielder", "slope"] == 0.0799
    assert display.set_index("position_group").loc["defender", "slope"] == 0.0831


def test_ac13_screen3_benchmarks():
    import pandas as pd

    benchmarks = pd.DataFrame([
        {"position_group": "forward", "benchmark": 81.07, "liverpool": 80.24, "team_seasons": 160},
        {"position_group": "midfielder", "benchmark": 79.30, "liverpool": 77.14, "team_seasons": 160},
        {"position_group": "defender", "benchmark": 77.97, "liverpool": 77.44, "team_seasons": 160},
    ])
    display, headline = charts.prepare_screen3_benchmarks(benchmarks)
    assert display.set_index("position_group").benchmark.to_dict() == {
        "forward": 81.07,
        "midfielder": 79.30,
        "defender": 77.97,
    }
    assert headline == "Top-four teams field 81.07 up front; Liverpool 80.24"


def test_ac14_screen3_age_potential():
    top_four = {"age": 27.0, "potential": 83.0}
    rest = {"age": 27.1, "potential": 77.5}
    display, headline = charts.prepare_screen3_age_potential(top_four, rest)
    assert display.loc["Top four", "Age"] == 27.0
    assert display.loc["The rest", "Age"] == 27.1
    assert display.loc["Top four", "Potential"] == 83.0
    assert display.loc["The rest", "Potential"] == 77.5
    assert "higher potential" in headline


def test_ac12_screen3_skill_gaps():
    skill_gaps = pd.DataFrame([
        {"position_group": "forward", "skill": "finishing", "gap": 6.89},
        {"position_group": "forward", "skill": "shot_power", "gap": 5.03},
        {"position_group": "midfielder", "skill": "vision", "gap": 7.15},
        {"position_group": "midfielder", "skill": "stamina", "gap": 3.63},
        {"position_group": "defender", "skill": "interceptions", "gap": 6.40},
        {"position_group": "defender", "skill": "strength", "gap": 2.34},
    ])

    display, headline = charts.prepare_screen3_skill_gaps(skill_gaps, "forward")
    assert headline == "Top-four forwards finish better: Finishing +6.89"
    assert display.iloc[0].to_dict()["gap"] == 6.89
