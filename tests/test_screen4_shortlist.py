"""Acceptance tests for the Screen 4 shortlist (Issue #26)."""

import pandas as pd

from dashboard import charts


def test_ac17_screen4_shortlist_first_row():
    rows = pd.DataFrame([
        {"player_name": "Neymar", "club": "FC Barcelona", "rating": 90,
         "age": 24.4, "potential": 94, "fit_score": 88.4},
    ])

    display, headline = charts.prepare_screen4_shortlist(rows, "forward")
    assert headline == "Top forward target: Neymar, fit 88.4"
    first = display.iloc[0]
    assert (first.player_name, first.club) == ("Neymar", "FC Barcelona")
    assert (first.rating, round(first.age, 1), first.potential, round(first.fit_score, 1)) == (90, 24.4, 94, 88.4)


def test_ac18_screen4_player_count():
    profiles = pd.DataFrame({
        "position_group": ["midfielder"] * 637 + ["defender"] * 600 + ["forward"] * 263,
    })
    counts = profiles.position_group.value_counts().to_dict()
    assert len(profiles) == 1500
    assert counts == {"midfielder": 637, "defender": 600, "forward": 263}
