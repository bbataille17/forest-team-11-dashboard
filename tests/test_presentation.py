"""Presentation view and the Players-that-win tile: every number on screen ties to the database.

Each figure is compared with an independent SQL answer, not with the code
that draws it.
"""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from dashboard import metrics, presentation
from tests.conftest import scalar
from tests.test_metrics_positions import INDEPENDENT_M11

PL = 1729
APP = str(Path(__file__).resolve().parent.parent / "streamlit_app.py")
SEASON_POINTS = """
WITH games AS (
  SELECT home_team_api_id AS team,
         CASE WHEN home_team_goal > away_team_goal THEN 3
              WHEN home_team_goal = away_team_goal THEN 1 ELSE 0 END AS pts
  FROM match WHERE season = '2015/2016' AND league_id = :l
  UNION ALL
  SELECT away_team_api_id,
         CASE WHEN away_team_goal > home_team_goal THEN 3
              WHEN home_team_goal = away_team_goal THEN 1 ELSE 0 END
  FROM match WHERE season = '2015/2016' AND league_id = :l
), season AS (SELECT team, SUM(pts) AS p FROM games GROUP BY team)
"""


@pytest.fixture(scope="module")
def loaders(engine):
    return {
        "table": lambda: metrics.final_table(engine),
        "gaps": lambda: metrics.top_four_gap(engine),
        "benchmark": lambda: metrics.top_four_benchmark(engine),
        "packages": lambda: metrics.package_value(engine),
        "shortlist": lambda g, a, p: metrics.shortlist(engine, g, max_age=a, min_potential=p),
    }


@pytest.fixture(scope="module")
def facts(loaders):
    return presentation._facts(loaders)


@pytest.fixture(scope="module")
def independent_gaps(engine):
    ind = metrics.read_sql(engine, INDEPENDENT_M11).set_index("position_group")
    return ind["liverpool"] - ind["benchmark"]


@pytest.fixture(scope="module")
def independent_season(engine):
    liverpool = scalar(engine, SEASON_POINTS + "SELECT p FROM season WHERE team = :t",
                       {"l": PL, "t": metrics.LIVERPOOL})
    fourth = scalar(engine, SEASON_POINTS + "SELECT p FROM season ORDER BY p DESC OFFSET 3 LIMIT 1",
                    {"l": PL})
    return int(liverpool), int(fourth)


def test_season_facts_reconcile_with_independent_sql(facts, independent_season):
    liverpool, fourth = independent_season
    assert facts["position"] == 8
    assert facts["points"] == liverpool
    assert facts["fourth"] == fourth
    assert facts["gap"] == fourth - liverpool == 6


def test_position_gaps_reconcile_with_independent_sql(facts, independent_gaps):
    for group in ("forward", "defender", "midfielder"):
        assert facts["bench"].loc[group, "gap"] == pytest.approx(independent_gaps[group])


def test_midfield_is_the_widest_gap(facts):
    """The script's claim: the midfield gap is the largest, and the other two are small."""
    gaps = facts["bench"]["gap"]
    assert gaps.idxmin() == "midfielder"
    assert gaps["midfielder"] == pytest.approx(-2.16, abs=0.005)
    assert gaps["forward"] == pytest.approx(-0.83, abs=0.005)
    assert gaps["defender"] == pytest.approx(-0.54, abs=0.005)


def test_projection_is_a_share_of_the_gap_not_the_whole_gap(facts):
    """The script says 'eighth to fourth'; the model closes only part of the gap."""
    mids = facts["packages"][facts["packages"]["package"] == "Two midfielders"].iloc[0]
    extra = float(mids["extra_points"])
    assert extra == pytest.approx(3.28, abs=0.05)
    assert 0 < extra / facts["gap"] < 1
    assert facts["packages"].iloc[0]["package"] == "Two midfielders"


def _headline(at):
    return at.subheader[0].value


def _next(at):
    return [b for b in at.button if b.label == "Next"][0].click().run()


def test_every_step_renders_with_its_numbers(engine, independent_season, independent_gaps):
    liverpool, fourth = independent_season
    at = AppTest.from_file(APP, default_timeout=180)
    at.session_state["screen"] = "Squad performance"
    at.run()

    expected = [
        f"finished 8th, {fourth - liverpool} points short of 4th",
        "Build-up speed is a strength",
        "Two midfielders add the most",
        "One rating for every player",
        f"{abs(independent_gaps['forward']):.2f} points below",
        f"{abs(independent_gaps['defender']):.2f} points below",
        f"{abs(independent_gaps['midfielder']):.2f} points below",
        "Top midfielder target",
        f"of the {fourth - liverpool}-point gap",
    ]
    for step, text in enumerate(expected):
        assert not at.exception, f"step {step + 1} raised {at.exception}"
        assert text in _headline(at), f"step {step + 1}: {_headline(at)!r} lacks {text!r}"
        if step < len(expected) - 1:
            at = _next(at)


def test_players_that_win_tile_reads_the_database(engine, independent_gaps):
    """The top-four rating tile used to be typed in; it now equals the benchmark SQL."""
    ind = metrics.read_sql(engine, INDEPENDENT_M11).set_index("position_group")
    at = AppTest.from_file(APP, default_timeout=180)
    at.session_state["screen"] = "Players that win"
    at.run()
    for group in ("forward", "midfielder", "defender"):
        [r for r in at.sidebar.radio if r.label == "Position group"][0].set_value(group).run()
        tile = [m for m in at.metric if m.label == "Top-four rating vs Liverpool"][0]
        assert tile.value == f"{ind.loc[group, 'benchmark']:,.2f}"
