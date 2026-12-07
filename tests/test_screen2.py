"""Acceptance tests for Screen 2: style edge bars (Issue #21)."""

import pandas as pd

from dashboard import charts


def test_ac7_screen2_style_edge():
    league_gap = pd.DataFrame([
        {"rating": "defencepressure", "gap": 3.80, "team_seasons": 586},
        {"rating": "chancecreationshooting", "gap": 2.58, "team_seasons": 586},
        {"rating": "buildupplaypassing", "gap": -4.47, "team_seasons": 586},
    ])

    display, headline = charts.prepare_style_edges(league_gap)
    assert headline == "Top-four teams press harder: +3.80"
    assert display.loc["defencepressure", "gap"] == 3.80
    assert display.loc["chancecreationshooting", "gap"] == 2.58
    assert display.loc["buildupplaypassing", "gap"] == -4.47
    assert (display.team_seasons == 586).all()
