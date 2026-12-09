"""Liverpool signing dashboard. Run with: streamlit run streamlit_app.py."""

from pathlib import Path

import streamlit as st

from dashboard import charts, db, letter, metrics, presentation, theme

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


st.sidebar.caption("End-of-season review | 2015/16")
screen = st.sidebar.radio(
    "View",
    [
        "Cover page",
        "The call",
        "Squad performance",
        "Styles of play",
        "Players that win",
        "Who to sign",
    ],
    key="screen",
)


def go_to(name: str) -> None:
    st.session_state["screen"] = name


def db_error() -> None:
    """The note shown, in place of a crash, when the database password is missing."""
    with theme.box("red"):
        st.error("Database setup is incomplete. Fill in `.streamlit/secrets.toml` with the course password, then reload.")
    st.stop()


def show_call_banner():
    """The call's title banner (shared by the cover and The call). Returns what the page needs."""
    try:
        packages = load_package_value()
        table = load_table()
    except Exception:
        db_error()

    best = packages.iloc[0]
    league = table[(table["league_id"] == 1729) & (table["season"] == "2015/2016")]
    liverpool = league[league["team_api_id"] == 8650].iloc[0]
    gap = int(league[league["position"] == 4]["points"].iloc[0] - liverpool["points"])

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
    return packages, best, liverpool, gap


if screen == "Cover page":
    show_call_banner()
    letter.render()
    with theme.box("red"):
        st.subheader("Source database: pitchside")
    st.stop()

if screen == "The call":
    packages, best, liverpool, gap = show_call_banner()
    with theme.box("big"):
        charts.kpi_row([
            {"label": "League position, 2015/16", "value": int(liverpool["position"]), "kind": "count"},
            {"label": "Points short of 4th", "value": gap, "kind": "count"},
            {"label": "Extra points from the call", "value": float(best["extra_points"]), "kind": "number"},
        ])
    with theme.box("deep"):
        charts.headline(f"No option alone covers the {gap}-point gap", "Extra points a season, by option")
        charts.show(charts.options_against_gap(packages, gap, size=17))
    st.button("See the case for it", type="primary", on_click=go_to, args=("Who to sign",))
    st.stop()

if screen == "Squad performance":
    presentation.render({
        "table": load_table,
        "gaps": load_top_four_gap,
        "benchmark": load_top_four_benchmark,
        "packages": load_package_value,
        "shortlist": load_shortlist,
        "style_gap": load_style_gap_liverpool,
    })
    st.stop()

if screen == "Who to sign":
    signing_group = st.sidebar.radio(
        "Signing position",
        ["midfielder", "forward", "defender"],
        format_func=str.title,
    )
    max_age = st.sidebar.slider("Maximum age", min_value=18, max_value=40, value=26, step=1)
    min_potential = st.sidebar.slider("Minimum potential", min_value=60, max_value=99, value=80, step=1)

    try:
        packages = load_package_value()
        load_player_profile()
        shortlist_rows = load_shortlist(signing_group, max_age=float(max_age), min_potential=float(min_potential))
        pass_on_rows = load_pass_on(signing_group)
    except Exception:
        db_error()

    display, headline = charts.prepare_screen4_packages(packages)
    with theme.box("red"):
        st.title("Who to sign")
        charts.headline(headline)
        charts.kpi_row([
            {"label": row["package"], "value": float(row["extra_points"]), "kind": "number",
             "versus": "pts/season"}
            for _, row in display.iterrows()
        ])

    with theme.box("deep"):
        st.subheader("One-package choice")
        left, right = st.columns([5, 3])
        with left:
            fig = charts.ranked_bar(display, "package", "extra_points", kind="number", top=3)
            fig.update_layout(height=380, font={"size": 17})
            charts.show(fig)
        with right:
            st.markdown("#### Assumptions")
            items = "".join(f"<li>{a}</li>" for a in charts.package_assumptions())
            st.markdown(
                f'<ul style="font-size:1.45rem;line-height:1.5;font-weight:700;padding-left:1.3rem">{items}</ul>',
                unsafe_allow_html=True,
            )

    if shortlist_rows.empty:  # AC-22: a note, not an error, when the filters leave no players
        with theme.box("deep"):
            charts.nothing_to_show("this age and potential")
        st.stop()

    shortlist_display, shortlist_headline = charts.prepare_screen4_shortlist(shortlist_rows, signing_group)
    with theme.box("deep"):
        st.subheader(shortlist_headline)
        st.dataframe(
            shortlist_display[["player_name", "club", "rating", "age", "potential", "fit_score"]]
            .rename(columns={"player_name": "Player", "club": "Club", "rating": "Rating",
                             "age": "Age", "potential": "Potential", "fit_score": "Fit score"}),
            width="stretch",
            hide_index=True,
            column_config={"Age": st.column_config.NumberColumn(format="%.1f")},
        )

    pass_on_for_view = pass_on_rows.copy()
    pass_on_for_view["position_group"] = signing_group
    pass_on_display, pass_on_headline = charts.prepare_screen4_pass_on(pass_on_for_view)
    pass_on_display = charts.format_pass_on_reasons(pass_on_display)
    with theme.box("deep"):
        st.subheader(pass_on_headline)
        st.dataframe(
            pass_on_display[["player_name", "club", "rating", "reason"]]
            .rename(columns={"player_name": "Player", "club": "Club", "rating": "Rating", "reason": "Reason"}),
            width="stretch",
            hide_index=True,
        )
    st.stop()

if screen == "Players that win":
    selected_group = st.sidebar.radio(
        "Position group",
        ["forward", "midfielder", "defender"],
        format_func=str.title,
        horizontal=False,
    )

    try:
        slopes = load_rating_points_slope()
        skill_gaps = load_attribute_gap()
        benchmarks = load_top_four_benchmark()
        age_potential = load_age_potential()
        table = load_table()
    except Exception:
        db_error()

    slope_display, slope_headline = charts.prepare_screen3_slopes(slopes)
    selected = skill_gaps[skill_gaps.position_group == selected_group]
    biggest_skill = selected.nlargest(1, "gap").iloc[0]
    chosen_slopes = slopes.set_index("position_group")
    top_four_rating = benchmarks.set_index("position_group").loc[selected_group, "benchmark"]
    with theme.box("red"):
        st.title("Players that win")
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

    with theme.box("deep"):
        st.subheader("Rating points and team success")
        st.markdown(f"**{slope_headline}**")
        charts.show(charts.ranked_bar(slope_display, "label", "slope", kind="ratio", top=3))

    skill_display, skill_headline = charts.prepare_screen3_skill_gaps(skill_gaps, selected_group)
    with theme.box("deep"):
        st.subheader(skill_headline)
        charts.show(charts.ranked_bar(skill_display, "label", "gap", kind="number", top=5))

    benchmark_display, benchmark_headline = charts.prepare_screen3_benchmarks(benchmarks)
    with theme.box("deep"):
        st.subheader(benchmark_headline)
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
    with theme.box("deep"):
        st.subheader(age_headline)
        st.dataframe(age_display, width="stretch")
    st.stop()

if screen == "Styles of play":
    try:
        league_gap = load_style_gap_league()
        classes = load_style_class_results()
        lfc_classes = load_style_class_liverpool()
    except Exception:
        db_error()

    display, headline = charts.prepare_style_edges(league_gap)
    biggest = league_gap.nlargest(1, "gap").iloc[0]
    with theme.box("red"):
        st.title("Styles of play")
        charts.headline(headline)
        charts.kpi_row([{
            "label": "Biggest top-four style edge",
            "value": float(biggest["gap"]),
            "kind": "number",
            "delta": float(biggest["gap"]),
            "versus": "vs the rest",
        }])

    with theme.box("deep"):
        st.subheader("Top-four teams compared with the rest")
        charts.show(charts.gap_bar(
            display.reset_index(),
            "label",
            "gap",
            kind="number",
            shortfall_first=False,
        ))

    class_table, lfc_table, class_headline = charts.prepare_screen2_style_classes(classes, lfc_classes)
    shown_classes = class_table[["style_label", "class", "points_per_match", "display_value"]].rename(
        columns={"style_label": "Style", "class": "Class", "points_per_match": "Points per match",
                 "display_value": "Team-seasons"})
    with theme.box("deep"):
        st.subheader(class_headline)
        st.dataframe(shown_classes, width="stretch", hide_index=True)

    with theme.box("deep"):
        st.subheader("Liverpool's classes")
        st.dataframe(
            lfc_table[["style_label", "class", "best_class", "gap"]]
            .rename(columns={"style_label": "Style", "class": "Liverpool class", "best_class": "Best class", "gap": "Gap"}),
            width="stretch",
            hide_index=True,
        )
    st.caption("Style ratings cover 2010/11 onward; the data before that was incomplete.")
    st.stop()
