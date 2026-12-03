"""M1 (final table) and M2 (points per match): acceptance and reconciliation tests."""

import pytest

from dashboard import metrics
from tests.conftest import scalar

PL = 1729
LIVERPOOL = 8650


@pytest.fixture(scope="module")
def table(engine):
    return metrics.final_table(engine)


def _row(table, season, team=LIVERPOOL, league=PL):
    rows = table[
        (table.league_id == league) & (table.season == season) & (table.team_api_id == team)
    ]
    assert len(rows) == 1
    return rows.iloc[0]


def test_ac1_pl_2015_16_table_reconciles(table):
    r = _row(table, "2015/2016")
    assert (r.position, r.points, r.gf, r.ga) == (8, 60, 63, 50)


def test_ac2_pl_2013_14_table_reconciles(table):
    r = _row(table, "2013/2014")
    assert (r.position, r.points, r.gf, r.ga) == (2, 84, 101, 50)


def test_points_per_match_reconciles(engine, table):
    """M2 equals an independent SQL answer: points / matches for Liverpool 2015/16."""
    expected = scalar(
        engine,
        """
        SELECT SUM(CASE WHEN (home_team_api_id = :t AND home_team_goal > away_team_goal)
                          OR (away_team_api_id = :t AND away_team_goal > home_team_goal) THEN 3
                        WHEN home_team_goal = away_team_goal THEN 1 ELSE 0 END)::float
               / COUNT(*)
        FROM match
        WHERE season = '2015/2016' AND league_id = :l
          AND (home_team_api_id = :t OR away_team_api_id = :t)
        """,
        {"t": LIVERPOOL, "l": PL},
    )
    assert _row(table, "2015/2016").points_per_match == pytest.approx(expected)
