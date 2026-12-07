"""M15 and M16: player profile and fit score for the 2015/16 transfer market."""

import functools

import pandas as pd
import pytest

from dashboard import metrics

SEASON = "2015/2016"
BIG_FIVE = "1729, 4769, 7809, 10257, 21518"
RECORD_CUTOFF = "2016-07-07"   # latest player record on or before this date
AGE_ON = pd.Timestamp("2016-07-01")

KEY_SKILLS = {
    "forward": ("finishing", "shot_power", "positioning", "ball_control", "dribbling"),
    "midfielder": ("short_passing", "long_passing", "vision", "ball_control", "stamina"),
    "defender": ("marking", "standing_tackle", "interceptions", "heading_accuracy", "strength"),
}
SKILLS = sorted({s for group in KEY_SKILLS.values() for s in group})


@pytest.fixture(scope="module")
def profile(engine):
    """Hands back a loader, so a failing metric fails the test, not its setup."""
    return functools.cache(lambda: metrics.player_profile(engine).set_index("player_api_id"))


@pytest.fixture(scope="module")
def fit(engine):
    return functools.cache(lambda: metrics.fit_score(engine).set_index("player_api_id"))


# ---- A second road to M15, built in pandas ---------------------------------

STARTS_SQL = f"""
SELECT (j.j ->> (s.side || '_player_' || k))::bigint AS pid,
       s.team AS team, m.match_api_id AS mid, m.date::date AS date,
       (j.j ->> (s.side || '_player_y' || k))::int AS y
FROM match m
JOIN LATERAL (VALUES ('home', m.home_team_api_id),
                     ('away', m.away_team_api_id)) s(side, team) ON TRUE
CROSS JOIN LATERAL (SELECT to_jsonb(m) AS j) j
CROSS JOIN generate_series(1, 11) k
WHERE m.league_id IN ({BIG_FIVE}) AND m.season = '{SEASON}'
"""


@pytest.fixture(scope="module")
def independent(engine):
    """Every 2015/16 big-five player's profile, rebuilt without the metric's SQL.

    Lineups are read slot by slot from each match row turned into JSON, the
    group and club are worked out in pandas, and each player's latest record
    on or before the cutoff is picked in pandas.
    """
    starts = metrics.read_sql(engine, STARTS_SQL).dropna(subset=["pid"])
    starts["pid"] = starts["pid"].astype("int64")
    starts["date"] = pd.to_datetime(starts["date"])
    starts["group"] = pd.cut(
        starts["y"], [0, 1, 4, 8, 11], labels=["goalkeeper", "defender", "midfielder", "forward"]
    ).astype(object)

    count = starts.groupby("pid").size().rename("starts")
    count = count[count >= 10]
    starts = starts[starts.pid.isin(count.index)]

    # Most common group; a tie goes to the group name that sorts first.
    by_group = starts.dropna(subset=["group"]).groupby(["pid", "group"]).size().reset_index(name="n")
    group = (by_group.sort_values(["pid", "n", "group"], ascending=[True, False, True])
             .drop_duplicates("pid").set_index("pid")["group"])
    # Club: the team of his most recent start.
    club = (starts.sort_values(["date", "mid"]).drop_duplicates("pid", keep="last")
            .set_index("pid")["team"].rename("team_api_id"))

    people = pd.concat([count, group.rename("position_group"), club], axis=1)
    people = people[people.position_group.isin(KEY_SKILLS)]

    pids = [int(p) for p in people.index]
    records = metrics.read_sql(
        engine,
        f"SELECT id, player_api_id AS pid, date::date AS date, overall_rating AS rating, "
        f"potential, {', '.join(SKILLS)} FROM player_attributes "
        f"WHERE player_api_id = ANY(:pids) AND date <= :cutoff",
        {"pids": pids, "cutoff": RECORD_CUTOFF},
    )
    records["date"] = pd.to_datetime(records["date"])
    # Same date: the record that has a rating beats its empty twin; then the higher id.
    records["has_rating"] = records["rating"].notna()
    latest = (records.sort_values(["date", "has_rating", "id"])
              .drop_duplicates("pid", keep="last").set_index("pid"))

    names = metrics.read_sql(
        engine,
        "SELECT player_api_id AS pid, player_name, birthday FROM player WHERE player_api_id = ANY(:pids)",
        {"pids": pids},
    ).set_index("pid")
    names["age"] = (AGE_ON - pd.to_datetime(names["birthday"])).dt.days / 365.25

    return people.join(latest.drop(columns=["id", "date", "has_rating"])).join(names[["player_name", "age"]])


# ---- Tests -----------------------------------------------------------------

def test_ac18_profile_counts_and_min_starts(profile):
    """No filters: 1,500 players (637 midfielders, 600 defenders, 263 forwards),
    each with at least 10 starts in 2015/16."""
    rows = profile()
    assert len(rows) == 1500
    assert rows.index.is_unique
    assert rows.position_group.value_counts().to_dict() == {
        "midfielder": 637, "defender": 600, "forward": 263,
    }
    assert (rows["starts"] >= 10).all()


def test_profile_group_club_and_starts_reconcile(profile, independent):
    rows = profile()
    assert sorted(rows.index) == sorted(independent.index)
    both = rows.join(independent, rsuffix="_indep")
    assert (both["position_group"] == both["position_group_indep"]).all()
    assert (both["team_api_id"] == both["team_api_id_indep"]).all()
    assert (both["starts"] == both["starts_indep"]).all()


def test_profile_rating_potential_and_skills_reconcile(profile, independent):
    """Latest record on or before 2016-07-07 (same date: has a rating, then higher id)."""
    both = profile().join(independent, rsuffix="_indep")
    for column in ["rating", "potential", *SKILLS]:
        assert both[column].to_numpy() == pytest.approx(
            both[f"{column}_indep"].to_numpy(), nan_ok=True), column


def test_profile_age_is_on_1_july_2016(profile, independent):
    both = profile().join(independent, rsuffix="_indep")
    assert both["age"].to_numpy() == pytest.approx(both["age_indep"].to_numpy(), abs=0.001)
    assert profile()["age"].between(15, 45).all()


def test_fit_score_is_the_average_of_the_five_key_skills(profile, fit):
    """M16: the average of the player's M15 values on his group's five key skills."""
    rows, scores = profile(), fit()
    assert sorted(scores.index) == sorted(rows.index)
    for group, skills in KEY_SKILLS.items():
        members = rows[rows.position_group == group]
        expected = members[list(skills)].mean(axis=1)
        assert scores.loc[members.index, "fit_score"].to_numpy() == pytest.approx(
            expected.to_numpy())
    assert scores["fit_score"].notna().all()


# ---- M17, M18: shortlist and pass-on list (Issue #18) -----------------------

BASELINE = "2015-07-07"   # ASSUMPTION (spec silent): the "record 12 months earlier"
GROUPS = ["forward", "midfielder", "defender"]


@pytest.fixture(scope="module")
def indep_fit(independent):
    """Fit score per player, from the independent profile (pandas, no metric code)."""
    rows = independent.copy()
    rows["fit"] = float("nan")
    for group, skills in KEY_SKILLS.items():
        mine = rows.position_group == group
        rows.loc[mine, "fit"] = rows.loc[mine, list(skills)].mean(axis=1)
    return rows


@pytest.fixture(scope="module")
def indep_pass_on(engine, indep_fit):
    """Who should be on the pass-on list, worked out in pandas from raw records."""
    rows = indep_fit.copy()
    old = metrics.read_sql(
        engine,
        "SELECT player_api_id AS pid, id, date::date AS date, overall_rating AS prior "
        "FROM player_attributes WHERE player_api_id = ANY(:pids) AND date <= :cut "
        "AND overall_rating IS NOT NULL",
        {"pids": [int(p) for p in rows.index], "cut": BASELINE},
    )
    old["date"] = pd.to_datetime(old["date"])
    prior = old.sort_values(["date", "id"]).drop_duplicates("pid", keep="last").set_index("pid")["prior"]
    rows["prior"] = prior
    bench = metrics.top_four_benchmark(engine).set_index("position_group")["benchmark"]
    rows["fell"] = (rows["prior"] - rows["rating"]) >= 1
    rows["weak"] = rows["fit"] <= rows.groupby("position_group")["fit"].transform(lambda s: s.quantile(1 / 3))
    rows["good"] = rows["rating"] >= rows["position_group"].map(bench)
    return rows[rows.good & (rows.fell | rows.weak)]


@pytest.mark.parametrize("group, name, club, rating, age, potential, fit_value", [
    ("forward", "Neymar", "FC Barcelona", 90, 24.4, 94, 88.4),
    ("midfielder", "Paul Pogba", "Juventus", 86, 23.3, 91, 86.2),
    ("defender", "Aymeric Laporte", "Athletic Club de Bilbao", 83, 22.1, 87, 85.4),
])
def test_ac17_top_of_shortlist_per_group(engine, indep_fit, group, name, club, rating, age,
                                         potential, fit_value):
    """Max age 26, min potential 80: the first row is the player the spec names."""
    rows = metrics.shortlist(engine, group, max_age=26, min_potential=80)
    first = rows.iloc[0]
    assert (first["player_name"], first["club"]) == (name, club)
    assert first["rating"] == rating and first["potential"] == potential
    assert round(float(first["age"]), 1) == age
    assert round(float(first["fit_score"]), 1) == fit_value
    # Reconcile: the whole list is the independent profile, filtered and ranked.
    mine = indep_fit[(indep_fit.position_group == group) & (indep_fit.age <= 26)
                     & (indep_fit.potential >= 80)].sort_values("fit", ascending=False)
    assert len(rows) == len(mine)
    assert set(rows["player_api_id"]) == set(mine.index)
    assert rows["fit_score"].is_monotonic_decreasing
    assert rows["fit_score"].to_numpy() == pytest.approx(mine["fit"].to_numpy())


@pytest.mark.parametrize("group", GROUPS)
def test_ac18_max_age_22(engine, indep_fit, group):
    """Max age 22: only players aged 22.0 or under; same count as the independent road."""
    rows = metrics.shortlist(engine, group, max_age=22)
    assert len(rows) > 0
    assert (rows["age"] <= 22.0).all()
    expected = indep_fit[(indep_fit.position_group == group) & (indep_fit.age <= 22.0)]
    assert set(rows["player_api_id"]) == set(expected.index)


@pytest.mark.parametrize("group, count, example", [
    ("forward", 2, "Wayne Rooney"),
    ("midfielder", 22, "Arjen Robben"),
    ("defender", 22, "Vincent Kompany"),
])
def test_ac19_pass_on_counts(engine, indep_pass_on, group, count, example):
    """No filters beyond the group: the counts the spec states, the named player included."""
    rows = metrics.pass_on_list(engine, group)
    assert len(rows) == count
    assert example in set(rows["player_name"])
    # Reconcile: the same players the independent pandas road finds.
    expected = indep_pass_on[indep_pass_on.position_group == group]
    assert set(rows["player_api_id"]) == set(expected.index)


@pytest.mark.parametrize("group", GROUPS)
def test_ac20_every_row_has_reason(engine, indep_pass_on, group):
    """Every pass-on player shows a reason, and it matches what is true of him."""
    rows = metrics.pass_on_list(engine, group).set_index("player_api_id")
    assert len(rows) > 0
    assert rows["reason"].isin(["rating fell", "weak fit", "both"]).all()
    truth = indep_pass_on.loc[rows.index]
    expected = truth.apply(
        lambda r: "both" if r.fell and r.weak else "rating fell" if r.fell else "weak fit", axis=1)
    assert (rows["reason"] == expected).all()
