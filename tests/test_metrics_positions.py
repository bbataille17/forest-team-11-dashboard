"""M7, M8, M9: player rating on the day, position group, group rating."""

import functools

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


# ---- M11: top-four benchmark ----------------------------------------------

BIG_FIVE = "1729, 4769, 7809, 10257, 21518"
GROUPS = ("forward", "midfielder", "defender")

# A second road to M11: a team is top four when fewer than four teams in its
# league-season finished strictly above it (no ranking function), and lineups
# are read slot by slot from each match row turned into JSON (not the metric's
# own column list).
INDEPENDENT_M11 = f"""
WITH results AS (
    SELECT m.league_id, m.season, s.team,
           SUM(CASE WHEN s.gf > s.ga THEN 3 WHEN s.gf = s.ga THEN 1 ELSE 0 END) AS pts,
           SUM(s.gf - s.ga) AS gd, SUM(s.gf) AS gf
    FROM match m CROSS JOIN LATERAL (VALUES
        (m.home_team_api_id, m.home_team_goal, m.away_team_goal),
        (m.away_team_api_id, m.away_team_goal, m.home_team_goal)) s(team, gf, ga)
    WHERE m.league_id IN ({BIG_FIVE})
    GROUP BY m.league_id, m.season, s.team
),
wanted AS (
    SELECT a.league_id, a.season, a.team, TRUE AS top_four
    FROM results a
    WHERE (SELECT COUNT(*) FROM results b
           WHERE b.league_id = a.league_id AND b.season = a.season
             AND (b.pts, b.gd, b.gf) > (a.pts, a.gd, a.gf)) < 4
    UNION ALL
    SELECT 1729, '2015/2016', 8650, FALSE
),
sides AS MATERIALIZED (
    SELECT w.top_four, w.season, w.team, m.id AS mid, m.date, s.side,
           to_jsonb(m) AS j
    FROM wanted w
    JOIN match m ON m.league_id = w.league_id AND m.season = w.season
    JOIN LATERAL (VALUES ('home', m.home_team_api_id),
                         ('away', m.away_team_api_id)) s(side, team)
      ON s.team = w.team
),
slots AS (
    SELECT sd.top_four, sd.season, sd.team, sd.mid, sd.date,
           (sd.j ->> (sd.side || '_player_' || k))::bigint AS pid,
           (sd.j ->> (sd.side || '_player_y' || k))::int AS y
    FROM sides sd CROSS JOIN generate_series(1, 11) k
),
rated AS (
    SELECT sl.top_four, sl.season, sl.team, sl.mid, sl.y,
           (SELECT pa.overall_rating FROM player_attributes pa
            WHERE pa.player_api_id = sl.pid AND pa.date <= sl.date
            ORDER BY pa.date DESC LIMIT 1) AS r
    FROM slots sl
),
full_sides AS (
    SELECT top_four, team, mid FROM rated
    WHERE y IS NOT NULL AND r IS NOT NULL
    GROUP BY top_four, team, mid HAVING COUNT(*) = 11
),
per_match AS (
    SELECT rt.top_four, rt.season, rt.team, rt.mid,
           CASE WHEN rt.y BETWEEN 2 AND 4 THEN 'defender'
                WHEN rt.y BETWEEN 5 AND 8 THEN 'midfielder'
                WHEN rt.y BETWEEN 9 AND 11 THEN 'forward' END AS grp,
           AVG(rt.r) AS side_rating
    FROM rated rt JOIN full_sides f USING (top_four, team, mid)
    GROUP BY 1, 2, 3, 4, 5
),
per_team_season AS (
    SELECT top_four, season, team, grp, AVG(side_rating) AS rating
    FROM per_match WHERE grp IS NOT NULL
    GROUP BY top_four, season, team, grp
)
SELECT grp AS position_group,
       (AVG(rating) FILTER (WHERE top_four))::float AS benchmark,
       COUNT(*) FILTER (WHERE top_four) AS team_seasons,
       (AVG(rating) FILTER (WHERE NOT top_four))::float AS liverpool
FROM per_team_season
GROUP BY grp
"""


@pytest.fixture(scope="module")
def benchmark(engine):
    """Hands back a loader, so a failing metric fails the test, not its setup.

    The figure is calculated on first use and shared by the tests in this file.
    """
    return functools.cache(lambda: metrics.top_four_benchmark(engine).set_index("position_group"))


@pytest.fixture(scope="module")
def independent_benchmark(engine):
    return metrics.read_sql(engine, INDEPENDENT_M11).set_index("position_group")


def test_ac6_top_four_benchmarks(benchmark):
    """Liverpool 2015/16 beside the top-four benchmark, group by group."""
    on_screen = benchmark()
    expected = {
        "forward": (80.24, 81.07),
        "midfielder": (77.14, 79.30),
        "defender": (77.44, 77.97),
    }
    assert sorted(on_screen.index) == sorted(GROUPS)
    for group, (liverpool, target) in expected.items():
        assert on_screen.loc[group, "liverpool"] == pytest.approx(liverpool, abs=0.005)
        assert on_screen.loc[group, "benchmark"] == pytest.approx(target, abs=0.005)


def test_ac13_benchmarks_160_team_seasons(benchmark):
    """Big five, all seasons: 5 leagues x 8 seasons x 4 teams."""
    on_screen = benchmark()
    expected = {"forward": 81.07, "midfielder": 79.30, "defender": 77.97}
    for group, target in expected.items():
        assert on_screen.loc[group, "team_seasons"] == 160
        assert on_screen.loc[group, "benchmark"] == pytest.approx(target, abs=0.005)


def test_ac13_benchmarks_reconcile_with_independent_sql(benchmark, independent_benchmark):
    on_screen = benchmark()
    for group in GROUPS:
        assert on_screen.loc[group, "team_seasons"] == independent_benchmark.loc[group, "team_seasons"]
        assert on_screen.loc[group, "benchmark"] == pytest.approx(
            independent_benchmark.loc[group, "benchmark"])


def test_ac6_liverpool_beside_benchmark_reconciles(benchmark, independent_benchmark):
    on_screen = benchmark()
    for group in GROUPS:
        assert on_screen.loc[group, "liverpool"] == pytest.approx(
            independent_benchmark.loc[group, "liverpool"])


# ---- M10: rating-to-points slope -------------------------------------------

# A second road to M10: points per match come from the raw match rows, lineups
# are read slot by slot from each match row turned into JSON, and the slope and
# correlation come from the database's own regression functions.
INDEPENDENT_M10 = f"""
WITH results AS (
    SELECT m.league_id, m.season, s.team,
           SUM(CASE WHEN s.gf > s.ga THEN 3 WHEN s.gf = s.ga THEN 1 ELSE 0 END)::float
             / COUNT(*) AS ppm
    FROM match m CROSS JOIN LATERAL (VALUES
        (m.home_team_api_id, m.home_team_goal, m.away_team_goal),
        (m.away_team_api_id, m.away_team_goal, m.home_team_goal)) s(team, gf, ga)
    WHERE m.league_id IN ({BIG_FIVE})
    GROUP BY m.league_id, m.season, s.team
),
sides AS MATERIALIZED (
    SELECT m.league_id, m.season, s.team, m.id AS mid, m.date, s.side, to_jsonb(m) AS j
    FROM match m
    JOIN LATERAL (VALUES ('home', m.home_team_api_id),
                         ('away', m.away_team_api_id)) s(side, team) ON TRUE
    WHERE m.league_id IN ({BIG_FIVE})
),
slots AS (
    SELECT sd.league_id, sd.season, sd.team, sd.mid, sd.date,
           (sd.j ->> (sd.side || '_player_' || k))::bigint AS pid,
           (sd.j ->> (sd.side || '_player_y' || k))::int AS y
    FROM sides sd CROSS JOIN generate_series(1, 11) k
),
rated AS (
    SELECT sl.league_id, sl.season, sl.team, sl.mid, sl.y,
           (SELECT pa.overall_rating FROM player_attributes pa
            WHERE pa.player_api_id = sl.pid AND pa.date <= sl.date
            ORDER BY pa.date DESC LIMIT 1) AS r
    FROM slots sl
),
full_sides AS (
    SELECT league_id, season, team, mid FROM rated
    WHERE y IS NOT NULL AND r IS NOT NULL
    GROUP BY league_id, season, team, mid HAVING COUNT(*) = 11
),
per_match AS (
    SELECT rt.league_id, rt.season, rt.team, rt.mid,
           CASE WHEN rt.y BETWEEN 2 AND 4 THEN 'defender'
                WHEN rt.y BETWEEN 5 AND 8 THEN 'midfielder'
                WHEN rt.y BETWEEN 9 AND 11 THEN 'forward' END AS grp,
           AVG(rt.r) AS side_rating
    FROM rated rt JOIN full_sides f USING (league_id, season, team, mid)
    GROUP BY 1, 2, 3, 4, 5
),
per_team_season AS (
    SELECT league_id, season, team, grp, AVG(side_rating) AS rating
    FROM per_match WHERE grp IS NOT NULL
    GROUP BY league_id, season, team, grp
)
SELECT p.grp AS position_group,
       regr_slope(r.ppm, p.rating) AS slope,
       corr(r.ppm, p.rating) AS correlation,
       COUNT(*) AS team_seasons
FROM per_team_season p
JOIN results r USING (league_id, season, team)
GROUP BY p.grp
"""


@pytest.fixture(scope="module")
def slopes(engine):
    return metrics.rating_points_slope(engine).set_index("position_group")


@pytest.fixture(scope="module")
def independent_slopes(engine):
    return metrics.read_sql(engine, INDEPENDENT_M10).set_index("position_group")


def test_ac11_slopes_and_correlations(slopes):
    expected = {  # group: (slope, correlation)
        "forward": (0.0671, 0.706),
        "midfielder": (0.0799, 0.754),
        "defender": (0.0831, 0.741),
    }
    assert sorted(slopes.index) == sorted(GROUPS)
    for group, (slope, corr) in expected.items():
        assert slopes.loc[group, "slope"] == pytest.approx(slope, abs=0.001)
        assert slopes.loc[group, "correlation"] == pytest.approx(corr, abs=0.01)


def test_ac11_uses_all_784_team_seasons(slopes):
    for group in GROUPS:
        assert slopes.loc[group, "team_seasons"] == 784


def test_ac11_slopes_reconcile_with_independent_sql(slopes, independent_slopes):
    for group in GROUPS:
        assert slopes.loc[group, "team_seasons"] == independent_slopes.loc[group, "team_seasons"]
        assert slopes.loc[group, "slope"] == pytest.approx(
            independent_slopes.loc[group, "slope"])
        assert slopes.loc[group, "correlation"] == pytest.approx(
            independent_slopes.loc[group, "correlation"])
