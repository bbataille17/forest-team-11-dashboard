"""Liverpool signing dashboard. Run with: streamlit run streamlit_app.py."""

import streamlit as st

from dashboard import charts, db, metrics

st.set_page_config(page_title="Liverpool signing dashboard", layout="wide")


@st.cache_data(ttl=600)
def load_table():
    return metrics.final_table(db.get_engine())


@st.cache_data(ttl=600)
def load_top_four_gap():
    return metrics.top_four_gap(db.get_engine())


seasons = [f"{year}/{year + 1}" for year in range(2008, 2016)]

st.sidebar.title("Liverpool FC")
st.sidebar.caption("End-of-season review | 2015/16")
start = st.sidebar.selectbox("From season", seasons, index=0)
end = st.sidebar.selectbox("To season", seasons, index=len(seasons) - 1)
if seasons.index(start) > seasons.index(end):
    start, end = end, start

screen = st.sidebar.radio(
    "View",
    [
        "Where we fall short",
        "Styles of play",
        "Players that win",
        "Who to sign",
    ],
)

if screen != "Where we fall short":
    st.title(screen)
    st.info("This screen is planned for a later task.")
    st.stop()

st.title("Where we fall short")

try:
    table = load_table()
except Exception:
    st.error("Database setup is incomplete. Fill in `.streamlit/secrets.toml` with the course password, then reload.")
    st.stop()

gap = load_top_four_gap()
season_rows = gap[(gap.season >= start) & (gap.season <= end)]
latest_season = season_rows.season.max() if len(season_rows) else end
latest = season_rows[season_rows.season == latest_season]

by_measure = {row.measure: row for row in latest.itertuples()}
points = by_measure.get("points")
scored = by_measure.get("scored")
conceded = by_measure.get("conceded")

if points is None:
    charts.nothing_to_show("this season range")
    st.stop()

season_label = latest_season.replace("/", "/")
points_gap = float(points.gap)
if abs(points_gap) >= 1:
    comparison = f"{abs(points_gap):.0f} points {('behind' if points_gap < 0 else 'ahead of')}"
else:
    comparison = f"{abs(points_gap):.2f} points {'behind' if points_gap < 0 else 'ahead of'}"
charts.headline(
    f"Liverpool finished {comparison} the top-four average in {season_label}",
    f"Premier League {start}-{end} | Liverpool vs top-four average",
)

charts.kpi_row([
    {
        "label": "Points gap",
        "value": float(points.gap),
        "kind": "number",
        "delta": float(points.gap),
        "versus": "vs top-four average",
    },
    {
        "label": "Goals scored gap",
        "value": float(scored.gap),
        "kind": "number",
        "delta": float(scored.gap),
        "versus": "vs top-four average",
    },
    {
        "label": "Goals conceded gap",
        "value": float(conceded.gap),
        "kind": "number",
        "delta": float(conceded.gap),
        "versus": "vs top-four average",
        "delta_color": "inverse",
    },
])

st.subheader("Liverpool's gap to the top four changed by season")
measure = st.segmented_control(
    "Measure",
    options=["points", "scored", "conceded"],
    format_func=lambda value: {
        "points": "Points",
        "scored": "Goals scored",
        "conceded": "Goals conceded",
    }[value],
    default="points",
)
trend = season_rows[season_rows.measure == measure][["season", "gap"]].copy()
trend = trend.rename(columns={"season": "Season", "gap": "Gap"})
charts.show(charts.trend_line(trend, "Season", "Gap", kind="number"))
