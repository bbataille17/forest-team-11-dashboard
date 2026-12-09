"""Squad performance (the old Presentation, with "Where we fall short" folded in), the call page,
the letter, and the cleaned-up pages: every number ties to the database, and the blocks that were
asked to go are gone.

Names the app must use so these tests can drive it:
  st.session_state["screen"]    which page is showing, by its menu name
  st.session_state["pres_step"] which Squad performance step (0 = Season overview)
"""

import html
import re
from pathlib import Path

import pytest
from sqlalchemy import text
from streamlit.testing.v1 import AppTest

from dashboard import charts, letter, metrics, presentation, theme

APP = str(Path(__file__).resolve().parent.parent / "streamlit_app.py")
BRIEF = Path(__file__).resolve().parent.parent / "briefs" / "stakeholder-email.md"
LIVERPOOL = 8650

# An independent road to the league table, one pass over matches joined to each team.
TABLE_SQL = """
    SELECT t.team_api_id, t.team_long_name AS name,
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
    WHERE m.league_id = 1729 AND m.season = '2015/2016'
    GROUP BY t.team_api_id, t.team_long_name
"""


@pytest.fixture(scope="module")
def league(engine):
    with engine.connect() as conn:
        rows = [dict(r) for r in conn.execute(text(TABLE_SQL)).mappings()]
    rows.sort(key=lambda r: (r["points"], r["scored"] - r["conceded"], r["scored"]), reverse=True)
    return rows


def page_text(app: AppTest) -> str:
    parts = []
    for elements in (app.title, app.header, app.subheader, app.markdown, app.caption, app.text):
        parts += [e.value for e in elements]
    parts += [f"{m.label} {m.value} {m.delta}" for m in app.metric]
    return "\n".join(parts)


def open_page(screen: str, step: int | None = None) -> AppTest:
    app = AppTest.from_file(APP, default_timeout=180)
    app.session_state["screen"] = screen
    if step is not None:
        app.session_state["pres_step"] = step
    app.run()
    assert not app.exception, [e.value for e in app.exception]
    return app


# ---- Squad performance: the season overview -------------------------------------

def test_top_ten_table_matches_independent_sql(engine, league):
    app = open_page("Squad performance", 0)
    html_table = next(m.value for m in app.markdown if "<table" in m.value)
    names = re.findall(r'text-align:left;[^"]*">([^<]+)</td>', html_table)
    names = [n for n in names if n]  # team names and the flag column, in row order
    for rank, row in enumerate(league[:10]):
        assert html.escape(row["name"]) in html_table
        assert f">{int(row['points'])}</td>" in html_table
    order = [html_table.index(html.escape(r["name"])) for r in league[:10]]
    assert order == sorted(order), "teams must be listed in finishing order"


def test_liverpool_is_highlighted_and_flagged(league):
    fourth = int(league[3]["points"])
    mine = next(r for r in league if r["team_api_id"] == LIVERPOOL)
    short = fourth - int(mine["points"])
    app = open_page("Squad performance", 0)
    html_table = next(m.value for m in app.markdown if "<table" in m.value)
    liverpool_row = next(r for r in html_table.split("<tr") if ">Liverpool<" in r)
    assert "background:#FFC20E" in liverpool_row  # gold highlight
    assert f"{short} points short of the top four" in liverpool_row
    assert html_table.count("background:#FFC20E") == 1  # only Liverpool


def test_season_overview_drops_the_old_blocks():
    app = open_page("Squad performance", 0)
    page = page_text(app)
    assert "step 1 of" not in page
    assert not app.get("progress")  # the gold progress line is gone
    assert "Season overview" in [t.value for t in app.title]


def test_season_bars_gold_only_when_top_four(engine):
    gaps = metrics.top_four_gap(engine)
    pts = gaps[gaps["measure"] == "points"][["season", "liverpool", "top_four_avg"]]
    table = metrics.final_table(engine)
    mine = table[(table.league_id == 1729) & (table.team_api_id == LIVERPOOL)][["season", "position"]]
    data = pts.merge(mine, on="season").rename(columns={"liverpool": "points"})
    fig = charts.season_bars(data)
    colors = list(fig.data[0].marker.color)
    by_season = data.sort_values("season")
    assert colors == [charts.ACCENT if p <= 4 else charts.NEUTRAL for p in by_season["position"]]
    assert colors.count(charts.ACCENT) == 2  # 2008/09 and 2013/14, both 2nd


# ---- Squad performance: goals and style (from "Where we fall short") ------------

def test_goals_gaps_match_independent_sql(league):
    top4 = league[:4]
    mine = next(r for r in league if r["team_api_id"] == LIVERPOOL)
    scored_gap = float(mine["scored"]) - sum(float(r["scored"]) for r in top4) / 4
    conceded_gap = float(mine["conceded"]) - sum(float(r["conceded"]) for r in top4) / 4
    app = open_page("Squad performance", 1)
    tiles = {m.label: m.value for m in app.metric}
    assert tiles["Goals scored gap"] == f"{scored_gap:,.2f}"
    assert tiles["Goals conceded gap"] == f"+{conceded_gap:,.2f}"
    assert [t.value for t in app.title] == ["Goals and style"]


def test_where_we_fall_short_page_is_gone():
    app = open_page("The call")
    options = app.sidebar.radio[0].options
    assert "Where we fall short" not in options and "Presentation" not in options
    assert options == ["Cover page", "The call", "Squad performance", "Styles of play",
                       "Players that win", "Who to sign"]


# ---- The call page ---------------------------------------------------------------

def test_call_page_is_trimmed_and_reworded():
    app = open_page("The call")
    page = page_text(app)
    assert "Database:" not in page  # the top caption block is gone
    assert not app.get("divider")  # no divider, so no blank box under the button
    assert "Hello Analytics Team" not in page  # the brief lives on its own page now
    assert "Extra points a season, by option" in page  # the chart's concise header
    assert any("Two new midfielders add the most squad value." in m.value for m in app.markdown)


# ---- The brief as a letter --------------------------------------------------------

def test_letter_keeps_every_word_of_the_brief():
    source = BRIEF.read_text(encoding="utf-8")
    plain = html.unescape(re.sub(r"<[^>]+>", "", letter._paragraphs(source)))
    plain = re.sub(r"\s+", " ", plain)
    for raw in source.splitlines():
        line = raw.strip()
        if not line:
            continue
        line = re.sub(r"^\*\*.+?:\*\*\s*", "", line)  # header labels are restyled, their values are not
        line = line.removeprefix("- ")
        assert re.sub(r"\s+", " ", line) in plain, line


def test_letter_marks_the_four_questions_for_the_pencil():
    markup = letter._paragraphs(BRIEF.read_text(encoding="utf-8"))
    assert markup.count('class="mark"') >= 4 + len(letter.KEY_PHRASES)


def test_app_opens_on_the_cover_page():
    app = AppTest.from_file(APP, default_timeout=180)
    app.run()
    assert not app.exception
    assert app.sidebar.radio[0].value == "Cover page"


def test_cover_page_shows_the_call_title_database_and_letter():
    app = open_page("Cover page")
    page = page_text(app)
    assert any("Two new midfielders add the most squad value." in m.value for m in app.markdown)
    assert "Source database: pitchside" in page
    assert not app.dataframe and not app.title  # the call title, the letter and the database name only


def test_no_dead_season_filters():
    for screen in ("Styles of play", "Players that win", "Who to sign"):
        app = open_page(screen)
        assert not app.sidebar.selectbox, screen


# ---- Cleaned-up pages --------------------------------------------------------------

def test_styles_page_drops_the_noise_blocks():
    page = page_text(open_page("Styles of play"))
    for gone in ("Style figures use", "Big five", "Points per match", "Top four minus the rest", "Style classes"):
        assert gone not in page, gone
    assert "Top-four teams compared with the rest" in page
    assert "Best class on build-up passing; shooting trails the best by" in page
    assert "Liverpool's classes" in page
    assert "Style ratings cover 2010/11 onward" in page  # why the style pages skip 2008/09 and 2009/10


def test_players_page_drops_the_noise_blocks():
    page = page_text(open_page("Players that win"))
    for gone in ("Big five", "Forward group", "Top-four teams minus the rest"):
        assert gone not in page, gone
    assert "Rating points and team success" in page


def test_who_to_sign_drops_the_noise_blocks():
    app = open_page("Who to sign")
    page = page_text(app)
    for gone in ("Extra points per season", "players profiled", "maximum age", "Shortlist"):
        assert gone not in page, gone
    assert "One-package choice" in page
    assert "Assumptions" in page
    # the shortlist headline is the title of its table
    assert any(s.value.startswith("Top midfielder target") for s in app.subheader)


def test_no_presenter_notes_on_screen():
    for step in range(9):
        app = open_page("Squad performance", step)
        assert not app.expander and not app.warning, f"step {step + 1} shows presenter notes"
