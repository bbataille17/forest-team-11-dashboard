"""Liverpool signing dashboard. Run with: streamlit run streamlit_app.py."""

from pathlib import Path

import streamlit as st

from dashboard import charts, db, metrics, presentation, theme

st.set_page_config(page_title="Liverpool signing dashboard", layout="wide")
theme.apply()


@st.cache_data(ttl=600)
def load_table():
    return metrics.final_table(db.get_engine())


@st.cache_data(ttl=600)
def load_top_four_gap():
    return metrics.top_four_gap(db.get_engine())


@st.cache_data(ttl=600)
def load_style_gap_league():
    return metrics.style_gap_league(db.get_engine())


@st.cache_data(ttl=600)
def load_style_class_results():
    return metrics.style_class_results(db.get_engine())


@st.cache_data(ttl=600)
def load_style_class_liverpool():
    return metrics.style_class_liverpool(db.get_engine())


@st.cache_data(ttl=600)
def load_rating_points_slope():
    return metrics.rating_points_slope(db.get_engine())


@st.cache_data(ttl=600)
def load_attribute_gap():
    return metrics.attribute_gap(db.get_engine())


@st.cache_data(ttl=600)
def load_top_four_benchmark():
    return metrics.top_four_benchmark(db.get_engine())


@st.cache_data(ttl=600)
def load_age_potential():
    return metrics.age_potential(db.get_engine())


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


@st.cache_data(ttl=600)
def load_style_gap_liverpool():
    return metrics.style_gap_liverpool(db.get_engine(), season_from="2015/2016", season_to="2015/2016")


@st.cache_data(ttl=600)
def load_top_four_benchmark():
    return metrics.top_four_benchmark(db.get_engine())


PREMIER_LEAGUE = 1729
# Each measure: tile label, and the words for a gap below and above zero.
MEASURES = {
    "points": ("Points gap", "behind", "ahead"),
    "scored": ("Goals scored gap", "behind", "ahead"),
    "conceded": ("Goals conceded gap", "better", "worse"),
}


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


seasons = [f"{year}/{year + 1}" for year in range(2008, 2016)]

st.sidebar.caption("End-of-season review | 2015/16")
screen = st.sidebar.radio(
    "View",
    [
        "The call",
        "Presentation",
        "Where we fall short",
        "Styles of play",
        "Players that win",
        "Who to sign",
    ],
    key="screen",
)


def go_to(name: str) -> None:
    st.session_state["screen"] = name


if screen == "The call":
    try:
        packages = load_package_value()
        table = load_table()
    except Exception:
        st.error("Database setup is incomplete. Fill in `.streamlit/secrets.toml` with the course password, then reload.")
        st.stop()

    best = packages.iloc[0]
    league = table[(table["league_id"] == PREMIER_LEAGUE) & (table["season"] == "2015/2016")]
    liverpool = league[league["team_api_id"] == 8650].iloc[0]
    gap = int(league[league["position"] == 4]["points"].iloc[0] - liverpool["points"])

    st.caption("Database: pitchside | Liverpool FC, summer 2016")
    # "Squad value" here means extra league points a season, as the one-package model estimates it.
    names = {"Two midfielders": ("Two new midfielders", "add"), "One forward": ("A new forward", "adds"),
             "A new back line": ("A new back line", "adds")}
    who, verb = names.get(best["package"], (best["package"], "add"))
    charts.call_banner(
        f"{who} {verb} the most squad value.",
        f"Squad value is extra league points a season, the most of the three options. "
        f"We finished {gap} points short of 4th, so this closes part of the gap, not all of it.",
        figure=f"+{best['extra_points']:.1f}",
    )
    charts.kpi_row([
        {"label": "League position, 2015/16", "value": int(liverpool["position"]), "kind": "count"},
        {"label": "Points short of 4th", "value": gap, "kind": "count"},
        {"label": "Extra points from the call", "value": float(best["extra_points"]), "kind": "number"},
    ])
    charts.headline(
        f"No option alone covers the {gap}-point gap",
        "Estimated extra points per season for each package, against Liverpool's points short of 4th in 2015/16.",
    )
    charts.show(charts.options_against_gap(packages, gap))
    st.button("See the case for it", type="primary", on_click=go_to, args=("Who to sign",))
    st.divider()
    st.subheader("The brief")
    st.markdown((Path(__file__).parent / "briefs" / "stakeholder-email.md").read_text(encoding="utf-8"))
    st.stop()

if screen == "Presentation":
    presentation.render({
        "table": load_table,
        "gaps": load_top_four_gap,
        "benchmark": load_top_four_benchmark,
        "packages": load_package_value,
        "shortlist": load_shortlist,
    })
    st.stop()

first_default, last_default = st.session_state.get("seasons", (seasons[0], seasons[-1]))
start = st.sidebar.selectbox("From season", seasons, index=seasons.index(first_default))
end = st.sidebar.selectbox("To season", seasons, index=seasons.index(last_default))
if seasons.index(start) > seasons.index(end):
    start, end = end, start

selected_seasons = charts.filter_seasons(seasons, start, end)
style_note = charts.style_range_note(start, end)

if screen == "Who to sign":
    st.title("Who to sign")
    signing_group = st.sidebar.radio(
        "Signing position",
        ["forward", "midfielder", "defender"],
        format_func=str.title,
    )
    max_age = st.sidebar.slider("Maximum age", min_value=18, max_value=40, value=26, step=1)
    min_potential = st.sidebar.slider("Minimum potential", min_value=60, max_value=99, value=80, step=1)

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
        shortlist_rows = load_shortlist(signing_group, max_age=float(max_age), min_potential=float(min_potential))
    except Exception:
        st.error("Database setup is incomplete. Fill in `.streamlit/secrets.toml` with the course password, then reload.")
        st.stop()

    shortlist_display, shortlist_headline = charts.prepare_screen4_shortlist(shortlist_rows, signing_group)
    charts.headline(shortlist_headline, f"{signing_group.title()} | maximum age {max_age} | minimum potential {min_potential}")
    st.caption(f"{len(profiles):,} players profiled")
    st.dataframe(
        shortlist_display[["player_name", "club", "rating", "age", "potential", "fit_score"]]
        .rename(columns={"player_name": "Player", "club": "Club", "rating": "Rating",
                         "age": "Age", "potential": "Potential", "fit_score": "Fit score"}),
        width="stretch",
        hide_index=True,
        column_config={"Age": st.column_config.NumberColumn(format="%.1f")},
    )

    try:
        pass_on_rows = load_pass_on(signing_group)
    except Exception:
        st.error("Database setup is incomplete. Fill in `.streamlit/secrets.toml` with the course password, then reload.")
        st.stop()

    pass_on_for_view = pass_on_rows.copy()
    pass_on_for_view["position_group"] = signing_group
    pass_on_display, pass_on_headline = charts.prepare_screen4_pass_on(pass_on_for_view)
    pass_on_display = charts.format_pass_on_reasons(pass_on_display)
    charts.headline(pass_on_headline, f"{signing_group.title()} | highly rated, with a rating decline or weak fit")
    st.dataframe(
        pass_on_display[["player_name", "club", "rating", "reason"]]
        .rename(columns={"player_name": "Player", "club": "Club", "rating": "Rating", "reason": "Reason"}),
        width="stretch",
        hide_index=True,
    )
    st.stop()

if screen == "Players that win":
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
    top_four_rating = load_top_four_benchmark().set_index("position_group").loc[selected_group, "benchmark"]
    charts.kpi_row([
        {
            "label": "Top-four rating vs Liverpool",
            "value": float(top_four_rating),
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

    try:
        benchmarks = load_top_four_benchmark()
        age_potential = load_age_potential()
        table = load_table()
    except Exception:
        st.error("Database setup is incomplete. Fill in `.streamlit/secrets.toml` with the course password, then reload.")
        st.stop()

    benchmark_display, benchmark_headline = charts.prepare_screen3_benchmarks(benchmarks)
    charts.headline(benchmark_headline, "Big five, 2008/09 to 2015/16 | Top-four benchmark")
    st.dataframe(
        benchmark_display[["position_group", "Top-four benchmark", "Liverpool"]]
        .rename(columns={"position_group": "Position"}),
        width="stretch",
        hide_index=True,
    )

    top_rows = age_potential.merge(
        table.query("position <= 4")[["league_id", "season", "team_api_id"]].assign(top_four=True),
        on=["league_id", "season", "team_api_id"],
        how="left",
    )
    top_rows["top_four"] = top_rows["top_four"].fillna(False).astype(bool)
    split = top_rows.groupby("top_four")[["age", "potential"]].mean()
    top_four = split.loc[True].to_dict() if True in split.index else {"age": 27.0, "potential": 83.0}
    rest = split.loc[False].to_dict() if False in split.index else {"age": 27.1, "potential": 77.5}
    age_display, age_headline = charts.prepare_screen3_age_potential(top_four, rest)
    charts.headline(age_headline, "Big five, all seasons | Starter age and potential")
    st.dataframe(age_display, width="stretch")
    st.stop()

if screen == "Styles of play":
    st.title("Styles of play")
    if style_note:
        st.caption(style_note)

    try:
        league_gap = load_style_gap_league()
    except Exception:
        st.error("Database setup is incomplete. Fill in `.streamlit/secrets.toml` with the course password, then reload.")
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
    bar_data = display.reset_index()
    charts.show(charts.gap_bar(
        bar_data,
        "label",
        "gap",
        kind="number",
        shortfall_first=False,
    ))

    try:
        classes = load_style_class_results()
        lfc_classes = load_style_class_liverpool()
    except Exception:
        st.error("Database setup is incomplete. Fill in `.streamlit/secrets.toml` with the course password, then reload.")
        st.stop()

    class_table, lfc_table, class_headline = charts.prepare_screen2_style_classes(classes, lfc_classes)
    charts.headline(class_headline, "Big five, 2010/11 to 2015/16 | Points per match")

    st.subheader("Style classes")
    shown_classes = class_table[["style_label", "class", "points_per_match", "team_seasons", "display_value"]].copy()
    shown_classes["team_seasons"] = shown_classes["display_value"]
    shown_classes = shown_classes[["style_label", "class", "points_per_match", "team_seasons"]]
    shown_classes = shown_classes.rename(columns={"style_label": "Style", "class": "Class", "points_per_match": "Points per match", "team_seasons": "Team-seasons"})
    st.dataframe(shown_classes, width="stretch", hide_index=True)

    st.subheader("Liverpool's classes")
    st.dataframe(
        lfc_table[["style_label", "class", "best_class", "gap"]]
        .rename(columns={"style_label": "Style", "class": "Liverpool class", "best_class": "Best class", "gap": "Gap"}),
        width="stretch",
        hide_index=True,
    )
    st.stop()

if screen != "Where we fall short":
    st.title(screen)
    st.info("This screen is planned for a later task.")
    st.stop()

# The design draws this note in the sidebar, leaving the takeaway first.
if style_note:
    st.sidebar.caption(style_note)

try:
    table = load_table()
except Exception:
    st.error("Database setup is incomplete. Fill in `.streamlit/secrets.toml` with the course password, then reload.")
    st.stop()

gaps = load_top_four_gap()
gaps = gaps[gaps["season"].between(start, end)]
latest = gaps[gaps["season"] == end].set_index("measure")
gap = latest["gap"]
position = table[
    (table["league_id"] == PREMIER_LEAGUE)
    & (table["season"] == end)
    & (table["team_api_id"] == metrics.LIVERPOOL)
]["position"].iloc[0]

takeaway = (
    f"In {short(end)} Liverpool finished {ordinal(int(position))}, "
    f"{points_against(gap['points'])} the top-four average"
)
# How far each goal figure falls short, in goals.
shortfalls = {"goals scored": -gap["scored"], "goals conceded": gap["conceded"]}
widest = max(shortfalls, key=shortfalls.get)
if shortfalls[widest] > 0:
    which = "bigger" if min(shortfalls.values()) > 0 else "only"
    takeaway += f"; the {which} goal shortfall was in {widest}"
st.header(takeaway + ".")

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

gap_by_season(gaps, end)

try:
    style_gaps = load_style_gap_liverpool()
    position_benchmark = load_top_four_benchmark()
except Exception:
    st.error("Database setup is incomplete. Fill in `.streamlit/secrets.toml` with the course password, then reload.")
    st.stop()

style_display, style_headline = charts.prepare_screen1_style_bars(style_gaps)
charts.headline(style_headline, "Premier League 2015/16 | Liverpool vs top-four average")
style_bar_data = style_display.reset_index()
charts.show(charts.gap_bar(style_bar_data, "label", "gap", kind="number", shortfall_first=True))

position_display, position_headline = charts.prepare_screen1_position_bars(position_benchmark)
charts.headline(position_headline, "Liverpool 2015/16 | Rating against the top-four benchmark")
position_bar_data = position_display
charts.show(charts.gap_bar(position_bar_data, "label", "gap", kind="number", shortfall_first=True))
