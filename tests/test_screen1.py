"""Acceptance tests for Screen 1: Where we fall short (Issue #19)."""

import pytest

from dashboard import metrics


@pytest.fixture(scope="module")
def table(engine):
    return metrics.final_table(engine)


@pytest.fixture(scope="module")
def gap(engine):
    return metrics.top_four_gap(engine)


def _gap(gap, season, measure):
    rows = gap[(gap.season == season) & (gap.measure == measure)]
    assert len(rows) == 1
    return rows.iloc[0]


def test_ac1_screen1_tiles_2015_16(table, gap):
    row = table[
        (table.league_id == 1729)
        & (table.season == "2015/2016")
        & (table.team_api_id == 8650)
    ].iloc[0]
    assert (row.position, row.points, row.gf, row.ga) == (8, 60, 63, 50)

    values = {measure: _gap(gap, "2015/2016", measure) for measure in (
        "points", "scored", "conceded"
    )}
    assert [values[m].top_four_avg for m in values] == pytest.approx(
        [72.00, 68.25, 37.00]
    )
    assert [values[m].gap for m in values] == pytest.approx(
        [-12.00, -5.25, 13.00]
    )


def test_ac2_screen1_2013_14(table, gap):
    row = table[
        (table.league_id == 1729)
        & (table.season == "2013/2014")
        & (table.team_api_id == 8650)
    ].iloc[0]
    assert (row.position, row.points, row.gf, row.ga) == (2, 84, 101, 50)

    values = {measure: _gap(gap, "2013/2014", measure) for measure in (
        "points", "scored", "conceded"
    )}
    assert [values[m].top_four_avg for m in values] == pytest.approx(
        [82.75, 85.50, 38.75]
    )
    assert values["points"].gap == pytest.approx(1.25)


def test_ac3_screen1_trend_rows(gap):
    trend = gap[gap.measure == "points"].sort_values("season")
    assert len(trend) == 8
    assert list(trend.liverpool) == [86, 63, 58, 52, 61, 84, 62, 60]


def test_ac4_screen1_style_bars():
    import pandas as pd
    from dashboard import charts

    style_gaps = pd.DataFrame([
        {"rating": "buildupplayspeed", "liverpool": 71, "top_four_avg": 55.50, "gap": 15.50},
        {"rating": "chancecreationcrossing", "liverpool": 41, "top_four_avg": 56.25, "gap": -15.25},
    ])

    display, headline = charts.prepare_screen1_style_bars(style_gaps)
    assert display.loc["buildupplayspeed", "liverpool"] == 71
    assert display.loc["buildupplayspeed", "top_four_avg"] == pytest.approx(55.50)
    assert display.loc["chancecreationcrossing", "liverpool"] == 41
    assert display.loc["chancecreationcrossing", "top_four_avg"] == pytest.approx(56.25)
    assert "strength to keep" in headline
    assert "shortfall to fix" in headline


def test_ac6_screen1_position_bars():
    import pandas as pd
    from dashboard import charts

    benchmark = pd.DataFrame([
        {"position_group": "forward", "liverpool": 80.24, "benchmark": 81.07, "gap": -0.83},
        {"position_group": "midfielder", "liverpool": 77.14, "benchmark": 79.30, "gap": -2.16},
        {"position_group": "defender", "liverpool": 77.44, "benchmark": 77.97, "gap": -0.53},
    ])

    display, headline = charts.prepare_screen1_position_bars(benchmark)
    assert display.set_index("position_group").loc["forward", "liverpool"] == pytest.approx(80.24)
    assert display.set_index("position_group").loc["forward", "benchmark"] == pytest.approx(81.07)
    assert display.set_index("position_group").loc["midfielder", "liverpool"] == pytest.approx(77.14)
    assert display.set_index("position_group").loc["defender", "liverpool"] == pytest.approx(77.44)
    assert "Midfielder" in headline
