"""Screen 1, "Where we fall short": the app shell, the three headline tiles and Q1.

These run the real app (streamlit_app.py) against the database and read what
is on screen: the takeaway, the tiles, and the figure handed to the chart.
They skip until .streamlit/secrets.toml exists.
"""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from dashboard import charts

APP = str(Path(__file__).resolve().parent.parent / "streamlit_app.py")
SCREENS = [
    "1 · Where we fall short",
    "2 · Styles of play",
    "3 · Players that win",
    "4 · Who to sign",
]
SEASONS = ["2008/09", "2009/10", "2010/11", "2011/12", "2012/13", "2013/14", "2014/15", "2015/16"]


@pytest.fixture
def screen(engine, monkeypatch):
    """Runs the app and hands back (app, charts drawn). Options narrow the view.

    The charts are caught on their way to the page, so a test can read the
    exact figures a chart was given.
    """
    drawn = []
    monkeypatch.setattr(charts, "show", drawn.append)

    def run(last=None, first=None, measure=None):
        drawn.clear()
        app = AppTest.from_file(APP, default_timeout=120).run()
        if first or last:
            drawn.clear()   # keep only the chart from the rerun, not the first load
            app.sidebar.select_slider[0].set_range(first or SEASONS[0], last or SEASONS[-1]).run()
        if measure:
            drawn.clear()
            app.main.radio[0].set_value(measure).run()
        assert not app.exception, [e.value for e in app.exception]
        return app, list(drawn)

    return run


def _tiles(app):
    return [(m.label, m.value, m.delta) for m in app.metric]


def test_shell_has_four_screens_in_the_stakeholders_order(screen):
    app, _ = screen()
    assert app.sidebar.radio[0].options == SCREENS
    assert app.sidebar.radio[0].value == SCREENS[0]   # opens on Screen 1
    assert app.sidebar.select_slider[0].label == "Season range"
    assert app.sidebar.select_slider[0].options == SEASONS
    assert app.sidebar.select_slider[0].value == (SEASONS[0], SEASONS[-1])


@pytest.mark.parametrize("name", SCREENS[1:])
def test_the_other_screens_open_without_error(screen, name):
    app, _ = screen()
    app.sidebar.radio[0].set_value(name).run()
    assert not app.exception
    assert not app.metric   # Screen 1's tiles belong to Screen 1 alone


def test_ac1_screen1_tiles_2015_16(screen):
    app, _ = screen()   # the default range ends at the latest season
    assert "2015/16" in app.title[0].value
    assert "8th" in app.title[0].value
    assert "12.00 points behind" in app.title[0].value
    assert _tiles(app) == [
        ("Points, 2015/16", "60.00", "-12.00 vs top-four average 72.00"),
        ("Goals scored, 2015/16", "63.00", "-5.25 vs top-four average 68.25"),
        ("Goals conceded, 2015/16", "50.00", "+13.00 vs top-four average 37.00"),
    ]
    assert app.metric[2].color == 0   # RED: conceded is "inverse", so a rise (+13.00) is bad


def test_ac2_screen1_2013_14(screen):
    app, _ = screen(last="2013/14")
    assert "2013/14" in app.title[0].value
    assert "2nd" in app.title[0].value
    assert "1.25 points ahead" in app.title[0].value
    assert _tiles(app) == [
        ("Points, 2013/14", "84.00", "+1.25 vs top-four average 82.75"),
        ("Goals scored, 2013/14", "101.00", "+15.50 vs top-four average 85.50"),
        ("Goals conceded, 2013/14", "50.00", "+11.25 vs top-four average 38.75"),
    ]


def test_ac3_screen1_trend_rows(screen):
    """Points trend, 2008/09 to 2015/16: 8 rows, Liverpool's points in season order."""
    _, figures = screen()
    line = figures[0].data[0]
    assert list(line.x) == SEASONS
    assert [row[0] for row in line.customdata] == [86, 63, 58, 52, 61, 84, 62, 60]
    assert line.y[-1] == pytest.approx(-12.00)   # the line itself is the gap


def test_the_trend_follows_the_season_range(screen):
    _, figures = screen(first="2011/12", last="2013/14")
    assert list(figures[0].data[0].x) == ["2011/12", "2012/13", "2013/14"]


def test_q1_headline_and_goals_conceded_switch(screen):
    app, figures = screen(measure="Goals conceded")
    headline = app.subheader[0].value
    assert "goals conceded gap" in headline.lower()
    assert "+13.00" in headline and "2015/16" in headline
    assert figures[0].data[0].y[-1] == pytest.approx(13.00)
    caption = " ".join(c.value for c in app.caption)
    assert "Premier League" in caption
    assert "positive gap is worse" in caption   # a sign never carries the meaning alone
