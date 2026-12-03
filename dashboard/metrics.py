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
