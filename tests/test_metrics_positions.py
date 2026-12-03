"""M7, M8, M9: player rating on the day, position group, group rating."""

import pytest

from dashboard import metrics
from tests.conftest import scalar

LIVERPOOL = 8650
SEASON = "2015/2016"


@pytest.fixture(scope="module")
def groups(engine):
    return metrics.position_group_rating(engine)


def _rating(groups, group, team=LIVERPOOL, season=SEASON):
    rows = groups[
        (groups.team_api_id == team)
        & (groups.season == season)
        & (groups.position_group == group)
    ]
    assert len(rows) == 1
    return rows.iloc[0].rating


def test_ac6_liverpool_group_ratings_reconcile(groups):
    assert _rating(groups, "forward") == pytest.approx(80.24, abs=0.05)
    assert _rating(groups, "midfielder") == pytest.approx(77.14, abs=0.05)
    assert _rating(groups, "defender") == pytest.approx(77.44, abs=0.05)


def test_group_rating_reconciles_with_independent_sql(engine, groups):
    """Liverpool 2015/16 forwards, rebuilt a different way: match rows turned into
    JSON and read slot by slot, rather than the metric's own column list."""
    expected = scalar(
        engine,
        """
        WITH sides AS (
            SELECT m.id AS mid, m.date, s.side,
                   to_jsonb(m) AS j
            FROM match m CROSS JOIN (VALUES ('home'), ('away')) s(side)
            WHERE m.season = :season AND m.league_id = 1729
              AND :t IN (m.home_team_api_id, m.away_team_api_id)
              AND (CASE WHEN s.side = 'home' THEN m.home_team_api_id ELSE m.away_team_api_id END) = :t
        ),
        slots AS (
            SELECT sd.mid, sd.side, k,
                   (sd.j ->> (sd.side || '_player_' || k))::bigint AS pid,
                   (sd.j ->> (sd.side || '_player_y' || k))::int AS y,
                   sd.date
            FROM sides sd CROSS JOIN generate_series(1, 11) k
        ),
        rated AS (
            SELECT sl.mid, sl.side, sl.y,
                   (SELECT pa.overall_rating FROM player_attributes pa
                    WHERE pa.player_api_id = sl.pid AND pa.date <= sl.date
                    ORDER BY pa.date DESC LIMIT 1) AS r
            FROM slots sl
        ),
        valid AS (
            SELECT mid, side FROM rated
            WHERE y IS NOT NULL AND r IS NOT NULL
            GROUP BY mid, side HAVING COUNT(*) = 11
        ),
        per_match AS (
            SELECT rt.mid, AVG(rt.r) AS avg_r
            FROM rated rt JOIN valid v ON v.mid = rt.mid AND v.side = rt.side
            WHERE rt.y BETWEEN 9 AND 11
            GROUP BY rt.mid, rt.side
        )
        SELECT AVG(avg_r) FROM per_match
        """,
        {"season": SEASON, "t": LIVERPOOL},
    )
    assert _rating(groups, "forward") == pytest.approx(float(expected))


def test_every_big_five_team_season_has_group_ratings(groups):
    """AC-11 relies on all 784 big-five team-seasons being covered."""
    defenders = groups[groups.position_group == "defender"]
    assert len(defenders[["league_id", "season", "team_api_id"]].drop_duplicates()) == 784
