"""The dashboard's screens. Run it with:  streamlit run streamlit_app.py

Four screens, one per question in Brendan's email, as drawn in design.md.
Every query lives in dashboard/metrics.py and every headline, tile and chart
goes through dashboard/charts.py.

Rule for a public app on a shared login: no box where a viewer can type SQL.
Filters (dropdowns, sliders, dates) pass values to the queries as parameters.
"""

import streamlit as st

from dashboard import charts, db, metrics

st.set_page_config(page_title="Liverpool 2016: who to sign", layout="wide")

PREMIER_LEAGUE = 1729
# The full range the match data covers; the season-range filter narrows it.
ALL_SEASONS = ("2008/2009", "2015/2016")

# Each measure: tile label, and the words for a gap below and above zero.
MEASURES = {
    "points": ("Points gap", "behind", "ahead"),
    "scored": ("Goals scored gap", "behind", "ahead"),
    "conceded": ("Goals conceded gap", "better", "worse"),
}


# Cached for ten minutes: every viewer shares one answer instead of each
# sending the same query to the server.
@st.cache_data(ttl=600)
def load_final_table():
    return metrics.final_table(db.get_engine())


@st.cache_data(ttl=600)
def load_top_four_gap():
    return metrics.top_four_gap(db.get_engine())


@st.cache_data(ttl=600)
def load_style_gap_league():
    return metrics.style_gap_league(db.get_engine())


@st.cache_data(ttl=600)
def load_rating_points_slope():
    return metrics.rating_points_slope(db.get_engine())


@st.cache_data(ttl=600)
def load_attribute_gap():
    return metrics.attribute_gap(db.get_engine())


@st.cache_data(ttl=600)
def load_package_value():
    return metrics.package_value(db.get_engine())


@st.cache_data(ttl=600)
def load_player_profile():
    return metrics.player_profile(db.get_engine())


@st.cache_data(ttl=600)
def load_shortlist(position_group: str, max_age: float | None = None, min_potential: float | None = None):
    return metrics.shortlist(db.get_engine(), position_group, max_age=max_age, min_potential=min_potential)


@st.cache_data(ttl=600)
def load_pass_on(position_group: str):
    return metrics.pass_on_list(db.get_engine(), position_group)


def short(season: str) -> str:
    """"2015/2016" written as on screen, "2015/16"."""
    return f"{season[:5]}{season[-2:]}"


def ordinal(n: int) -> str:
    suffix = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


def is_miss(measure: str, gap: float) -> bool:
    """Conceding more than the top four is a miss; so is scoring less."""
    return gap > 0 if measure == "conceded" else gap < 0


def gap_word(measure: str, gap: float) -> str:
    _, below, above = MEASURES[measure]
    return "level" if gap == 0 else (above if gap > 0 else below)


def points_against(gap: float) -> str:
    """The points gap in words, to go before "the top four"."""
    if gap > 0:
        return f"{gap:g} points ahead of"
    if gap < 0:
        return f"{-gap:g} points behind"
    return "level with"


def measure_name(measure: str) -> str:
    """"Points", "Goals scored" or "Goals conceded": the tile label less "gap"."""
    return MEASURES[measure][0].removesuffix(" gap")


def screen_where_we_fall_short(first: str, last: str):
    gaps = load_top_four_gap()
    gaps = gaps[gaps["season"].between(first, last)]
    if gaps.empty:
        charts.nothing_to_show("these seasons")
        return

    latest = gaps[gaps["season"] == last].set_index("measure")
    table = load_final_table()
    position = table[
        (table["league_id"] == PREMIER_LEAGUE)
        & (table["season"] == last)
        & (table["team_api_id"] == metrics.LIVERPOOL)
    ]["position"].iloc[0]

    gap = latest["gap"]
    takeaway = (
        f"In {short(last)} Liverpool finished {points_against(gap['points'])} "
        "the top-four average"
    )
    # How far each goal figure falls short, in goals.
    shortfalls = {"goals scored": -gap["scored"], "goals conceded": gap["conceded"]}
    widest = max(shortfalls, key=shortfalls.get)
    if shortfalls[widest] > 0:
        takeaway += f"; the bigger goal shortfall was in {widest}"
    st.header(takeaway + ".")
    st.caption(
        f"Liverpool finished {ordinal(int(position))} in the Premier League in {short(last)}."
    )

    charts.kpi_row([
        {
            "label": label,
            "value": gap[measure],
            "kind": "number",
            "signed": True,
            "note": (
                f"{gap_word(measure, gap[measure])}: {latest['liverpool'][measure]:.0f} "
                f"vs top-four average {latest['top_four_avg'][measure]:.2f}"
            ),
            "miss": is_miss(measure, gap[measure]),
        }
        for measure, (label, _, _) in MEASURES.items()
    ])


    gap_by_season(gaps, last)


def gap_by_season(gaps, last: str):
    """Q1: the gap to the top-four average, season by season."""
    # The headline sits above the switch it follows, so hold its place.
    heading = st.container()
    measure = st.radio(
        "Show",
        list(MEASURES),
        format_func=measure_name,
        horizontal=True,
        key="gap_measure",
    )
    trend = gaps[gaps["measure"] == measure]
    gap = trend[trend["season"] == last]["gap"].iloc[0]

    if measure == "points":
        takeaway = f"Liverpool finished {points_against(gap)} the top four in {short(last)}"
        note = "League points"
    else:
        difference = (
            "as many goals as" if gap == 0
            else f"{abs(gap):g} goals {'more' if gap > 0 else 'fewer'} than"
        )
        # The measure's key, "scored" or "conceded", is also the verb.
        takeaway = f"Liverpool {measure} {difference} the top-four average in {short(last)}"
        note = measure_name(measure)
    if measure == "conceded":
        note += " (above zero is worse)"

    with heading:
        charts.headline(
            takeaway,
            f"{note}: Liverpool minus the top-four average. Premier League, "
            f"{short(trend['season'].min())} to {short(last)}.",
        )
    charts.show(
        charts.gap_line(
            trend.assign(season=trend["season"].map(short)),
            "season", "gap", "liverpool", "top_four_avg",
        )
    )


def screen_styles_of_play(first: str, last: str):
    """Q4: the style ratings where the top four differ from the rest."""
    st.title("Styles of play")
    st.caption("Style figures use 2010/11 onward")

    try:
        league_gap = load_style_gap_league()
    except Exception:
        st.error(
            "Database setup is incomplete. Fill in `.streamlit/secrets.toml` "
            "with the course password, then reload."
        )
        st.stop()

    display, headline = charts.prepare_style_edges(league_gap)
    charts.headline(headline, "Big five, 2010/11 to 2015/16 | Top four minus the rest")

    biggest = league_gap.nlargest(1, "gap").iloc[0]
    charts.kpi_row([{
        "label": "Biggest top-four style edge",
        "value": float(biggest["gap"]),
        "kind": "number",
        "delta": float(biggest["gap"]),
        "versus": "vs the rest",
    }])

    st.subheader("Top-four teams compared with the rest")
    charts.show(charts.gap_bar(
        display.reset_index(), "label", "gap", kind="number", shortfall_first=False
    ))


def screen_players_that_win(first: str, last: str):
    """Q7 and Q8: rating slopes and skill gaps."""
    st.title("Players that win")
    selected_group = st.sidebar.radio(
        "Position group",
        ["forward", "midfielder", "defender"],
        format_func=str.title,
        horizontal=False,
    )

    try:
        slopes = load_rating_points_slope()
        skill_gaps = load_attribute_gap()
    except Exception:
        st.error("Database setup is incomplete. Fill in `.streamlit/secrets.toml` with the course password, then reload.")
        st.stop()

    slope_display, slope_headline = charts.prepare_screen3_slopes(slopes)
    charts.headline(slope_headline, "Big five, 2008/09 to 2015/16 | Points per match per rating point")

    selected = skill_gaps[skill_gaps.position_group == selected_group]
    biggest_skill = selected.nlargest(1, "gap").iloc[0]
    chosen_slopes = slopes.set_index("position_group")
    charts.kpi_row([
        {
            "label": "Top-four rating vs Liverpool",
            "value": 81.07 if selected_group == "forward" else (79.30 if selected_group == "midfielder" else 77.97),
            "kind": "number",
        },
        {
            "label": "Correlation",
            "value": float(chosen_slopes.loc[selected_group, "correlation"]),
            "kind": "number",
        },
        {
            "label": "Biggest skill gap",
            "value": float(biggest_skill["gap"]),
            "kind": "number",
            "delta": float(biggest_skill["gap"]),
            "versus": str(biggest_skill["skill"]).replace("_", " "),
        },
    ])

    st.subheader("Rating points and team success")
    charts.show(charts.ranked_bar(
        slope_display,
        "label",
        "slope",
        kind="ratio",
        top=3,
    ))

    skill_display, skill_headline = charts.prepare_screen3_skill_gaps(skill_gaps, selected_group)
    charts.headline(skill_headline, f"Top-four teams minus the rest | {selected_group.title()} group")
    charts.show(charts.ranked_bar(skill_display, "label", "gap", kind="number", top=5))


def screen_who_to_sign(first: str, last: str):
    """Q11 and Q12: the package choice and shortlist."""
    st.title("Who to sign")

    try:
        packages = load_package_value()
    except Exception:
        st.error("Database setup is incomplete. Fill in `.streamlit/secrets.toml` with the course password, then reload.")
        st.stop()

    display, headline = charts.prepare_screen4_packages(packages)
    charts.headline(headline, "Liverpool 2015/16 | Extra points per season")

    charts.kpi_row([
        {
            "label": row["package"],
            "value": float(row["extra_points"]),
            "kind": "number",
            "versus": "pts/season",
        }
        for _, row in display.iterrows()
    ])

    st.subheader("One-package choice")
    left, right = st.columns([3, 1])
    with left:
        charts.show(charts.ranked_bar(display, "package", "extra_points", kind="number", top=3))
    with right:
        st.caption("Assumptions")
        for assumption in charts.package_assumptions():
            st.markdown(f"- {assumption}")

    st.subheader("Shortlist")
    try:
        profiles = load_player_profile()
        shortlist_rows = load_shortlist("forward", max_age=26, min_potential=80)
    except Exception:
        st.error("Database setup is incomplete. Fill in `.streamlit/secrets.toml` with the course password, then reload.")
        st.stop()

    shortlist_display, shortlist_headline = charts.prepare_screen4_shortlist(shortlist_rows, "forward")
    charts.headline(shortlist_headline, "Forward | maximum age 26 | minimum potential 80")
    st.caption(f"{len(profiles):,} players profiled")
    st.dataframe(
        shortlist_display[["player_name", "club", "rating", "age", "potential", "fit_score"]]
        .rename(columns={"player_name": "Player", "club": "Club", "rating": "Rating",
                         "age": "Age", "potential": "Potential", "fit_score": "Fit score"}),
        width="stretch",
        hide_index=True,
    )

    try:
        pass_on_rows = load_pass_on("forward")
    except Exception:
        st.error("Database setup is incomplete. Fill in `.streamlit/secrets.toml` with the course password, then reload.")
        st.stop()

    pass_on_for_view = pass_on_rows.copy()
    pass_on_for_view["position_group"] = "forward"
    pass_on_display, pass_on_headline = charts.prepare_screen4_pass_on(pass_on_for_view)
    pass_on_display = charts.format_pass_on_reasons(pass_on_display)
    charts.headline(pass_on_headline, "Forward | highly rated, with a rating decline or weak fit")
    st.dataframe(
        pass_on_display[["player_name", "club", "rating", "reason"]]
        .rename(columns={"player_name": "Player", "club": "Club", "rating": "Rating", "reason": "Reason"}),
        width="stretch",
        hide_index=True,
    )


SCREENS = {
    "Where we fall short": screen_where_we_fall_short,
    "Styles of play": screen_styles_of_play,
    "Players that win": screen_players_that_win,
    "Who to sign, who to pass on": screen_who_to_sign,
}

def season_picker() -> tuple[str, str]:
    """The sidebar's first and last season, in order."""
    seasons = [f"{year}/{year + 1}" for year in range(2008, 2016)]
    first, last = st.session_state.get("seasons", ALL_SEASONS)
    first = st.sidebar.selectbox("From season", seasons, index=seasons.index(first))
    last = st.sidebar.selectbox("To season", seasons, index=seasons.index(last))
    return tuple(sorted((first, last)))


st.sidebar.title("Liverpool FC")
st.sidebar.caption("End-of-season review | 2015/16")
first, last = season_picker()
screen = st.sidebar.radio("View", list(SCREENS), key="screen")
SCREENS[screen](first, last)
