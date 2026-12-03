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
