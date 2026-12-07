"""Query-level checks of Screen 1's figures (Issue #19); test_screen1.py reads the screen."""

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
