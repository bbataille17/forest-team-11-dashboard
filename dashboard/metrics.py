"""The data layer: one function for each figure the dashboard shows.

Each function takes the database engine and returns a small DataFrame. The
heavy work (joining, filtering, adding up) happens in SQL on the server, so
only the finished numbers travel to the app. Queries on the course server
stop after 30 seconds; aggregating in SQL keeps them well under that.

The screens in streamlit_app.py call these functions; the tests in tests/
call the same functions and check their answers against the database.

Add one function here for each figure your spec defines.
"""

import pandas as pd
import sqlalchemy
from sqlalchemy import text


def read_sql(engine: sqlalchemy.Engine, sql: str, params: dict | None = None) -> pd.DataFrame:
    """Run one read-only query and hand back the rows.

    Values from filters go in `params` (written `:name` in the SQL), never
    pasted into the SQL text.
    """
    with engine.connect() as conn:
        return pd.read_sql(text(sql), conn, params=params)


def about(engine: sqlalchemy.Engine) -> pd.DataFrame:
    """What this database is, in one row. Every course database has it."""
    return read_sql(engine, "SELECT display_name, description, granularity FROM meta.about")



# England, France, Germany, Italy, Spain: the big five leagues the spec covers.
BIG_FIVE = (1729, 4769, 7809, 10257, 21518)


def final_table(engine: sqlalchemy.Engine) -> pd.DataFrame:
    """M1 and M2: the final table of every big-five league-season.

    One row per team per league-season: matches played, points (3 win, 1
    draw), goals for and against, goal difference, position (ranked by
    points, then goal difference, then goals for) and points per match.
    """
    return read_sql(
        engine,
        """
        WITH sides AS (
            SELECT league_id, season, home_team_api_id AS team_api_id,
                   home_team_goal AS gf, away_team_goal AS ga FROM match
            UNION ALL
            SELECT league_id, season, away_team_api_id,
                   away_team_goal, home_team_goal FROM match
        ),
        totals AS (
            SELECT league_id, season, team_api_id,
                   COUNT(*) AS played,
                   SUM(CASE WHEN gf > ga THEN 3 WHEN gf = ga THEN 1 ELSE 0 END) AS points,
                   SUM(gf) AS gf, SUM(ga) AS ga, SUM(gf) - SUM(ga) AS gd
            FROM sides
            WHERE league_id = ANY(:leagues)
            GROUP BY league_id, season, team_api_id
        )
        SELECT t.league_id, t.season, t.team_api_id, tm.team_long_name AS team_name,
               t.played, t.points::int AS points, t.gf::int AS gf, t.ga::int AS ga,
               t.gd::int AS gd,
               RANK() OVER (PARTITION BY t.league_id, t.season
                            ORDER BY t.points DESC, t.gd DESC, t.gf DESC) AS position,
               t.points::float / t.played AS points_per_match
        FROM totals t
        JOIN team tm ON tm.team_api_id = t.team_api_id
        ORDER BY t.league_id, t.season, position
        """,
        {"leagues": list(BIG_FIVE)},
    )


def top_four_gap(engine: sqlalchemy.Engine) -> pd.DataFrame:
    """M3: Liverpool against the Premier League top-four average, by season.

    One row per season per measure (points, scored, conceded): Liverpool's
    value, the top-four average, and the gap (Liverpool minus the average).
    For goals conceded a positive gap is worse.
    """
    return read_sql(
        engine,
        """
        WITH t AS (
            SELECT league_id, season, team_api_id, points, gf, ga,
                   RANK() OVER (PARTITION BY league_id, season
                                ORDER BY points DESC, gd DESC, gf DESC) AS position
            FROM (
                SELECT league_id, season, team_api_id,
                       SUM(CASE WHEN gf > ga THEN 3 WHEN gf = ga THEN 1 ELSE 0 END) AS points,
                       SUM(gf) AS gf, SUM(ga) AS ga, SUM(gf) - SUM(ga) AS gd
                FROM (
                    SELECT league_id, season, home_team_api_id AS team_api_id,
                           home_team_goal AS gf, away_team_goal AS ga FROM match
                    UNION ALL
                    SELECT league_id, season, away_team_api_id,
                           away_team_goal, home_team_goal FROM match
                ) sides
                WHERE league_id = 1729
                GROUP BY league_id, season, team_api_id
            ) s
        ),
        m AS (
            SELECT season, 'points' AS measure, 1 AS ord, team_api_id, position, points::float AS v FROM t
            UNION ALL SELECT season, 'scored', 2, team_api_id, position, gf FROM t
            UNION ALL SELECT season, 'conceded', 3, team_api_id, position, ga FROM t
        )
        SELECT season, measure,
               MAX(CASE WHEN team_api_id = 8650 THEN v END) AS liverpool,
               AVG(CASE WHEN position <= 4 THEN v END) AS top_four_avg,
               MAX(CASE WHEN team_api_id = 8650 THEN v END)
                 - AVG(CASE WHEN position <= 4 THEN v END) AS gap
        FROM m
        GROUP BY season, measure, ord
        ORDER BY season, ord
        """,
    )


# ---- M4 and M5: team style ------------------------------------------------

# The team_attributes record starts in February 2010, so style figures begin
# with the 2010/11 season. Build-up dribbling is left out (mostly empty).
STYLE_FIRST_SEASON = "2010/2011"
STYLE_LAST_SEASON = "2015/2016"

# Shared steps: each big-five team-season with its final position and its
# style ratings, read from the latest record on or before the season's first
# match (a team with no such record is left out).
_STYLE_BASE = """
    WITH sides AS (
        SELECT league_id, season, home_team_api_id AS team_api_id,
               home_team_goal AS gf, away_team_goal AS ga FROM match
        UNION ALL
        SELECT league_id, season, away_team_api_id,
               away_team_goal, home_team_goal FROM match
    ),
    totals AS (
        SELECT league_id, season, team_api_id,
               SUM(CASE WHEN gf > ga THEN 3 WHEN gf = ga THEN 1 ELSE 0 END) AS points,
               COUNT(*) AS played,
               SUM(gf) - SUM(ga) AS gd, SUM(gf) AS gf
        FROM sides
        WHERE league_id = ANY(:leagues) AND season BETWEEN :s_from AND :s_to
        GROUP BY league_id, season, team_api_id
    ),
    ranked AS (
        SELECT t.*, RANK() OVER (PARTITION BY league_id, season
                                 ORDER BY points DESC, gd DESC, gf DESC) AS position,
               (SELECT MIN(date) FROM match m
                 WHERE m.league_id = t.league_id AND m.season = t.season) AS season_start
        FROM totals t
    ),
    styled AS (
        SELECT r.league_id, r.season, r.team_api_id, r.position,
               r.points::float / r.played AS ppm, a.*
        FROM ranked r
        JOIN LATERAL (
            SELECT buildupplayspeed, buildupplaypassing, chancecreationpassing,
                   chancecreationcrossing, chancecreationshooting, defencepressure,
                   defenceaggression, defenceteamwidth,
                   buildupplayspeedclass, buildupplaypassingclass,
                   chancecreationpassingclass, chancecreationshootingclass,
                   defencepressureclass, defenceaggressionclass
            FROM team_attributes ta
            WHERE ta.team_api_id = r.team_api_id AND ta.date <= r.season_start
            ORDER BY ta.date DESC LIMIT 1
        ) a ON TRUE
    ),
    long AS (
        SELECT s.league_id, s.season, s.team_api_id, s.position, v.rating, v.value
        FROM styled s
        CROSS JOIN LATERAL (VALUES
            ('buildupplayspeed', s.buildupplayspeed),
            ('buildupplaypassing', s.buildupplaypassing),
            ('chancecreationpassing', s.chancecreationpassing),
            ('chancecreationcrossing', s.chancecreationcrossing),
            ('chancecreationshooting', s.chancecreationshooting),
            ('defencepressure', s.defencepressure),
            ('defenceaggression', s.defenceaggression),
            ('defenceteamwidth', s.defenceteamwidth)
        ) AS v(rating, value)
    )
"""


def _style_params(season_from: str, season_to: str) -> dict:
    """Season range for the style queries, never starting before 2010/11."""
    return {
        "leagues": list(BIG_FIVE),
        "s_from": max(season_from, STYLE_FIRST_SEASON),
        "s_to": season_to,
    }


def style_rating(
    engine: sqlalchemy.Engine,
    season_from: str = STYLE_FIRST_SEASON,
    season_to: str = STYLE_LAST_SEASON,
) -> pd.DataFrame:
    """M4: each team's style ratings, per season.

    One row per team per season per rating (eight ratings), 2010/11 onward.
    A season range that starts earlier is cut back to 2010/11.
    """
    return read_sql(
        engine,
        _STYLE_BASE
        + """
        SELECT l.league_id, l.season, l.team_api_id, tm.team_long_name AS team_name,
               l.rating, l.value
        FROM long l JOIN team tm ON tm.team_api_id = l.team_api_id
        WHERE l.value IS NOT NULL
        ORDER BY l.league_id, l.season, l.team_api_id, l.rating
        """,
        _style_params(season_from, season_to),
    )


def style_gap_liverpool(
    engine: sqlalchemy.Engine,
    season_from: str = STYLE_FIRST_SEASON,
    season_to: str = STYLE_LAST_SEASON,
) -> pd.DataFrame:
    """M5, Liverpool view: Liverpool's rating minus the Premier League top-four average.

    One row per season per rating: Liverpool's value, the top-four average and
    the gap (positive = above the top four, a strength to keep).
    """
    return read_sql(
        engine,
        _STYLE_BASE
        + """
        SELECT season, rating,
               MAX(CASE WHEN team_api_id = 8650 THEN value END) AS liverpool,
               AVG(CASE WHEN position <= 4 THEN value END) AS top_four_avg,
               MAX(CASE WHEN team_api_id = 8650 THEN value END)
                 - AVG(CASE WHEN position <= 4 THEN value END) AS gap
        FROM long
        WHERE league_id = 1729
        GROUP BY season, rating
        HAVING MAX(CASE WHEN team_api_id = 8650 THEN value END) IS NOT NULL
        ORDER BY season, rating
        """,
        _style_params(season_from, season_to),
    )


def style_gap_league(
    engine: sqlalchemy.Engine,
    season_from: str = STYLE_FIRST_SEASON,
    season_to: str = STYLE_LAST_SEASON,
) -> pd.DataFrame:
    """M5, league-wide view: top-four teams minus all other teams, big five.

    One row per rating, over every team-season in the range: the top-four
    average, the rest's average, the gap, and how many team-seasons were used.
    """
    return read_sql(
        engine,
        _STYLE_BASE
        + """
        SELECT rating,
               AVG(CASE WHEN position <= 4 THEN value END) AS top_four_avg,
               AVG(CASE WHEN position > 4 THEN value END) AS rest_avg,
               AVG(CASE WHEN position <= 4 THEN value END)
                 - AVG(CASE WHEN position > 4 THEN value END) AS gap,
               COUNT(*) AS team_seasons
        FROM long
        WHERE value IS NOT NULL
        GROUP BY rating
        ORDER BY rating
        """,
        _style_params(season_from, season_to),
    )


# ---- M6: style classes ----------------------------------------------------

# A class with fewer team-seasons than this is marked "too few teams".
MIN_CLASS_TEAM_SEASONS = 10

_CLASS_LONG = """
    , classes AS (
        SELECT s.league_id, s.season, s.team_api_id, s.ppm, v.style, v.class
        FROM styled s
        CROSS JOIN LATERAL (VALUES
            ('buildupplayspeedclass', s.buildupplayspeedclass),
            ('buildupplaypassingclass', s.buildupplaypassingclass),
            ('chancecreationpassingclass', s.chancecreationpassingclass),
            ('chancecreationshootingclass', s.chancecreationshootingclass),
            ('defencepressureclass', s.defencepressureclass),
            ('defenceaggressionclass', s.defenceaggressionclass)
        ) AS v(style, class)
        WHERE v.class IS NOT NULL
    ),
    results AS (
        SELECT style, class, COUNT(*) AS team_seasons, AVG(ppm) AS points_per_match,
               COUNT(*) < :min_n AS too_few
        FROM classes GROUP BY style, class
    )
"""


def style_class_results(
    engine: sqlalchemy.Engine,
    season_from: str = STYLE_FIRST_SEASON,
    season_to: str = STYLE_LAST_SEASON,
) -> pd.DataFrame:
    """M6: points per match for each style class, big five, 2010/11 onward.

    One row per style per class: team-seasons in the class, average points
    per match, and `too_few` (True under 10 team-seasons: show "too few teams").
    """
    return read_sql(
        engine,
        _STYLE_BASE
        + _CLASS_LONG
        + """
        SELECT style, class, team_seasons, points_per_match, too_few
        FROM results ORDER BY style, points_per_match DESC
        """,
        {**_style_params(season_from, season_to), "min_n": MIN_CLASS_TEAM_SEASONS},
    )


def style_class_liverpool(
    engine: sqlalchemy.Engine,
    season: str = STYLE_LAST_SEASON,
    season_from: str = STYLE_FIRST_SEASON,
    season_to: str = STYLE_LAST_SEASON,
) -> pd.DataFrame:
    """M6, Liverpool view: Liverpool's class on each style against the best class.

    One row per style: Liverpool's class (read from the same record as M4) and
    that class's points per match, the best class (among those with enough
    teams) and its points per match, and the gap (best minus Liverpool's).
    """
    return read_sql(
        engine,
        _STYLE_BASE
        + _CLASS_LONG
        + """
        , lfc AS (
            SELECT style, class FROM classes
            WHERE team_api_id = 8650 AND league_id = 1729 AND season = :season
        ),
        best AS (
            SELECT DISTINCT ON (style) style, class, points_per_match
            FROM results WHERE NOT too_few
            ORDER BY style, points_per_match DESC
        )
        SELECT l.style, l.class, r.points_per_match,
               b.class AS best_class, b.points_per_match AS best_points_per_match,
               b.points_per_match - r.points_per_match AS gap
        FROM lfc l
        JOIN results r ON r.style = l.style AND r.class = l.class
        JOIN best b ON b.style = l.style
        ORDER BY l.style
        """,
        {
            **_style_params(season_from, season_to),
            "min_n": MIN_CLASS_TEAM_SEASONS,
            "season": season,
        },
    )
