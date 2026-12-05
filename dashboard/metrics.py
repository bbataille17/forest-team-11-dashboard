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

# Liverpool, and the season under review.
LIVERPOOL = 8650
REVIEW_SEASON = "2015/2016"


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


# ---- M7, M8, M9: player rating on the day and position-group rating --------

def _lineup_slots() -> str:
    """The 22 lineup slots of a match as (side, slot, player, y) rows (SQL)."""
    parts = []
    for side in ("home", "away"):
        for k in range(1, 12):
            parts.append(
                f"SELECT league_id, season, date, match_api_id, "
                f"{side}_team_api_id AS team_api_id, {side}_player_{k} AS player_api_id, "
                f"{side}_player_y{k} AS y, '{side}' AS side FROM match"
            )
    return "\nUNION ALL\n".join(parts)


def position_group_rating(engine: sqlalchemy.Engine) -> pd.DataFrame:
    """M7, M8, M9: average starter rating for each position group of a team-season.

    M7: a starter's overall_rating from the latest record on or before the
    match date. M8: the group from the lineup row coordinate y (1 goalkeeper,
    2-4 defender, 5-8 midfielder, 9-11 forward). M9: the average of the
    starters in the group for each match side, then the average across the
    team's matches in the season. A side with fewer than 11 starters that have
    a position and a rating is skipped.

    One row per team per season per group, with the number of matches used.
    """
    return read_sql(
        engine,
        f"""
        WITH slots AS (
            {_lineup_slots()}
        ),
        rated AS (
            SELECT s.league_id, s.season, s.team_api_id, s.match_api_id, s.side,
                   CASE WHEN s.y = 1 THEN 'goalkeeper'
                        WHEN s.y BETWEEN 2 AND 4 THEN 'defender'
                        WHEN s.y BETWEEN 5 AND 8 THEN 'midfielder'
                        WHEN s.y BETWEEN 9 AND 11 THEN 'forward' END AS position_group,
                   p.overall_rating AS rating
            FROM slots s
            JOIN LATERAL (
                SELECT pa.overall_rating FROM player_attributes pa
                WHERE pa.player_api_id = s.player_api_id AND pa.date <= s.date
                ORDER BY pa.date DESC LIMIT 1
            ) p ON TRUE
            WHERE s.league_id = ANY(:leagues) AND s.y IS NOT NULL
              AND p.overall_rating IS NOT NULL
        ),
        full_sides AS (
            SELECT match_api_id, side FROM rated
            GROUP BY match_api_id, side HAVING COUNT(*) = 11
        ),
        per_side AS (
            SELECT r.league_id, r.season, r.team_api_id, r.position_group,
                   AVG(r.rating) AS side_rating
            FROM rated r
            JOIN full_sides f ON f.match_api_id = r.match_api_id AND f.side = r.side
            WHERE r.position_group IS NOT NULL
            GROUP BY r.league_id, r.season, r.team_api_id, r.match_api_id, r.side,
                     r.position_group
        )
        SELECT p.league_id, p.season, p.team_api_id, tm.team_long_name AS team_name,
               p.position_group, AVG(p.side_rating)::float AS rating, COUNT(*) AS matches
        FROM per_side p JOIN team tm ON tm.team_api_id = p.team_api_id
        GROUP BY p.league_id, p.season, p.team_api_id, tm.team_long_name, p.position_group
        ORDER BY p.league_id, p.season, p.team_api_id, p.position_group
        """,
        {"leagues": list(BIG_FIVE)},
    )


# ---- M11: top-four benchmark ----------------------------------------------

def top_four_benchmark(engine: sqlalchemy.Engine) -> pd.DataFrame:
    """M11: the rating a top-four team typically fields in each position group.

    The benchmark is the average M9 group rating across top-four team-seasons
    (M1 position 1 to 4) in the big five, all seasons. Liverpool's 2015/16 M9
    sits alongside.

    One row per group (forward, midfielder, defender) with the columns
    position_group, benchmark, team_seasons (top-four team-seasons averaged)
    and liverpool.
    """
    # No package signs a goalkeeper, so that group has no benchmark.
    ratings = position_group_rating(engine).query("position_group != 'goalkeeper'")
    top_four = final_table(engine).query("position <= 4")[["league_id", "season", "team_api_id"]]

    benchmark = (
        ratings.merge(top_four, on=["league_id", "season", "team_api_id"])
        .groupby("position_group", as_index=False)
        .agg(benchmark=("rating", "mean"), team_seasons=("rating", "size"))
    )
    liverpool = ratings.query("team_api_id == @LIVERPOOL and season == @REVIEW_SEASON")
    liverpool = liverpool[["position_group", "rating"]].rename(columns={"rating": "liverpool"})
    return benchmark.merge(liverpool, on="position_group")


# ---- M13: age and potential ------------------------------------------------

def age_potential(engine: sqlalchemy.Engine) -> pd.DataFrame:
    """M13: average age and potential of a team's starters, by team-season.

    Age is the match date minus the player's birthday, in years (days divided
    by 365.25). Potential comes from the same record M7 uses for the rating:
    the player's latest record on or before the match date. A starter whose
    record has no potential is left out of both averages.

    One row per big-five team per season, with the columns league_id, season,
    team_api_id, team_name, age, potential and starters (starter appearances
    averaged). Join to final_table (M1) to compare top four with the rest.
    """
    return read_sql(
        engine,
        f"""
        WITH slots AS (
            {_lineup_slots()}
        ),
        starters AS (
            SELECT s.league_id, s.season, s.team_api_id,
                   (s.date::date - pl.birthday::date) / 365.25 AS age,
                   p.potential
            FROM slots s
            JOIN player pl ON pl.player_api_id = s.player_api_id
            JOIN LATERAL (
                SELECT pa.potential FROM player_attributes pa
                WHERE pa.player_api_id = s.player_api_id AND pa.date <= s.date
                ORDER BY pa.date DESC LIMIT 1
            ) p ON p.potential IS NOT NULL
            WHERE s.league_id = ANY(:leagues)
        )
        SELECT st.league_id, st.season, st.team_api_id, tm.team_long_name AS team_name,
               AVG(st.age)::float AS age, AVG(st.potential)::float AS potential,
               COUNT(*) AS starters
        FROM starters st JOIN team tm ON tm.team_api_id = st.team_api_id
        GROUP BY st.league_id, st.season, st.team_api_id, tm.team_long_name
        ORDER BY st.league_id, st.season, st.team_api_id
        """,
        {"leagues": list(BIG_FIVE)},
    )


# ---- M12: attribute gap ----------------------------------------------------

# The five skills that matter most in each position group.
KEY_SKILLS = {
    "forward": ("finishing", "shot_power", "positioning", "ball_control", "dribbling"),
    "midfielder": ("short_passing", "long_passing", "vision", "ball_control", "stamina"),
    "defender": ("marking", "standing_tackle", "interceptions", "heading_accuracy", "strength"),
}


def attribute_gap(engine: sqlalchemy.Engine, season: str | None = None) -> pd.DataFrame:
    """M12: which skills separate top-four starters from the rest, by position group.

    For each key skill of a group, the average among starters (each match
    appearance counts) of top-four teams, the average among starters of all
    other big-five teams, and the gap (top four minus the rest). Each starter's
    skills come from the record M7 uses: his latest on or before the match
    date (when two records share a date, the one with the higher id). Starters
    without a lineup position are skipped (M8). Top four means
    position 1 to 4 in that league-season's final table (M1).

    All big-five seasons unless `season` (such as "2015/2016") is given.
    One row per group per key skill (15 rows): position_group, skill,
    top_four, rest, gap.
    """
    skills = sorted({s for group in KEY_SKILLS.values() for s in group})
    columns = ", ".join(f"pa.{s}" for s in skills)
    totals = ", ".join(f"SUM(p.{s})::float AS {s}_sum, COUNT(p.{s}) AS {s}_n" for s in skills)
    per_team = read_sql(
        engine,
        f"""
        WITH slots AS (
            {_lineup_slots()}
        ),
        grouped AS (
            SELECT league_id, season, team_api_id, player_api_id, date,
                   CASE WHEN y BETWEEN 2 AND 4 THEN 'defender'
                        WHEN y BETWEEN 5 AND 8 THEN 'midfielder'
                        WHEN y BETWEEN 9 AND 11 THEN 'forward' END AS position_group
            FROM slots
            WHERE league_id = ANY(:leagues) AND y IS NOT NULL
              AND (CAST(:season AS text) IS NULL OR season = :season)
        )
        SELECT g.league_id, g.season, g.team_api_id, g.position_group, {totals}
        FROM grouped g
        JOIN LATERAL (
            SELECT {columns} FROM player_attributes pa
            WHERE pa.player_api_id = g.player_api_id AND pa.date <= g.date
            ORDER BY pa.date DESC, pa.id DESC LIMIT 1
        ) p ON TRUE
        WHERE g.position_group IS NOT NULL
        GROUP BY g.league_id, g.season, g.team_api_id, g.position_group
        """,
        {"leagues": list(BIG_FIVE), "season": season},
    )

    top_four = final_table(engine).query("position <= 4")[["league_id", "season", "team_api_id"]]
    top_four = top_four.assign(top_four=True)
    per_team = per_team.merge(top_four, on=["league_id", "season", "team_api_id"], how="left")
    per_team["top_four"] = per_team["top_four"].fillna(False).astype(bool)

    rows = []
    for group, group_skills in KEY_SKILLS.items():
        part = per_team[per_team.position_group == group]
        for skill in group_skills:
            sums = part.groupby("top_four")[f"{skill}_sum"].sum()
            counts = part.groupby("top_four")[f"{skill}_n"].sum()
            top, rest = sums[True] / counts[True], sums[False] / counts[False]
            rows.append((group, skill, top, rest, top - rest))
    return pd.DataFrame(rows, columns=["position_group", "skill", "top_four", "rest", "gap"])
