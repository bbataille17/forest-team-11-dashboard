"""M4 (style rating) and M5 (style gap): acceptance and reconciliation tests."""

import pytest

from dashboard import metrics
from tests.conftest import scalar

LIVERPOOL = 8650
SEASON = "2015/2016"


@pytest.fixture(scope="module")
def ratings(engine):
    return metrics.style_rating(engine)


@pytest.fixture(scope="module")
def pl_gap(engine):
    return metrics.style_gap_liverpool(engine)


@pytest.fixture(scope="module")
def league_gap(engine):
    return metrics.style_gap_league(engine)


def _pl(pl_gap, season, rating):
    rows = pl_gap[(pl_gap.season == season) & (pl_gap.rating == rating)]
    assert len(rows) == 1
    return rows.iloc[0]


def test_m4_liverpool_rating_reconciles(engine, ratings):
    """M4 equals an independent SQL answer: Liverpool's build-up speed for 2015/16,
    read from the latest record on or before the season's first match."""
    expected = scalar(
        engine,
        """
        SELECT buildupplayspeed FROM team_attributes
        WHERE team_api_id = :t
          AND date <= (SELECT MIN(date) FROM match WHERE season = :s AND league_id = 1729)
        ORDER BY date DESC LIMIT 1
        """,
        {"t": LIVERPOOL, "s": SEASON},
    )
    rows = ratings[
        (ratings.team_api_id == LIVERPOOL)
        & (ratings.season == SEASON)
        & (ratings.rating == "buildupplayspeed")
    ]
    assert len(rows) == 1
    assert rows.iloc[0].value == expected


def test_ac4_style_gap_liverpool_2015_16(pl_gap):
    speed = _pl(pl_gap, SEASON, "buildupplayspeed")
    assert (speed.liverpool, speed.top_four_avg) == (71, pytest.approx(55.50))
    assert speed.gap > 0  # above the top four: a strength to keep
    crossing = _pl(pl_gap, SEASON, "chancecreationcrossing")
    assert (crossing.liverpool, crossing.top_four_avg) == (41, pytest.approx(56.25))
    assert crossing.gap < 0  # below the top four: a shortfall to fix


def test_ac5_style_starts_2010_11(engine, ratings, pl_gap):
    assert ratings.season.min() == "2010/2011"
    assert pl_gap.season.min() == "2010/2011"
    # Asking for a range that starts in 2008/09 gives the same answer as 2010/11 onward.
    early = metrics.style_gap_league(engine, season_from="2008/2009")
    default = metrics.style_gap_league(engine)
    assert early.equals(default)


def test_ac7_top_four_vs_rest_style(league_gap):
    got = league_gap.set_index("rating")
    assert got.loc["defencepressure", "gap"] == pytest.approx(3.80, abs=0.005)
    assert got.loc["chancecreationshooting", "gap"] == pytest.approx(2.58, abs=0.005)
    assert got.loc["buildupplaypassing", "gap"] == pytest.approx(-4.47, abs=0.005)
    assert (got.team_seasons == 586).all()


# ---- M6: style class results (issue #10) ----

@pytest.fixture(scope="module")
def classes(engine):
    return metrics.style_class_results(engine)


def _class(classes, style, name):
    rows = classes[(classes["style"] == style) & (classes["class"] == name)]
    assert len(rows) == 1
    return rows.iloc[0]


def test_m6_class_points_reconcile(engine, classes):
    """M6 equals an independent SQL answer: Short build-up passing, points per match."""
    expected = scalar(
        engine,
        """
        WITH s AS (
            SELECT league_id, season, team_api_id, SUM(pts)::float / COUNT(*) AS ppm
            FROM (
                SELECT league_id, season, home_team_api_id AS team_api_id,
                       CASE WHEN home_team_goal > away_team_goal THEN 3
                            WHEN home_team_goal = away_team_goal THEN 1 ELSE 0 END AS pts FROM match
                UNION ALL
                SELECT league_id, season, away_team_api_id,
                       CASE WHEN away_team_goal > home_team_goal THEN 3
                            WHEN home_team_goal = away_team_goal THEN 1 ELSE 0 END FROM match
            ) x
            WHERE league_id IN (1729, 4769, 7809, 10257, 21518) AND season >= '2010/2011'
            GROUP BY league_id, season, team_api_id
        )
        SELECT AVG(s.ppm) FROM s
        JOIN LATERAL (
            SELECT buildupplaypassingclass AS c FROM team_attributes ta
            WHERE ta.team_api_id = s.team_api_id
              AND ta.date <= (SELECT MIN(date) FROM match m
                              WHERE m.league_id = s.league_id AND m.season = s.season)
            ORDER BY ta.date DESC LIMIT 1
        ) a ON TRUE
        WHERE a.c = 'Short'
        """,
    )
    got = _class(classes, "buildupplaypassingclass", "Short").points_per_match
    assert got == pytest.approx(expected)


def test_ac8_buildup_passing_classes(classes):
    got = {
        c: _class(classes, "buildupplaypassingclass", c)
        for c in ("Short", "Mixed", "Long")
    }
    assert [got[c].points_per_match for c in got] == pytest.approx(
        [1.542, 1.365, 1.208], abs=0.0005
    )
    assert [got[c].team_seasons for c in got] == [60, 489, 37]


def test_ac9_shooting_classes_too_few(classes):
    lots = _class(classes, "chancecreationshootingclass", "Lots")
    normal = _class(classes, "chancecreationshootingclass", "Normal")
    little = _class(classes, "chancecreationshootingclass", "Little")
    assert (lots.points_per_match, lots.team_seasons) == (pytest.approx(1.578, abs=0.0005), 95)
    assert (normal.points_per_match, normal.team_seasons) == (pytest.approx(1.331, abs=0.0005), 482)
    assert little.team_seasons == 9
    assert little.too_few and not lots.too_few and not normal.too_few


def test_ac10_liverpool_class_gap(engine):
    lfc = metrics.style_class_liverpool(engine, season=SEASON).set_index("style")
    passing = lfc.loc["buildupplaypassingclass"]
    assert (passing["class"], passing.best_class) == ("Short", "Short")
    assert passing.gap == pytest.approx(0.0, abs=0.0005)
    shooting = lfc.loc["chancecreationshootingclass"]
    assert (shooting["class"], shooting.best_class) == ("Normal", "Lots")
    # Spec says 0.247 (subtracted from rounded class averages); exact is 0.2478.
    assert shooting.gap == pytest.approx(0.247, abs=0.001)
