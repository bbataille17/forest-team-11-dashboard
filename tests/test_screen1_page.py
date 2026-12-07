"""Screen 1, "Where we fall short": headline tiles and the gap line (Q1).

These tests open the app and read what is on the page. Two names the app must
use so the tests (and the season filter in #28) can drive it:

  st.session_state["screen"]   which screen is showing, by its title
  st.session_state["seasons"]  (first, last) season, written "2008/2009"
"""

import base64
import json
import re
from pathlib import Path

import numpy as np
import pytest
from sqlalchemy import text
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parent.parent / "streamlit_app.py")
SCREEN = "Where we fall short"
LIVERPOOL = 8650
SEASONS = [f"{year}/{year + 1}" for year in range(2008, 2016)]
MEASURES = {"points": "point", "scored": "scored", "conceded": "conceded"}

# An independent road to the league table: one pass over matches joined to
# each of the two teams, where the app's query stacks home and away sides.
TABLE_SQL = """
    SELECT t.team_api_id,
           SUM(CASE WHEN m.home_team_goal = m.away_team_goal THEN 1
                    WHEN (m.home_team_goal > m.away_team_goal)
                         = (m.home_team_api_id = t.team_api_id) THEN 3
                    ELSE 0 END) AS points,
           SUM(CASE WHEN m.home_team_api_id = t.team_api_id
                    THEN m.home_team_goal ELSE m.away_team_goal END) AS scored,
           SUM(CASE WHEN m.home_team_api_id = t.team_api_id
                    THEN m.away_team_goal ELSE m.home_team_goal END) AS conceded
    FROM team t
    JOIN match m ON t.team_api_id IN (m.home_team_api_id, m.away_team_api_id)
    WHERE m.league_id = 1729 AND m.season = :season
    GROUP BY t.team_api_id
"""


def independent(engine, season: str) -> dict:
    """Liverpool's position, values, the top-four average and the gaps."""
    with engine.connect() as conn:
        rows = [dict(r) for r in conn.execute(text(TABLE_SQL), {"season": season}).mappings()]
    rows.sort(key=lambda r: (r["points"], r["scored"] - r["conceded"], r["scored"]), reverse=True)
    position = next(i for i, r in enumerate(rows, 1) if r["team_api_id"] == LIVERPOOL)
    liverpool = rows[position - 1]
    result = {"position": position}
    for measure in MEASURES:
        average = sum(float(r[measure]) for r in rows[:4]) / 4
        result[measure] = {
            "liverpool": int(liverpool[measure]),
            "average": average,
            "gap": float(liverpool[measure]) - average,
        }
    return result


def open_screen1(seasons: tuple[str, str] | None = None) -> AppTest:
    app = AppTest.from_file(APP, default_timeout=60)
    app.session_state["screen"] = SCREEN
    if seasons:
        app.session_state["seasons"] = seasons
    app.run()
    assert not app.exception, [e.value for e in app.exception]
    return app


def tile(app: AppTest, measure: str) -> str:
    """Everything written on the headline tile for one measure."""
    word = MEASURES[measure]
    for metric in app.metric:
        if word in metric.label.lower() and "gap" in metric.label.lower():
            return f"{metric.label} {metric.value} {metric.delta}"
    pytest.fail(f"Screen 1 has no '{word} gap' headline tile")


def page_text(app: AppTest) -> str:
    parts = []
    for elements in (app.title, app.header, app.subheader, app.markdown, app.caption):
        parts += [e.value for e in elements]
    parts += [f"{m.label} {m.value} {m.delta}" for m in app.metric]
    parts += [d.value.to_string(index=False) for d in app.dataframe]
    return "\n".join(parts)


def shows(page: str, number: int) -> bool:
    """The whole number is written, as 60 or 60.00, not as part of another."""
    return re.search(rf"(?<![\d.+-]){number}(?:\.00)?(?!\d|\.\d)", page) is not None


def values(data) -> list:
    """A chart series as a list; Plotly may pack numbers as base64."""
    if isinstance(data, dict) and "bdata" in data:
        array = np.frombuffer(base64.b64decode(data["bdata"]), dtype=data["dtype"])
        if "shape" in data:
            array = array.reshape([int(n) for n in str(data["shape"]).split(",")])
        return array.tolist()
    return list(data) if data is not None else []


def gap_line(app: AppTest) -> dict:
    """The line chart on screen 1."""
    for element in app.get("plotly_chart"):
        for trace in json.loads(element.proto.spec)["data"]:
            if trace.get("type", "scatter") == "scatter" and "lines" in trace.get("mode", ""):
                return trace
    pytest.fail("Screen 1 has no line chart")


def liverpool_points_series(app: AppTest, trace: dict) -> list[list]:
    """Every per-season series the viewer can read Liverpool's points from:
    the line's hover values, or a column of a table on the page."""
    series = [values(trace.get("text"))]
    custom = values(trace.get("customdata"))
    if custom and isinstance(custom[0], list):
        series += [list(column) for column in zip(*custom)]
    else:
        series.append(custom)
    for frame in app.dataframe:
        series += [frame.value[column].tolist() for column in frame.value.columns]
    return series


def assert_tiles_match(app: AppTest, expected: dict) -> None:
    page = page_text(app)
    for measure in MEASURES:
        figures = expected[measure]
        assert f"{figures['gap']:+.2f}" in tile(app, measure)
        assert f"{figures['average']:.2f}" in page
        assert shows(page, figures["liverpool"])
    assert re.search(rf"\b{expected['position']}(st|nd|rd|th)\b", page)


def test_ac1_screen1_tiles_2015_16(engine):
    app = open_screen1()
    assert "-12.00" in tile(app, "points")
    assert "-5.25" in tile(app, "scored")
    conceded = tile(app, "conceded")
    assert "+13.00" in conceded and "worse" in conceded.lower()
    page = page_text(app)
    assert re.search(r"\b8th\b", page)
    for number in (60, 63, 50):
        assert shows(page, number), f"Liverpool's {number} is not on screen"
    for average in ("72.00", "68.25", "37.00"):
        assert average in page


def test_ac1_screen1_tiles_reconcile_to_matches(engine):
    assert_tiles_match(open_screen1(), independent(engine, "2015/2016"))


def test_ac2_screen1_2013_14(engine):
    app = open_screen1(seasons=("2008/2009", "2013/2014"))
    points = tile(app, "points")
    assert "+1.25" in points and "ahead" in points.lower()
    page = page_text(app)
    assert re.search(r"\b2nd\b", page)
    for number in (84, 101, 50):
        assert shows(page, number), f"Liverpool's {number} is not on screen"
    for average in ("82.75", "85.50", "38.75"):
        assert average in page


def test_ac2_screen1_2013_14_reconciles_to_matches(engine):
    app = open_screen1(seasons=("2008/2009", "2013/2014"))
    assert_tiles_match(app, independent(engine, "2013/2014"))


def test_ac3_screen1_trend_rows(engine):
    app = open_screen1()
    trace = gap_line(app)
    assert len(values(trace["x"])) == 8
    expected = [86, 63, 58, 52, 61, 84, 62, 60]
    assert expected in liverpool_points_series(app, trace)


def test_ac3_screen1_trend_reconciles_to_matches(engine):
    app = open_screen1()
    trace = gap_line(app)
    by_season = [independent(engine, season) for season in SEASONS]
    on_screen = [float(v) for v in values(trace["y"])]
    assert on_screen == pytest.approx([s["points"]["gap"] for s in by_season])
    points = [s["points"]["liverpool"] for s in by_season]
    assert points in liverpool_points_series(app, trace)


# Added from the review of pull request #51.


def test_ac1_screen1_each_tile_carries_its_own_figures(engine):
    app = open_screen1()
    expected = independent(engine, "2015/2016")
    for measure in MEASURES:
        written = tile(app, measure)
        assert f"{expected[measure]['average']:.2f}" in written
        assert shows(written, expected[measure]["liverpool"])


def test_ac2_screen1_one_goal_shortfall_is_not_called_the_bigger(engine):
    # In 2013/14 Liverpool outscored the top four; only goals conceded fell short.
    app = open_screen1(seasons=("2008/2009", "2013/2014"))
    takeaway = app.header[0].value
    assert "only goal shortfall was in goals conceded" in takeaway
    assert "bigger" not in takeaway


@pytest.mark.parametrize("measure", ["scored", "conceded"])
def test_ac3_screen1_goal_lines_reconcile_to_matches(engine, measure):
    app = AppTest.from_file(APP, default_timeout=60)
    app.session_state["screen"] = SCREEN
    app.session_state["gap_measure"] = measure
    app.run()
    assert not app.exception
    on_screen = [float(v) for v in values(gap_line(app)["y"])]
    expected = [independent(engine, season)[measure]["gap"] for season in SEASONS]
    assert on_screen == pytest.approx(expected)
