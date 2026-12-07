"""Acceptance tests for the Screen 4 pass-on list (Issue #27)."""

import pandas as pd

from dashboard import charts


def test_ac19_screen4_pass_on_counts():
    rows = pd.DataFrame({
        "position_group": ["forward"] * 2 + ["midfielder"] * 21 + ["defender"] * 22,
        "player_name": ["Wayne Rooney"] + [""] * 44,
    })

    counts = rows.position_group.value_counts().to_dict()
    forwards = rows[rows.position_group == "forward"]
    display, headline = charts.prepare_screen4_pass_on(forwards)
    assert counts == {"defender": 22, "midfielder": 21, "forward": 2}
    assert "Wayne Rooney" in display.player_name.tolist()
    assert headline == "2 forwards to pass on, including Wayne Rooney"


def test_ac20_screen4_reasons():
    reasons = ["rating fell", "weak fit", "both"]
    rows = pd.DataFrame({"reason": reasons})

    display = charts.format_pass_on_reasons(rows)
    assert display.reason.tolist() == ["Rating fell", "Weak fit", "Both"]
