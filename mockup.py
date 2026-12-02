"""Mockup of the four screens, with made-up numbers, for sign-off before building.

Run it with:  streamlit run mockup.py

Every figure is a fixed value pasted in here. Where spec.md gives a real
value (for example the 2015/16 table and the package figures) it is used;
everything else is a plausible stand-in. This file never connects to the
database. It is deleted before the final deploy.
"""

import pandas as pd
import streamlit as st

from dashboard import charts

st.set_page_config(page_title="Liverpool 2016 recruitment (mockup)", layout="wide")

SEASONS = ["2008/09", "2009/10", "2010/11", "2011/12", "2012/13", "2013/14", "2014/15", "2015/16"]
GROUPS = ["Forward", "Midfielder", "Defender"]
# Made-up season-by-season scaling, so Screen 1 visibly follows the season range.
# 2015/16 is 1.0: those values are the spec's. The real app reads each season.
FACTOR = dict(zip(SEASONS, [1.3, 1.1, 0.8, 0.9, 1.2, 0.7, 1.05, 1.0]))


def mockup_warning() -> None:
    st.warning("Mockup: made-up numbers")


def season_slider(options: list[str]) -> tuple[str, str]:
    return st.sidebar.select_slider("Season range", options=options, value=(options[0], options[-1]))


# ---------------------------------------------------------------- Screen 1
def screen_1() -> None:
    mockup_warning()
    first, last = season_slider(SEASONS)
    st.sidebar.caption("Style figures use only 2010/11 onward.")

    measures = {
        "Points": (
            [86, 63, 58, 52, 61, 84, 62, 60],
            [83.5, 78.0, 73.0, 79.5, 78.25, 82.75, 79.0, 72.0],
        ),
        "Goals scored": (
            [77, 61, 59, 47, 71, 101, 52, 63],
            [75.0, 72.5, 69.0, 76.0, 74.5, 85.5, 72.0, 68.25],
        ),
        "Goals conceded": (
            [27, 35, 44, 40, 43, 50, 48, 50],
            [30.0, 33.0, 36.5, 35.0, 38.0, 38.75, 37.5, 37.0],
        ),
    }
    keep = [first <= s <= last for s in SEASONS]
    seasons = [s for s, k in zip(SEASONS, keep) if k]
    if not seasons:
        charts.nothing_to_show("this season range")
        return
    frames = {}
    for name, (liverpool, top4) in measures.items():
        frame = pd.DataFrame(
            {
                "Season": seasons,
                "Liverpool": [v for v, k in zip(liverpool, keep) if k],
                "Top four": [v for v, k in zip(top4, keep) if k],
            }
        )
        frame["Gap"] = frame["Liverpool"] - frame["Top four"]
        frames[name] = frame
    latest = seasons[-1]
    pts = frames["Points"].iloc[-1]

    st.caption("Screen 1 · Where we fall short")
    side = "behind" if pts["Gap"] < 0 else "ahead of"
    st.title(
        f"In {latest} Liverpool finished {charts.fmt(abs(pts['Gap']), 'number')} points "
        f"{side} the top-four average."
    )
    charts.kpi_row(
        [
            {
                "label": f"Points, {latest}",
                "value": pts["Liverpool"],
                "kind": "number",
                "delta": pts["Gap"],
                "versus": "vs top four",
            },
            {
                "label": f"Goals scored, {latest}",
                "value": frames["Goals scored"].iloc[-1]["Liverpool"],
                "kind": "number",
                "delta": frames["Goals scored"].iloc[-1]["Gap"],
                "versus": "vs top four",
            },
            {
                "label": f"Goals conceded, {latest}",
                "value": frames["Goals conceded"].iloc[-1]["Liverpool"],
                "kind": "number",
                "delta": frames["Goals conceded"].iloc[-1]["Gap"],
                "versus": "vs top four",
                "delta_color": "inverse",
            },
        ]
    )

    # Q1
    measure = st.radio("Measure", list(measures), horizontal=True)
    frame = frames[measure]
    gap = frame.iloc[-1]["Gap"]
    charts.headline(
        f"Liverpool's {measure.lower()} gap to the top four was "
        f"{'+' if gap >= 0 else '-'}{charts.fmt(abs(gap), 'number')} in {latest}",
        f"Liverpool minus the top-four average, Premier League, {first} to {last}. "
        "For goals conceded, a positive gap is worse.",
    )
    charts.show(charts.trend_line(frame, "Season", "Gap", kind="number"))

    # Q2
    if latest < "2010/11":
        st.info("Style ratings start in 2010/11, so there is nothing to show for this season range.")
    else:
        ratings = pd.DataFrame(
            {
                "Rating": [
                    "Build-up speed", "Build-up passing", "Chance creation: passing",
                    "Chance creation: crossing", "Chance creation: shooting",
                    "Defensive pressure", "Defensive aggression", "Defensive team width",
                ],
                "Gap": [
                    round(g * FACTOR[latest], 2)
                    for g in [15.5, -6.0, -4.0, -15.25, -9.0, -8.0, 3.0, -2.0]
                ],
            }
        )
        best = ratings.loc[ratings["Gap"].idxmax()]
        worst = ratings.loc[ratings["Gap"].idxmin()]
        charts.headline(
            f"{best['Rating']} is a strength to keep; {worst['Rating']} is the biggest shortfall to fix",
            f"Team-style ratings, Liverpool minus the top-four average, Premier League {latest}. "
            "Style data starts in 2010/11.",
        )
        charts.show(charts.gap_bar(ratings, "Rating", "Gap"))

    # Q3
    positions = pd.DataFrame(
        {"Group": GROUPS, "Gap": [round(g * FACTOR[latest], 2) for g in [-0.83, -2.16, -0.53]]}
    )
    widest = positions.loc[positions["Gap"].idxmin()]
    charts.headline(
        f"{widest['Group']} is the widest rating gap to the top four "
        f"({charts.fmt(widest['Gap'], 'number')})",
        f"Average rating of starters, Liverpool minus the top-four benchmark, {latest}.",
    )
    charts.show(charts.gap_bar(positions, "Group", "Gap"))


# ---------------------------------------------------------------- Screen 2
STYLE_CLASSES = pd.DataFrame(
    [
        ("Build-up speed", "Fast", 1.480, 90),
        ("Build-up speed", "Balanced", 1.350, 440),
        ("Build-up speed", "Slow", 1.220, 56),
        ("Build-up passing", "Short", 1.542, 60),
        ("Build-up passing", "Mixed", 1.365, 489),
        ("Build-up passing", "Long", 1.208, 37),
        ("Chance creation: passing", "Risky", 1.300, 28),
        ("Chance creation: passing", "Normal", 1.380, 470),
        ("Chance creation: passing", "Safe", 1.360, 88),
        ("Chance creation: shooting", "Lots", 1.578, 95),
        ("Chance creation: shooting", "Normal", 1.331, 482),
        ("Chance creation: shooting", "Little", 1.100, 9),
        ("Defensive pressure", "High", 1.450, 52),
        ("Defensive pressure", "Medium", 1.350, 498),
        ("Defensive pressure", "Deep", 1.200, 36),
        ("Defensive aggression", "Double", 1.400, 49),
        ("Defensive aggression", "Press", 1.380, 455),
        ("Defensive aggression", "Contain", 1.310, 82),
    ],
    columns=["Style", "Class", "Points per match", "Team-seasons"],
)
LIVERPOOL_CLASS = {
    "Build-up speed": "Fast",
    "Build-up passing": "Short",
    "Chance creation: passing": "Normal",
    "Chance creation: shooting": "Normal",
    "Defensive pressure": "Medium",
    "Defensive aggression": "Press",
}


def screen_2() -> None:
    mockup_warning()
    first, last = season_slider(SEASONS[2:])
    st.caption("Screen 2 · Styles of play")

    classes = STYLE_CLASSES.copy()
    classes["Note"] = classes["Team-seasons"].map(lambda n: "too few teams" if n < 10 else "")
    usable = classes[classes["Team-seasons"] >= 10]
    rows = []
    for style, liverpool_class in LIVERPOOL_CLASS.items():
        group = usable[usable["Style"] == style]
        best = group.loc[group["Points per match"].idxmax()]
        mine = group[group["Class"] == liverpool_class].iloc[0]
        rows.append(
            {
                "Style": style,
                "Liverpool's class": liverpool_class,
                "Best class": best["Class"],
                "Gap (points per match)": best["Points per match"] - mine["Points per match"],
            }
        )
    liverpool_vs_best = pd.DataFrame(rows)
    in_best = int((liverpool_vs_best["Gap (points per match)"] == 0).sum())
    biggest = liverpool_vs_best.loc[liverpool_vs_best["Gap (points per match)"].idxmax()]

    edges = pd.DataFrame(
        {
            "Rating": [
                "Defensive pressure", "Chance creation: shooting", "Chance creation: passing",
                "Defensive aggression", "Build-up speed", "Chance creation: crossing",
                "Defensive team width", "Build-up passing",
            ],
            "Gap": [3.80, 2.58, 1.50, 1.20, 0.90, 0.40, -0.60, -4.47],
        }
    )
    top_edge = edges.loc[edges["Gap"].idxmax()]
    passing = classes[classes["Style"] == "Build-up passing"]
    short = passing.loc[passing["Points per match"].idxmax()]
    longest = passing.loc[passing["Points per match"].idxmin()]

    st.title(
        f"Top-four teams lead on {top_edge['Rating'].lower()}, and "
        f"{short['Class'].lower()} build-up passing earns the most points per match."
    )
    charts.kpi_row(
        [
            {
                "label": f"Top-four edge: {top_edge['Rating']}",
                "value": 56.9,
                "kind": "number",
                "delta": top_edge["Gap"],
                "versus": "vs the rest",
            },
            {"label": "Best-class styles (of 6)", "value": in_best, "kind": "count"},
            {
                "label": f"Class gap: {biggest['Style']}",
                "value": biggest["Gap (points per match)"],
                "kind": "ratio",
            },
        ]
    )

    # Q4
    charts.headline(
        f"Top-four teams lead on {top_edge['Rating'].lower()}: {charts.fmt(top_edge['Gap'], 'number')} "
        "rating points over the rest",
        f"Style ratings, average of top-four teams minus all other teams, big five leagues, {first} to {last}.",
    )
    charts.show(charts.gap_bar(edges, "Rating", "Gap", shortfall_first=False, negative_color=charts.NEUTRAL))

    # Q5
    charts.headline(
        f"{short['Class']} build-up earns {charts.fmt(short['Points per match'], 'ratio')} points a match "
        f"against {charts.fmt(longest['Points per match'], 'ratio')} for {longest['Class']}",
        f"Points per match by style class, big five leagues, {first} to {last}. "
        "Classes with fewer than 10 team-seasons are marked.",
    )
    st.dataframe(
        classes,
        hide_index=True,
        width="stretch",
        column_config={"Points per match": st.column_config.NumberColumn(format="%.3f")},
    )

    # Q6
    charts.headline(
        f"Liverpool are in the best class on {in_best} of 6 styles; "
        f"{biggest['Style'].lower()} is the furthest away",
        "Liverpool's class from the latest record before the 2015/16 season, against the best-performing class.",
    )
    st.dataframe(
        liverpool_vs_best,
        hide_index=True,
        width="stretch",
        column_config={"Gap (points per match)": st.column_config.NumberColumn(format="%.3f")},
    )


# ---------------------------------------------------------------- Screen 3
SLOPE = {"Forward": 0.0671, "Midfielder": 0.0799, "Defender": 0.0831}
CORRELATION = {"Forward": 0.706, "Midfielder": 0.754, "Defender": 0.741}
BENCHMARK = {"Forward": 81.07, "Midfielder": 79.30, "Defender": 77.97}
LIVERPOOL_RATING = {"Forward": 80.24, "Midfielder": 77.14, "Defender": 77.44}
SKILL_GAPS = {
    "Forward": {"Finishing": 6.89, "Shot power": 5.03, "Positioning": 4.20, "Ball control": 3.80, "Dribbling": 2.90},
    "Midfielder": {"Vision": 7.15, "Short passing": 5.10, "Long passing": 4.40, "Ball control": 4.00, "Stamina": 3.63},
    "Defender": {"Interceptions": 6.40, "Standing tackle": 5.20, "Marking": 4.80, "Heading accuracy": 3.10, "Strength": 2.34},
}


def screen_3() -> None:
    mockup_warning()
    group = st.sidebar.radio("Position group", GROUPS)
    first, last = season_slider(SEASONS)
    st.caption("Screen 3 · Players that win")

    skills = pd.DataFrame(
        {"Skill": list(SKILL_GAPS[group]), "Gap": list(SKILL_GAPS[group].values())}
    )
    top_skill = skills.loc[skills["Gap"].idxmax()]
    slopes = pd.DataFrame({"Group": GROUPS, "Points per match": [SLOPE[g] for g in GROUPS]})
    best_group = slopes.loc[slopes["Points per match"].idxmax()]

    st.title(
        f"Higher-rated players win more: a {best_group['Group'].lower()} rating point is worth the most, "
        "and top-four teams field higher-rated players in every group."
    )
    charts.kpi_row(
        [
            {
                "label": f"Liverpool {group.lower()} rating",
                "value": LIVERPOOL_RATING[group],
                "kind": "number",
                "delta": LIVERPOOL_RATING[group] - BENCHMARK[group],
                "versus": "vs top four",
            },
            {"label": "Correlation with points", "value": CORRELATION[group], "kind": "number"},
            {
                "label": f"Top skill gap: {top_skill['Skill']}",
                "value": top_skill["Gap"],
                "kind": "number",
            },
        ]
    )

    # Q7
    charts.headline(
        f"Each rating point is worth {charts.fmt(best_group['Points per match'], 'ratio')} points a match "
        f"for {best_group['Group'].lower()}s, the most of any group",
        "Rise in team points per match for one more point of average rating, "
        "big five leagues, 784 team-seasons, 2008/09 to 2015/16.",
    )
    charts.show(charts.ranked_bar(slopes, "Group", "Points per match", kind="ratio"))

    # Q8
    charts.headline(
        f"Top-four {group.lower()}s lead most on {top_skill['Skill'].lower()}: +{charts.fmt(top_skill['Gap'], 'number')}",
        f"Key skills of starters, top-four teams minus the rest, big five leagues, {first} to {last}.",
    )
    charts.show(charts.ranked_bar(skills, "Skill", "Gap", kind="number"))

    # Q9
    benchmark = pd.DataFrame(
        {
            "Position group": GROUPS,
            "Top-four benchmark": [BENCHMARK[g] for g in GROUPS],
            "Liverpool 2015/16": [LIVERPOOL_RATING[g] for g in GROUPS],
        }
    )
    benchmark["Gap"] = benchmark["Liverpool 2015/16"] - benchmark["Top-four benchmark"]
    charts.headline(
        f"A top-four team fields {charts.fmt(BENCHMARK[group], 'number')} at {group.lower()}; "
        f"Liverpool fielded {charts.fmt(LIVERPOOL_RATING[group], 'number')}",
        "Average rating of starters by position group, big five leagues, all seasons.",
    )
    st.dataframe(benchmark, hide_index=True, width="stretch")

    # Q10
    ageing = pd.DataFrame(
        {"Measure": ["Average age", "Average potential"], "Top four": [27.0, 83.0], "The rest": [27.1, 77.5]}
    )
    charts.headline(
        "Top-four starters are no younger than the rest, but have higher potential",
        "Average age and potential of starters, big five leagues, all seasons.",
    )
    st.dataframe(ageing, hide_index=True, width="stretch")


# ---------------------------------------------------------------- Screen 4
PLAYERS = pd.DataFrame(
    [
        ("Forward", "Neymar", "FC Barcelona", 90, 24.4, 94, 89.2),
        ("Forward", "Example forward 2", "Example club", 84, 25.1, 86, 82.0),
        ("Forward", "Example forward 3", "Example club", 82, 27.5, 83, 80.5),
        ("Forward", "Example forward 4", "Example club", 80, 21.0, 89, 78.0),
        ("Midfielder", "Paul Pogba", "Juventus", 86, 23.3, 91, 86.7),
        ("Midfielder", "Example midfielder 2", "Example club", 83, 25.8, 85, 81.4),
        ("Midfielder", "Example midfielder 3", "Example club", 81, 28.0, 82, 79.9),
        ("Midfielder", "Example midfielder 4", "Example club", 79, 21.5, 88, 77.2),
        ("Defender", "Aymeric Laporte", "Athletic Club de Bilbao", 83, 22.1, 87, 85.4),
        ("Defender", "Example defender 2", "Example club", 82, 25.0, 84, 80.8),
        ("Defender", "Example defender 3", "Example club", 80, 29.0, 81, 78.6),
        ("Defender", "Example defender 4", "Example club", 78, 20.5, 86, 76.1),
    ],
    columns=["Group", "Player", "Club", "Rating", "Age", "Potential", "Fit score"],
)
PASS_ON = pd.DataFrame(
    [
        ("Forward", "Example forward A", "Example club", 83, "Rating fell by 1 or more points"),
        ("Forward", "Example forward B", "Example club", 82, "Fit score in the bottom third of his group"),
        ("Midfielder", "Example midfielder A", "Example club", 81, "Rating fell by 1 or more points"),
        ("Midfielder", "Example midfielder B", "Example club", 80, "Rating fell by 1 or more points; fit score in the bottom third"),
        ("Midfielder", "Example midfielder C", "Example club", 80, "Fit score in the bottom third of his group"),
        ("Defender", "Example defender A", "Example club", 80, "Fit score in the bottom third of his group"),
        ("Defender", "Example defender B", "Example club", 79, "Rating fell by 1 or more points"),
    ],
    columns=["Group", "Player", "Club", "Rating", "Reason"],
)


def screen_4() -> None:
    mockup_warning()
    group = st.sidebar.radio("Position group", GROUPS)
    max_age = st.sidebar.slider("Maximum age", 20, 35, 26)
    min_potential = st.sidebar.slider("Minimum potential", 60, 95, 80)
    st.sidebar.caption("The package comparison ignores these filters.")
    st.caption("Screen 4 · Who to sign, who to pass on")

    packages = pd.DataFrame(
        {
            "Package": ["Two midfielders", "A new back line", "One forward"],
            "Extra points per season": [3.28, 1.69, 1.06],
        }
    )
    gap_to_fourth = 6.0  # 2015/16: 4th place had about 66 points, Liverpool 60
    best = packages.loc[packages["Extra points per season"].idxmax()]
    st.title(
        f"{best['Package']} is the best use of the one signing: "
        f"about {charts.fmt(best['Extra points per season'], 'number')} extra points a season."
    )
    charts.kpi_row(
        [
            {
                "label": row["Package"],
                "value": row["Extra points per season"],
                "kind": "number",
                "delta": row["Extra points per season"] - gap_to_fourth,
                "versus": "vs the 6-point gap to 4th",
            }
            for _, row in packages.iterrows()
        ]
    )

    # Q11
    charts.headline(
        f"{best['Package']} add the most: +{charts.fmt(best['Extra points per season'], 'number')} points a season",
        "Estimated extra league points per season for Liverpool's 2015/16 squad, signing rated at the top-four benchmark. "
        "Liverpool finished 6 points behind 4th place.",
    )
    chart_col, notes_col = st.columns([2, 1])
    with chart_col:
        charts.show(charts.ranked_bar(packages, "Package", "Extra points per season", kind="number"))
    with notes_col:
        st.markdown(
            "**What this assumes**\n\n"
            "- The new player is rated at the top-four benchmark.\n"
            "- He replaces a starter of average quality for Liverpool in that group.\n"
            "- More rating means more points in a straight line."
        )

    # Q12
    shortlist = PLAYERS[
        (PLAYERS["Group"] == group) & (PLAYERS["Age"] <= max_age) & (PLAYERS["Potential"] >= min_potential)
    ].sort_values("Fit score", ascending=False)
    charts.headline(
        (
            f"Top {group.lower()} target: {shortlist.iloc[0]['Player']}, fit {charts.fmt(shortlist.iloc[0]['Fit score'], 'number')}"
            if len(shortlist)
            else f"No {group.lower()} fits these filters"
        ),
        f"Fit score ranks players on the group's five key skills. Age up to {max_age}, potential {min_potential} or more. "
        "Quality and fit only; the database has no fees or wages.",
    )
    if shortlist.empty:
        charts.nothing_to_show("these filters")
    else:
        table = shortlist.drop(columns="Group").reset_index(drop=True)
        table.insert(0, "Rank", range(1, len(table) + 1))
        st.dataframe(
            table,
            hide_index=True,
            width="stretch",
            column_config={
                "Age": st.column_config.NumberColumn(format="%.1f"),
                "Fit score": st.column_config.NumberColumn(format="%.1f"),
            },
        )

    # Q13
    passing = PASS_ON[PASS_ON["Group"] == group].drop(columns="Group")
    charts.headline(
        f"{len(passing)} {group.lower()}s to pass on",
        "Rated at or above the group's top-four benchmark, but the rating fell by 1 or more points in a year, "
        "or the fit score is in the bottom third of his group.",
    )
    if passing.empty:
        charts.nothing_to_show(f"{group.lower()}s")
    else:
        st.dataframe(passing, hide_index=True, width="stretch")


# ---------------------------------------------------------------- Navigation
SCREENS = {
    "1 · Where we fall short": screen_1,
    "2 · Styles of play": screen_2,
    "3 · Players that win": screen_3,
    "4 · Who to sign": screen_4,
}
st.sidebar.title("Liverpool 2016: who to sign")
choice = st.sidebar.radio("Screen", list(SCREENS))
st.sidebar.divider()
SCREENS[choice]()
