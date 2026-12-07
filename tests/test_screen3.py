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
    assert headline == "Top-four forwards finish better: +6.89"
    assert display.iloc[0].to_dict()["gap"] == 6.89
