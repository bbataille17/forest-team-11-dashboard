"""The dashboard's screens. Run it with:  streamlit run streamlit_app.py

Four screens, one per question in Brendan's email, in his order. The sidebar
picks the screen and the season range; every query lives in
dashboard/metrics.py and every chart is drawn by dashboard/charts.py.

Rule for a public app on a shared login: no box where a viewer can type SQL.
Filters (dropdowns, sliders, dates) pass values to the queries as parameters.
"""

import pandas as pd
import streamlit as st

from dashboard import charts, db, metrics

st.set_page_config(page_title="Liverpool 2016: who to sign", layout="wide")

SCREENS = [
    "1 · Where we fall short",
    "2 · Styles of play",
    "3 · Players that win",
    "4 · Who to sign",
]
SEASONS = [f"{y}/{str(y + 1)[2:]}" for y in range(2008, 2016)]   # "2008/09" ... "2015/16"
MEASURES = {   # screen label: (measure in top_four_gap, tile label, worse when)
    "Points": ("points", "Points", "below"),
    "Goals scored": ("scored", "Goals scored", "below"),
    "Goals conceded": ("conceded", "Goals conceded", "above"),
}


def db_season(season: str) -> str:
    """The database writes 2015/16 as 2015/2016."""
    return f"{season[:4]}/{int(season[:4]) + 1}"


def ordinal(n: int) -> str:
    if 10 <= n % 100 <= 20:
        return f"{n}th"
    return f"{n}{ {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th') }"


# Cached for ten minutes: every viewer shares one answer instead of each
# sending the same query to the server.
@st.cache_data(ttl=600)
def load_top_four_gap() -> pd.DataFrame:
    return metrics.top_four_gap(db.get_engine())


@st.cache_data(ttl=600)
def load_liverpool_positions() -> pd.DataFrame:
    table = metrics.final_table(db.get_engine())
    return table[(table["team_api_id"] == metrics.LIVERPOOL) & (table["league_id"] == 1729)][
        ["season", "position"]
    ]


def signed(value: float) -> str:
    return f"{'+' if value >= 0 else '-'}{abs(value):.2f}"


def is_worse(gap: float, worse_when: str) -> bool:
    return gap < 0 if worse_when == "below" else gap > 0


def screen_1(first: str, last: str) -> None:
    gaps = load_top_four_gap()
    positions = load_liverpool_positions()
    gaps = gaps.assign(label=[f"{s[:4]}/{s[7:]}" for s in gaps["season"]])
    in_range = gaps[gaps["label"].between(first, last)]
    if in_range.empty:
        charts.nothing_to_show("this season range")
        return

    # Tiles and takeaway describe the latest season in the range.
    latest = in_range[in_range["label"] == last]
    by_measure = {m: latest[latest["measure"] == key].iloc[0] for m, (key, _, _) in MEASURES.items()}
    place = int(positions[positions["season"] == db_season(last)]["position"].iloc[0])

    points_gap = float(by_measure["Points"]["gap"])
    direction = "behind" if points_gap < 0 else "ahead of"
    shortfalls = {
        m: abs(float(r["gap"]))
        for m, r in by_measure.items()
        if is_worse(float(r["gap"]), MEASURES[m][2])
    }
    widest = (
        f"; {max(shortfalls, key=shortfalls.get).lower()} was the widest gap"
        if shortfalls
        else ""
    )
    st.title(
        f"In {last} Liverpool finished {ordinal(place)}, {abs(points_gap):.2f} points "
        f"{direction} the top-four average{widest}."
    )

    charts.kpi_row(
        [
            {
                "label": f"{MEASURES[m][1]}, {last}",
                "value": float(r["liverpool"]),
                "kind": "number",
                "delta": float(r["gap"]),
                "versus": f"vs top-four average {float(r['top_four_avg']):.2f}",
                **({"delta_color": "inverse"} if MEASURES[m][2] == "above" else {}),
            }
            for m, r in by_measure.items()
        ]
    )

    # Q1: Liverpool's gap to the top-four average, by season.
    choice = st.radio("Measure", list(MEASURES), horizontal=True)
    key, _, worse_when = MEASURES[choice]
    trend = in_range[in_range["measure"] == key].copy()
    trend["gap"] = trend["gap"].astype(float)
    now = float(by_measure[choice]["gap"])
    charts.headline(
        f"{choice} gap to the top four: {signed(now)} in {last} "
        f"({'worse' if is_worse(now, worse_when) else 'better'})",
        f"Premier League, Liverpool minus the average of the top four, by season, "
        f"{first} to {last}. "
        + (
            "For goals conceded a positive gap is worse."
            if worse_when == "above"
            else "A negative gap is worse."
        ),
    )
    charts.show(
        charts.trend_line(
            trend.rename(columns={"label": "Season"}),
            "Season",
            "gap",
            kind="number",
            hover=[("liverpool", "Liverpool"), ("top_four_avg", "Top-four average")],
        )
    )


def coming_soon(name: str, task: str) -> None:
    st.title(name)
    st.info(f"This screen is built in task {task}.")


# ---- the page --------------------------------------------------------------
screen = st.sidebar.radio("Screen", SCREENS, label_visibility="collapsed")
first, last = st.sidebar.select_slider(
    "Season range", options=SEASONS, value=(SEASONS[0], SEASONS[-1])
)
st.sidebar.caption("Style figures use 2010/11 onward: team style records start in February 2010.")

if screen == SCREENS[0]:
    screen_1(first, last)
elif screen == SCREENS[1]:
    coming_soon(screen, "#21 and #22")
elif screen == SCREENS[2]:
    coming_soon(screen, "#23 and #24")
else:
    coming_soon(screen, "#25 to #27")
