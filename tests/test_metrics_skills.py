"""M12 and M13: skill gaps, and age and potential, top-four teams against the rest."""

import functools

import pandas as pd
import pytest

from dashboard import metrics

LIVERPOOL = 8650
SEASON = "2015/2016"
BIG_FIVE = "1729, 4769, 7809, 10257, 21518"


@pytest.fixture(scope="module")
def age_potential(engine):
    """Hands back a loader, so a failing metric fails the test, not its setup."""
    return functools.cache(lambda: metrics.age_potential(engine))


def _top_four_split(age_potential, engine, season=None):
    """Average of the team-season figures, top four against the rest."""
    rows = age_potential()
    if season:
        rows = rows[rows.season == season]
    top = metrics.final_table(engine).query("position <= 4")[
        ["league_id", "season", "team_api_id"]
    ].assign(top_four=True)
    rows = rows.merge(top, on=["league_id", "season", "team_api_id"], how="left")
    rows["top_four"] = rows["top_four"].fillna(False).astype(bool)
    return rows.groupby("top_four")[["age", "potential"]].mean()


# A second road to M13, for one season (all eight together is too slow for the
# server's 30-second limit): a team is top four when fewer than four teams in its
# league-season finished strictly above it (no ranking function), lineups are
# read slot by slot from each match row turned into JSON, and age is worked out
# from seconds rather than a date subtraction.
INDEPENDENT_M13 = f"""
WITH results AS (
    SELECT m.league_id, m.season, s.team,
           SUM(CASE WHEN s.gf > s.ga THEN 3 WHEN s.gf = s.ga THEN 1 ELSE 0 END) AS pts,
           SUM(s.gf - s.ga) AS gd, SUM(s.gf) AS gf
    FROM match m CROSS JOIN LATERAL (VALUES
        (m.home_team_api_id, m.home_team_goal, m.away_team_goal),
        (m.away_team_api_id, m.away_team_goal, m.home_team_goal)) s(team, gf, ga)
    WHERE m.league_id IN ({BIG_FIVE}) AND m.season = :season
    GROUP BY m.league_id, m.season, s.team
),
ranked AS (
    SELECT a.league_id, a.season, a.team,
           (SELECT COUNT(*) FROM results b
            WHERE b.league_id = a.league_id AND b.season = a.season
              AND (b.pts, b.gd, b.gf) > (a.pts, a.gd, a.gf)) < 4 AS top_four
    FROM results a
),
starters AS (
    SELECT r.top_four, r.season, r.team, m.date,
           (j.j ->> (s.side || '_player_' || k))::bigint AS pid
    FROM ranked r
    JOIN match m ON m.league_id = r.league_id AND m.season = r.season
    JOIN LATERAL (VALUES ('home', m.home_team_api_id),
                         ('away', m.away_team_api_id)) s(side, team)
      ON s.team = r.team
    CROSS JOIN LATERAL (SELECT to_jsonb(m) AS j) j
    CROSS JOIN generate_series(1, 11) k
),
figures AS (
    SELECT st.top_four, st.season, st.team,
           EXTRACT(EPOCH FROM (st.date::timestamp - pl.birthday::timestamp))
             / 86400.0 / 365.25 AS age,
           (SELECT pa.potential FROM player_attributes pa
            WHERE pa.player_api_id = st.pid AND pa.date <= st.date
            ORDER BY pa.date DESC LIMIT 1) AS potential
    FROM starters st JOIN player pl ON pl.player_api_id = st.pid
),
per_team_season AS (
    SELECT top_four, season, team, AVG(age) AS age, AVG(potential) AS potential
    FROM figures WHERE potential IS NOT NULL
    GROUP BY top_four, season, team
)
SELECT top_four, AVG(age)::float AS age, AVG(potential)::float AS potential,
       COUNT(*) AS team_seasons
FROM per_team_season
GROUP BY top_four
"""


@pytest.fixture(scope="module")
def independent(engine):
    return metrics.read_sql(engine, INDEPENDENT_M13, {"season": SEASON}).set_index("top_four")


def test_ac14_age_potential_top_four_vs_rest(age_potential, engine):
    """Big five, all seasons: the on-screen top-four and rest averages."""
    split = _top_four_split(age_potential, engine)
    assert split.loc[True, "age"] == pytest.approx(27.0, abs=0.2)
    assert split.loc[False, "age"] == pytest.approx(27.1, abs=0.2)
    assert split.loc[True, "potential"] == pytest.approx(83.0, abs=0.2)
    assert split.loc[False, "potential"] == pytest.approx(77.5, abs=0.2)


def test_ac14_reconciles_with_independent_sql(age_potential, engine, independent):
    """Big five, 2015/16: top four against the rest, rebuilt a different way."""
    split = _top_four_split(age_potential, engine, SEASON)
    for flag in (True, False):
        assert split.loc[flag, "age"] == pytest.approx(independent.loc[flag, "age"], abs=0.01)
        assert split.loc[flag, "potential"] == pytest.approx(
            independent.loc[flag, "potential"], abs=0.01)


def test_one_row_per_big_five_team_season(age_potential):
    """5 leagues, 8 seasons: 784 team-seasons, each listed once, none with a gap."""
    rows = age_potential()
    assert len(rows) == 784
    assert not rows.duplicated(["league_id", "season", "team_api_id"]).any()
    assert rows[["age", "potential"]].notna().all().all()


def test_liverpool_2015_16_reconciles_with_independent_sql(age_potential, engine):
    """One team-season, rebuilt a different way."""
    expected = metrics.read_sql(
        engine,
        """
        WITH sides AS (
            SELECT m.date, to_jsonb(m) AS j, s.side
            FROM match m
            JOIN LATERAL (VALUES ('home', m.home_team_api_id),
                                 ('away', m.away_team_api_id)) s(side, team)
              ON s.team = :t
            WHERE m.season = :season AND m.league_id = 1729
        ),
        starters AS (
            SELECT sd.date, (sd.j ->> (sd.side || '_player_' || k))::bigint AS pid
            FROM sides sd CROSS JOIN generate_series(1, 11) k
        )
        SELECT AVG(EXTRACT(EPOCH FROM (st.date::timestamp - pl.birthday::timestamp))
                   / 86400.0 / 365.25)::float AS age,
               AVG(pot.potential)::float AS potential
        FROM starters st
        JOIN player pl ON pl.player_api_id = st.pid
        JOIN LATERAL (SELECT pa.potential FROM player_attributes pa
                      WHERE pa.player_api_id = st.pid AND pa.date <= st.date
                      ORDER BY pa.date DESC LIMIT 1) pot ON pot.potential IS NOT NULL
        """,
        {"t": LIVERPOOL, "season": SEASON},
    ).iloc[0]
    rows = age_potential()
    liverpool = rows[(rows.team_api_id == LIVERPOOL) & (rows.season == SEASON)]
    assert len(liverpool) == 1
    assert liverpool.iloc[0].age == pytest.approx(expected.age, abs=0.01)
    assert liverpool.iloc[0].potential == pytest.approx(expected.potential, abs=0.01)


# ---- M12: attribute gap ----------------------------------------------------

KEY_SKILLS = {
    "forward": ("finishing", "shot_power", "positioning", "ball_control", "dribbling"),
    "midfielder": ("short_passing", "long_passing", "vision", "ball_control", "stamina"),
    "defender": ("marking", "standing_tackle", "interceptions", "heading_accuracy", "strength"),
}


@pytest.fixture(scope="module")
def attribute_gap(engine):
    """Hands back a loader, so a failing metric fails the test, not its setup."""
    return functools.cache(lambda: metrics.attribute_gap(engine).set_index(["position_group", "skill"]))


def test_ac12_key_skill_gaps(attribute_gap):
    """Big five, all seasons: the six gaps the spec names."""
    gaps = attribute_gap()["gap"]
    expected = {
        ("forward", "finishing"): 6.89,
        ("forward", "shot_power"): 5.03,
        ("midfielder", "vision"): 7.15,
        ("midfielder", "stamina"): 3.63,
        ("defender", "interceptions"): 6.40,
        ("defender", "strength"): 2.34,
    }
    for key, value in expected.items():
        assert gaps.loc[key] == pytest.approx(value, abs=0.05), key


def test_attribute_gap_is_15_rows_five_skills_per_group(attribute_gap):
    gaps = attribute_gap()
    assert len(gaps) == 15
    for group, skills in KEY_SKILLS.items():
        assert sorted(gaps.loc[group].index) == sorted(skills)


def test_gap_is_top_four_minus_the_rest(attribute_gap):
    gaps = attribute_gap()
    assert (gaps["top_four"] - gaps["rest"]).to_numpy() == pytest.approx(gaps["gap"].to_numpy())


STARTERS_SQL = f"""
WITH results AS (
    SELECT m.league_id, m.season, s.team,
           SUM(CASE WHEN s.gf > s.ga THEN 3 WHEN s.gf = s.ga THEN 1 ELSE 0 END) AS pts,
           SUM(s.gf - s.ga) AS gd, SUM(s.gf) AS gf
    FROM match m CROSS JOIN LATERAL (VALUES
        (m.home_team_api_id, m.home_team_goal, m.away_team_goal),
        (m.away_team_api_id, m.away_team_goal, m.home_team_goal)) s(team, gf, ga)
    WHERE m.league_id IN ({BIG_FIVE}) AND m.season = :season
    GROUP BY m.league_id, m.season, s.team
),
ranked AS (
    SELECT a.league_id, a.season, a.team,
           (SELECT COUNT(*) FROM results b
            WHERE b.league_id = a.league_id AND b.season = a.season
              AND (b.pts, b.gd, b.gf) > (a.pts, a.gd, a.gf)) < 4 AS top_four
    FROM results a
),
starters AS (
    SELECT r.top_four, m.date::date AS date,
           (j.j ->> (s.side || '_player_' || k))::bigint AS pid,
           (j.j ->> (s.side || '_player_y' || k))::int AS y
    FROM ranked r
    JOIN match m ON m.league_id = r.league_id AND m.season = r.season
    JOIN LATERAL (VALUES ('home', m.home_team_api_id),
                         ('away', m.away_team_api_id)) s(side, team)
      ON s.team = r.team
    CROSS JOIN LATERAL (SELECT to_jsonb(m) AS j) j
    CROSS JOIN generate_series(1, 11) k
)
SELECT top_four, pid, date,
       CASE WHEN y BETWEEN 2 AND 4 THEN 'defender'
            WHEN y BETWEEN 5 AND 8 THEN 'midfielder'
            WHEN y BETWEEN 9 AND 11 THEN 'forward' END AS position_group
FROM starters WHERE y IS NOT NULL
"""


def _independent_m12(engine, season):
    """A second road to M12: lineups from SQL, then each starter's latest record
    on or before the match date found in pandas (merge_asof), not on the server.
    Two records on one date: the higher id wins, as in the metric."""
    starters = metrics.read_sql(engine, STARTERS_SQL, {"season": season})
    starters = starters.dropna(subset=["position_group", "pid"]).copy()
    starters["pid"] = starters["pid"].astype("int64")
    starters["date"] = pd.to_datetime(starters["date"])
    skills = sorted({k for ks in KEY_SKILLS.values() for k in ks})
    records = metrics.read_sql(
        engine,
        f"SELECT id, player_api_id AS pid, date::date AS date, {', '.join(skills)} "
        "FROM player_attributes WHERE player_api_id = ANY(:pids)",
        {"pids": [int(p) for p in starters["pid"].unique()]},
    )
    records["date"] = pd.to_datetime(records["date"])
    joined = pd.merge_asof(
        starters.sort_values("date"), records.sort_values(["date", "id"]),
        on="date", by="pid", direction="backward",
    )
    rows = []
    for group, group_skills in KEY_SKILLS.items():
        part = joined[joined.position_group == group]
        for skill in group_skills:
            means = part.groupby("top_four")[skill].mean()
            rows.append((group, skill, means[True], means[False]))
    return pd.DataFrame(rows, columns=["position_group", "skill", "top_four", "rest"]).set_index(
        ["position_group", "skill"])


def test_attribute_gap_reconciles_with_independent_road(engine):
    """Big five, 2015/16 only (the server's 30-second limit rules out rebuilding
    all eight seasons on the server): the same figures, found a different way."""
    on_screen = metrics.attribute_gap(engine, season=SEASON).set_index(["position_group", "skill"])
    independent = _independent_m12(engine, SEASON)
    assert len(on_screen) == len(independent) == 15
    for key in independent.index:
        assert on_screen.loc[key, "top_four"] == pytest.approx(independent.loc[key, "top_four"], abs=0.01)
        assert on_screen.loc[key, "rest"] == pytest.approx(independent.loc[key, "rest"], abs=0.01)
