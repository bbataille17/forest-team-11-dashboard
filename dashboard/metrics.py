"""The data layer: one function for each figure the dashboard shows.

Each function takes the database engine and returns a small DataFrame. The
heavy work (joining, filtering, adding up) happens in SQL on the server, so
only the finished numbers travel to the app. Queries on the course server
stop after 30 seconds; aggregating in SQL keeps them well under that.

The screens in streamlit_app.py call these functions; the tests in tests/
call the same functions and check their answers against the database.

Add one function here for each figure your spec defines.
"""

import numpy as np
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


_RATING_CACHE: dict = {}


def position_group_rating(engine: sqlalchemy.Engine) -> pd.DataFrame:
    """M7, M8, M9, computed once per engine and shared (the query takes about 11 seconds).

    The slope, the benchmark, the package value and the pass-on list all start
    from this table, so each used to run the query again. A copy is returned so
    a caller cannot change what the others see.
    """
    if engine not in _RATING_CACHE:
        _RATING_CACHE[engine] = _position_group_rating_query(engine)
    return _RATING_CACHE[engine].copy()


def _position_group_rating_query(engine: sqlalchemy.Engine) -> pd.DataFrame:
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


# ---- M10: rating-to-points slope -------------------------------------------

def rating_points_slope(engine: sqlalchemy.Engine) -> pd.DataFrame:
    """M10: how many points per match one more rating point is worth, per group.

    A straight-line fit of points per match (M2, y) on the group's average
    rating (M9, x) over every big-five team-season, 2008/09 to 2015/16.

    One row per position group (defender, midfielder, forward) with the slope
    (points per match per rating point), the correlation and the number of
    team-seasons used.
    """
    ppm = final_table(engine)[["league_id", "season", "team_api_id", "points_per_match"]]
    ratings = position_group_rating(engine)
    ratings = ratings[ratings.position_group != "goalkeeper"]
    joined = ratings.merge(ppm, on=["league_id", "season", "team_api_id"])
    rows = []
    for group, g in joined.groupby("position_group"):
        slope, _ = np.polyfit(g.rating, g.points_per_match, 1)
        rows.append({
            "position_group": group,
            "slope": float(slope),
            "correlation": float(np.corrcoef(g.rating, g.points_per_match)[0, 1]),
            "team_seasons": len(g),
        })
    return pd.DataFrame(rows, columns=["position_group", "slope", "correlation", "team_seasons"])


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


# ---- M14: package value ----------------------------------------------------

# (package name, position group, signings k, starters n), as the spec defines them
PACKAGES = [
    ("One forward", "forward", 1, 2),
    ("Two midfielders", "midfielder", 2, 4),
    ("A new back line", "defender", 4, 4),
]

def package_value(
    engine: sqlalchemy.Engine, signing_rating: float | None = None
) -> pd.DataFrame:
    """M14: extra points per season each signing package would add for Liverpool.

    Extra points = slope (M10) x 38 x (k / n) x (target minus Liverpool's
    2015/16 M9). Forward: k=1, n=2. Midfield: k=2, n=4. Back line: k=4, n=4.
    The target is the top-four benchmark (M11) unless a signing rating is given,
    in which case that rating is used for every package.

    One row per package (one forward, two midfielders, a new back line) with
    the columns package, position_group, signings (k), starters (n), slope,
    liverpool, target, extra_points, and largest (True on the one package with
    the most extra points).
    """
    slope = rating_points_slope(engine)[["position_group", "slope"]]
    ratings = top_four_benchmark(engine)[["position_group", "benchmark", "liverpool"]]
    packages = pd.DataFrame(
        PACKAGES, columns=["package", "position_group", "signings", "starters"]
    ).merge(slope, on="position_group").merge(ratings, on="position_group")

    # A viewer's signing rating replaces the top-four benchmark for every package.
    packages["target"] = packages.benchmark if signing_rating is None else signing_rating
    packages["extra_points"] = (
        packages.slope * 38 * (packages.signings / packages.starters)
        * (packages.target - packages.liverpool)
    )
    # Largest first, as screen 4 draws it. Only a package that adds points can be
    # the largest; with a low signing rating none is marked.
    packages = packages.sort_values("extra_points", ascending=False, ignore_index=True)
    packages["largest"] = (packages.extra_points == packages.extra_points.max()) & (
        packages.extra_points > 0
    )
    return packages[[
        "package", "position_group", "signings", "starters", "slope",
        "liverpool", "target", "extra_points", "largest",
    ]]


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


# ---- M15, M16: player profile and fit score --------------------------------

PROFILE_RECORD_DATE = "2016-07-07"   # each player's latest record on or before this date
PROFILE_AGE_DATE = "2016-07-01"      # age is worked out on this date
PROFILE_MIN_STARTS = 10


def player_profile(engine: sqlalchemy.Engine) -> pd.DataFrame:
    """M15: one row for each player with enough 2015/16 starts in the big five.

    Included: players with at least 10 starts in 2015/16. Position group is
    the M8 group he started in most often (a tie goes to the group name that
    sorts first: defender, forward, midfielder); goalkeepers are left out,
    since no signing package includes one. Club is the club of his most
    recent start. Rating, potential and the key skills come from his latest
    record on or before 2016-07-07 (two records on one date: the one that has a
    rating, since some dates carry an empty twin; then the higher id).
    Age is in years on 1 July 2016 (days divided by 365.25).

    Columns: player_api_id, player_name, position_group, team_api_id, club,
    starts, rating, potential, age, then the 14 key skills (M12's list).
    """
    skills = sorted({s for group in KEY_SKILLS.values() for s in group})

    # Starts by player, position group and club, with the most recent start of each.
    by_slot = read_sql(
        engine,
        f"""
        WITH slots AS (
            {_lineup_slots()}
        )
        SELECT player_api_id, team_api_id,
               CASE WHEN y = 1 THEN 'goalkeeper'
                    WHEN y BETWEEN 2 AND 4 THEN 'defender'
                    WHEN y BETWEEN 5 AND 8 THEN 'midfielder'
                    WHEN y BETWEEN 9 AND 11 THEN 'forward' END AS position_group,
               COUNT(*) AS starts, MAX(date::date) AS last_date, MAX(match_api_id) AS last_match
        FROM slots
        WHERE league_id = ANY(:leagues) AND season = :season AND player_api_id IS NOT NULL
        GROUP BY player_api_id, team_api_id, position_group
        """,
        {"leagues": list(BIG_FIVE), "season": REVIEW_SEASON},
    )
    by_slot["last_date"] = pd.to_datetime(by_slot["last_date"])

    starts = by_slot.groupby("player_api_id")["starts"].sum()
    starts = starts[starts >= PROFILE_MIN_STARTS]
    by_slot = by_slot[by_slot.player_api_id.isin(starts.index)]

    group = (
        by_slot.dropna(subset=["position_group"])
        .groupby(["player_api_id", "position_group"], as_index=False)["starts"].sum()
        .sort_values(["player_api_id", "starts", "position_group"], ascending=[True, False, True])
        .drop_duplicates("player_api_id")
        .set_index("player_api_id")["position_group"]
    )
    club = (
        by_slot.groupby(["player_api_id", "team_api_id"], as_index=False)[["last_date", "last_match"]].max()
        .sort_values(["last_date", "last_match"])
        .drop_duplicates("player_api_id", keep="last")
        .set_index("player_api_id")["team_api_id"]
    )
    people = pd.concat([starts, group, club], axis=1, join="inner")
    people = people[people.position_group.isin(KEY_SKILLS)]
    pids = [int(p) for p in people.index]

    details = read_sql(
        engine,
        f"""
        SELECT pl.player_api_id, pl.player_name,
               ((CAST(:age_date AS date) - pl.birthday::date) / 365.25)::float AS age,
               pa.overall_rating AS rating, pa.potential, {', '.join('pa.' + s for s in skills)}
        FROM player pl
        LEFT JOIN LATERAL (
            SELECT * FROM player_attributes p
            WHERE p.player_api_id = pl.player_api_id AND p.date <= CAST(:cutoff AS date)
            ORDER BY p.date DESC, (p.overall_rating IS NOT NULL) DESC, p.id DESC LIMIT 1
        ) pa ON TRUE
        WHERE pl.player_api_id = ANY(:pids)
        """,
        {"pids": pids, "cutoff": PROFILE_RECORD_DATE, "age_date": PROFILE_AGE_DATE},
    ).set_index("player_api_id")
    clubs = read_sql(
        engine,
        "SELECT team_api_id, team_long_name AS club FROM team WHERE team_api_id = ANY(:teams)",
        {"teams": [int(t) for t in people["team_api_id"].unique()]},
    ).set_index("team_api_id")

    out = people.join(details).join(clubs, on="team_api_id")
    columns = ["player_name", "position_group", "team_api_id", "club", "starts",
               "rating", "potential", "age", *skills]
    return out[columns].sort_index().reset_index()


def fit_score(engine: sqlalchemy.Engine) -> pd.DataFrame:
    """M16: how well each M15 player fits the skills that separate top-four starters.

    The average of the player's M15 values on the five key skills of his
    position group (the M12 list). One row per player: player_api_id,
    player_name, position_group, club, fit_score.
    """
    players = player_profile(engine)
    players["fit_score"] = float("nan")
    for group, skills in KEY_SKILLS.items():
        mine = players.position_group == group
        players.loc[mine, "fit_score"] = players.loc[mine, list(skills)].mean(axis=1)
    return players[["player_api_id", "player_name", "position_group", "club", "fit_score"]]


# ---- M17, M18: shortlist and pass-on list ------------------------------------

PASS_ON_BASELINE_DATE = "2015-07-07"   # ASSUMPTION (spec silent): "12 months earlier" = latest record on or before this date


def _profile_with_fit(engine: sqlalchemy.Engine) -> pd.DataFrame:
    """M15 for every player, with his M16 fit score added as `fit_score`."""
    players = player_profile(engine)
    players["fit_score"] = float("nan")
    for group, skills in KEY_SKILLS.items():
        mine = players.position_group == group
        players.loc[mine, "fit_score"] = players.loc[mine, list(skills)].mean(axis=1)
    return players


def shortlist(
    engine: sqlalchemy.Engine,
    position_group: str,
    max_age: float | None = None,
    min_potential: float | None = None,
) -> pd.DataFrame:
    """M17: the M15 players in one position group, ranked by fit score (M16), best first.

    position_group is 'forward', 'midfielder' or 'defender'. max_age keeps
    players aged max_age or under on 1 July 2016; min_potential keeps players
    with potential of min_potential or more; None means no limit.

    Columns: player_api_id, player_name, club, rating, age, potential,
    fit_score (highest fit score first).
    """
    rows = _profile_with_fit(engine)
    rows = rows[rows.position_group == position_group]
    if max_age is not None:
        rows = rows[rows.age <= max_age]
    if min_potential is not None:
        rows = rows[rows.potential >= min_potential]
    columns = ["player_api_id", "player_name", "club", "rating", "age", "potential", "fit_score"]
    return (rows[columns].sort_values(["fit_score", "player_api_id"], ascending=[False, True])
            .reset_index(drop=True))


def pass_on_list(engine: sqlalchemy.Engine, position_group: str) -> pd.DataFrame:
    """M18: well-rated players in one position group the club should pass on, with the reason.

    A player is listed when his rating is at or above his group's M11
    benchmark AND (a) his rating fell by 1 or more points against his latest
    record on or before PASS_ON_BASELINE_DATE, or (b) his fit score (M16) is
    in the bottom third of his group (at or below the group's one-third
    cut-off, measured across every M15 player in the group).

    Columns: player_api_id, player_name, club, rating, previous_rating,
    fit_score, reason. reason is 'rating fell', 'weak fit' or 'both'.
    Weakest fit first.
    """
    everyone = _profile_with_fit(engine)
    group = everyone[everyone.position_group == position_group].copy()
    cutoff = group["fit_score"].quantile(1 / 3)

    benchmark = top_four_benchmark(engine).set_index("position_group")["benchmark"]
    previous = read_sql(
        engine,
        """
        SELECT DISTINCT ON (player_api_id) player_api_id, overall_rating AS previous_rating
        FROM player_attributes
        WHERE player_api_id = ANY(:pids) AND date <= CAST(:baseline AS date)
          AND overall_rating IS NOT NULL
        ORDER BY player_api_id, date DESC, id DESC
        """,
        {"pids": [int(p) for p in group["player_api_id"]], "baseline": PASS_ON_BASELINE_DATE},
    )
    group = group.merge(previous, on="player_api_id", how="left")

    fell = (group["previous_rating"] - group["rating"]) >= 1
    weak = group["fit_score"] <= cutoff
    good = group["rating"] >= benchmark[position_group]
    group["reason"] = np.select([fell & weak, fell, weak], ["both", "rating fell", "weak fit"], "")
    out = group[good & (fell | weak)]
    columns = ["player_api_id", "player_name", "club", "rating", "previous_rating",
               "fit_score", "reason"]
    return (out[columns].sort_values(["fit_score", "player_api_id"])
            .reset_index(drop=True))
