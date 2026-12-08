"""Every headline, number tile, and chart on the dashboard, in one house style.

design.md states the style rules in words; this module is where they live in
code. Views call these helpers instead of drawing charts directly, so a view
built by any teammate, in any session, looks like the rest of the dashboard.
To change the look, change the rule in design.md and the matching line here
(and the theme in .streamlit/config.toml), never one view at a time.
In Make it yours the look is the team's to change: change it here and in
design.md in the same commit.

Number kinds: "money" ($1,234, or $5.65 under $10), "count" (1,234),
"percent" (12.3%, from a fraction such as 0.123).
"""

import html

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# The accent marks what the headline is about; everything else is neutral.
# Charts never use red or green (red/green colorblindness, and red is the
# club's page color): gold is the accent, sky blue marks a loss or a miss. The
# two differ in hue along the blue-yellow axis, which every kind of red/green
# colorblindness keeps. Charts sit on deep-red cards, so every color is light
# enough to read against them. Every chart also says it in words.
ACCENT = "#FFC20E"
NEUTRAL = "#C9CED6"
NEGATIVE = "#7DB9FF"
CARD = "#7A0A1E"  # the deep red behind every chart and table
TEXT = "#1F2933"
CLUB_RED = "#C8102E"

# d3 formats for chart labels, Python formats for headline numbers. Money
# under $10 keeps its cents: a $5.65 average order must not read as $6.
_D3 = {
    "money": "$,.0f", "count": ",.0f", "percent": ".1%", "cents": "$,.2f",
    "number": ",.2f", "ratio": ",.3f",
}
_PY = {
    "money": "${:,.0f}", "count": "{:,.0f}", "percent": "{:.1%}", "cents": "${:,.2f}",
    "number": "{:,.2f}", "ratio": "{:,.3f}",
}


def _kind(kind: str, largest: float) -> str:
    return "cents" if kind == "money" and abs(largest) < 10 else kind


def fmt(value, kind: str) -> str:
    """One number written the house way, for headlines and captions."""
    return _PY[_kind(kind, float(value))].format(float(value))


def call_banner(call: str, reason: str, figure: str = "") -> None:
    """The cover page's verdict: the decision in large type, its number as a gold badge.

    Plain text only. The block draws its own box, so the page leaves it unframed.
    """
    badge = (
        f"""<div style="background:#FFC20E;color:#3B0610;border-radius:14px;padding:1rem 1.4rem;
        text-align:center;min-width:11rem;box-shadow:0 3px 0 rgba(0,0,0,.35)">
        <div style="font-size:2.8rem;font-weight:900;line-height:1">{html.escape(figure)}</div>
        <div style="font-size:.8rem;font-weight:800;letter-spacing:.12em;margin-top:.35rem">
        EXTRA POINTS A SEASON</div></div>"""
        if figure else ""
    )
    st.markdown(
        f"""<div class="lfc-banner" style="background:linear-gradient(135deg,{CLUB_RED} 0%,#8E0B22 100%);
        border:4px solid #FFFFFF;border-radius:16px;padding:2rem 2.4rem;
        box-shadow:0 6px 0 rgba(0,0,0,.35);display:flex;gap:2rem;align-items:center;
        justify-content:space-between;flex-wrap:wrap">
        <div style="flex:1 1 26rem">
        <div style="display:inline-block;background:#FFC20E;color:#3B0610;font-weight:900;
        letter-spacing:.2em;font-size:.8rem;padding:.25rem .7rem;border-radius:6px">THE CALL</div>
        <div style="color:#FFFFFF;font-size:2.7rem;font-weight:900;line-height:1.12;
        margin:.7rem 0 .6rem">{html.escape(call)}</div>
        <div style="color:#FFFFFF;font-size:1.1rem;line-height:1.45">{html.escape(reason)}</div>
        </div>{badge}</div>""",
        unsafe_allow_html=True,
    )


def options_against_gap(df: pd.DataFrame, gap: float, size: int = 14):
    """The three packages' extra points, with a line at the gap to 4th place."""
    fig = ranked_bar(df, "package", "extra_points", kind="number", top=3)
    fig.add_vline(
        x=gap, line_dash="dash", line_color="#FFFFFF",
        annotation_text=f"Gap to 4th: {gap:g} points", annotation_position="top left",
    )
    fig.update_xaxes(range=[0, max(gap, df["extra_points"].max()) * 1.15])
    fig.update_layout(font={"size": size})
    return fig


def headline(takeaway: str, note: str = "") -> None:
    """A section's headline: the takeaway as a sentence, then what it measures.

    takeaway: the answer, with its number ("The South earns 35% of sales").
    note: the metric, its period, and its filters, from the spec.
    """
    st.subheader(takeaway)
    if note:
        st.caption(note)


def kpi_row(tiles: list[dict]) -> None:
    """A row of headline numbers, each against a comparison.

    Each tile is {"label", "value", "kind"} plus, optionally, "delta" (the
    change against the comparison, same kind, written to the same precision
    as the value) and "versus" (what it is compared with, such as "vs last
    year"). Add "delta_color": "inverse" when a rise is bad (goals conceded).

    When the headline number is itself a gap, add "signed": True and give
    "note" (the comparison in words) in place of "delta"; "miss": True turns
    the note red.
    """
    for column, tile in zip(st.columns(len(tiles)), tiles):
        delta = None
        if tile.get("delta") is not None:
            sign = "+" if float(tile["delta"]) >= 0 else "-"
            precision = _kind(tile["kind"], float(tile["value"]))
            delta = sign + _PY[precision].format(abs(float(tile["delta"])))
            if tile.get("versus"):
                delta += f" {tile['versus']}"
        value = fmt(tile["value"], tile["kind"])
        if tile.get("signed") and float(tile["value"]) >= 0:
            value = "+" + value
        if tile.get("note"):
            column.metric(
                tile["label"], value, tile["note"],
                delta_color="orange" if tile.get("miss") else "off",
                delta_arrow="off",
            )
        else:
            # Blue for good, amber for bad: never green or red (colorblind-safe).
            rising = tile.get("delta") is not None and float(tile["delta"]) >= 0
            bad_when_up = tile.get("delta_color") == "inverse"
            column.metric(
                tile["label"], value, delta,
                delta_color="orange" if rising == bad_when_up else "blue",
            )


def ranked_bar(
    df: pd.DataFrame,
    label: str,
    value: str,
    kind: str = "money",
    highlight: str | None = None,
    top: int = 10,
) -> go.Figure:
    """Items ranked by size: horizontal bars, largest at the top.

    The highlighted item (the largest, unless named) gets the accent color;
    the rest stay neutral. Each bar carries its value, so the chart needs no
    axis numbers or gridlines.
    """
    data = df.nlargest(top, value)
    focus = highlight if highlight is not None else data.iloc[0][label]
    colors = [ACCENT if item == focus else NEUTRAL for item in data[label]]
    d3 = _D3[_kind(kind, data[value].abs().max())]
    fig = px.bar(data, x=value, y=label, orientation="h")
    fig.update_traces(
        marker_color=colors,
        texttemplate=f"%{{x:{d3}}}",
        textposition="outside",
        cliponaxis=False,
        hovertemplate=f"%{{y}}: %{{x:{d3}}}<extra></extra>",
    )
    fig.update_yaxes(categoryorder="total ascending", title=None)
    fig.update_xaxes(visible=False, rangemode="tozero")
    return _house(fig, height=max(240, 34 * len(data) + 60))


def gap_bar(
    df: pd.DataFrame,
    label: str,
    value: str,
    kind: str = "number",
    shortfall_first: bool = True,
    negative_color: str = NEGATIVE,
    value_range: tuple[float, float] | None = None,
) -> go.Figure:
    """Gaps above and below zero: horizontal bars, accent above, amber below.

    shortfall_first puts the most negative gap at the top; False puts the
    most positive there. Each bar carries its signed value. Pass a neutral
    negative_color when below zero is not a miss. Pass value_range (low, high)
    to hold the scale steady across charts, so a small gap never looks large
    just because it is alone on screen.
    """
    data = df.sort_values(value, ascending=shortfall_first)
    colors = [ACCENT if v >= 0 else negative_color for v in data[value]]
    d3 = _D3[kind]
    fig = px.bar(data, x=value, y=label, orientation="h")
    fig.update_traces(
        marker_color=colors,
        texttemplate=f"%{{x:+{d3}}}",
        textposition="outside",
        cliponaxis=False,
        hovertemplate=f"%{{y}}: %{{x:+{d3}}}<extra></extra>",
    )
    fig.update_yaxes(
        categoryorder="array", categoryarray=list(data[label]),
        autorange="reversed", title=None,
    )
    # Room beyond the longest bar so its value never runs into the labels.
    low, high = min(0, data[value].min()), max(0, data[value].max())
    if value_range is not None:
        low, high = min(low, value_range[0]), max(high, value_range[1])
    pad = (high - low) * 0.3
    fig.update_xaxes(
        visible=False,
        range=[low - pad if low < 0 else 0, high + pad if high > 0 else 0],
    )
    return _house(fig, height=max(240, 34 * len(data) + 60))


def trend_line(df: pd.DataFrame, date: str, value: str, kind: str = "money") -> go.Figure:
    """Change over time: one line in the accent color, the latest value labeled."""
    data = df.sort_values(date)
    d3 = _D3[_kind(kind, data[value].abs().max())]
    fig = px.line(data, x=date, y=value)
    fig.update_traces(
        line={"color": ACCENT, "width": 3},
        hovertemplate=f"%{{x}}: %{{y:{d3}}}<extra></extra>",
    )
    last = data.iloc[-1]
    fig.add_annotation(
        x=last[date], y=last[value], text=fmt(last[value], kind),
        showarrow=False, xanchor="left", xshift=8, font={"color": "#FFFFFF", "size": 14},
    )
    fig.update_xaxes(title=None, showgrid=False)
    fig.update_yaxes(title=None, tickformat=d3, gridcolor="#ECEEF1")
    return _house(fig, height=320)


def prepare_screen2_style_classes(classes: pd.DataFrame, lfc: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, str]:
    """Prepare M6 class tables and Liverpool's class comparison."""
    class_table = classes.copy()
    style_labels = {
        "buildupplayspeedclass": "Build-up speed",
        "buildupplaypassingclass": "Build-up passing",
        "chancecreationpassingclass": "Chance creation passing",
        "chancecreationshootingclass": "Chance creation shooting",
        "defencepressureclass": "Defensive pressure",
        "defenceaggressionclass": "Defensive aggression",
    }
    class_table["style_label"] = class_table["style"].map(style_labels).fillna(class_table["style"])
    class_table["display_value"] = class_table["team_seasons"].where(
        ~class_table["too_few"].astype(bool), "too few teams"
    )

    lfc_table = lfc.copy()
    lfc_table["style_label"] = lfc_table["style"].map(style_labels).fillna(lfc_table["style"])
    passing = lfc_table[lfc_table["style"] == "buildupplaypassingclass"]
    shooting = lfc_table[lfc_table["style"] == "chancecreationshootingclass"]
    passing_ok = not passing.empty and passing.iloc[0]["class"] == passing.iloc[0]["best_class"]
    shooting_gap = float(shooting.iloc[0]["gap"]) if not shooting.empty else 0.0
    headline = ("Best class on build-up passing" if passing_ok
                else "Outside the best class on build-up passing")
    if not shooting.empty:
        headline += f"; shooting trails the best by {shooting_gap:.3f}"
    return class_table, lfc_table, headline


def filter_seasons(seasons: list[str], start: str, end: str) -> list[str]:
    """Return seasons inside a normalized inclusive range."""
    if seasons.index(start) > seasons.index(end):
        start, end = end, start
    start_index = seasons.index(start)
    end_index = seasons.index(end)
    return seasons[start_index:end_index + 1]


def style_range_note(start: str, end: str) -> str:
    """Tell viewers why style figures begin at 2010/11."""
    if start < "2010/2011":
        return "Style figures use 2010/11 onward."
    return ""


def prepare_style_edges(df: pd.DataFrame) -> tuple[pd.DataFrame, str]:
    """Prepare the Screen 2 style-edge view and headline."""
    display = df.copy()
    biggest = display.nlargest(1, "gap").iloc[0]
    rating = biggest["rating"]

    headlines = {
        "defencepressure": "Top-four teams press harder",
        "chancecreationshooting": "Top-four teams shoot more",
        "buildupplaypassing": "Top-four teams pass differently",
    }
    headline = f'{headlines.get(rating, "Top-four teams lead this style")}: {biggest["gap"]:+.2f}'
    display["label"] = display["rating"].map({
        "buildupplayspeed": "Build-up speed",
        "buildupplaypassing": "Build-up passing",
        "chancecreationpassing": "Chance creation passing",
        "chancecreationcrossing": "Chance creation crossing",
        "chancecreationshooting": "Chance creation shooting",
        "defencepressure": "Defensive pressure",
        "defenceaggression": "Defensive aggression",
        "defenceteamwidth": "Defensive team width",
    }).fillna(display["rating"])
    display = display.set_index("rating")
    return display, headline


def prepare_screen3_benchmarks(df: pd.DataFrame) -> tuple[pd.DataFrame, str]:
    """Prepare the top-four benchmark table against Liverpool."""
    display = df.copy()
    display["Group"] = display["position_group"].str.title()
    display["Top-four benchmark"] = display["benchmark"]
    display["Liverpool"] = display["liverpool"]
    forward = display[display["position_group"] == "forward"].iloc[0]
    headline = (
        f"Top-four teams field {float(forward['Top-four benchmark']):.2f} up front; "
        f"Liverpool {float(forward['Liverpool']):.2f}"
    )
    return display, headline


def prepare_screen3_age_potential(top_four: dict, rest: dict) -> tuple[pd.DataFrame, str]:
    """Prepare the top-four versus rest age and potential table."""
    display = pd.DataFrame([
        {"Group": "Top four", "Age": top_four["age"], "Potential": top_four["potential"]},
        {"Group": "The rest", "Age": rest["age"], "Potential": rest["potential"]},
    ]).set_index("Group")
    headline = "Top-four starters are no younger, but have higher potential"
    return display, headline


def prepare_screen3_slopes(df: pd.DataFrame) -> tuple[pd.DataFrame, str]:
    """Prepare the three position-group slopes and the Screen 3 headline."""
    display = df.copy()
    display["label"] = display["position_group"].str.title()
    biggest = display.nlargest(1, "slope").iloc[0]
    plural = {
        "forward": "Forwards",
        "midfielder": "Midfielders",
        "defender": "Defenders",
    }
    headline = (
        f"{plural[biggest['position_group']]} turn rating into points fastest: "
        f"{float(biggest['slope']):.3f} points per match"
    )
    return display, headline


def prepare_screen1_style_bars(df: pd.DataFrame) -> tuple[pd.DataFrame, str]:
    """Prepare Liverpool-vs-top-four style gaps for Screen 1."""
    display = df.copy()
    labels = {
        "buildupplayspeed": "Build-up speed",
        "buildupplaypassing": "Build-up passing",
        "chancecreationpassing": "Chance creation passing",
        "chancecreationcrossing": "Chance creation crossing",
        "chancecreationshooting": "Chance creation shooting",
        "defencepressure": "Defensive pressure",
        "defenceaggression": "Defensive aggression",
        "defenceteamwidth": "Defensive team width",
    }
    display["label"] = display["rating"].map(labels).fillna(display["rating"])
    display = display.set_index("rating")
    speed = display.loc["buildupplayspeed"] if "buildupplayspeed" in display.index else None
    crossing = display.loc["chancecreationcrossing"] if "chancecreationcrossing" in display.index else None
    speed_text = "Build-up speed is a strength to keep" if speed is not None and speed["gap"] > 0 else "Build-up speed needs review"
    crossing_text = "crossing is a shortfall to fix" if crossing is not None and crossing["gap"] < 0 else "crossing is a strength to keep"
    return display, f"{speed_text}; {crossing_text}"


def prepare_screen1_position_bars(df: pd.DataFrame) -> tuple[pd.DataFrame, str]:
    """Prepare Liverpool-vs-benchmark position gaps for Screen 1."""
    display = df.copy()
    display["gap"] = display["liverpool"] - display["benchmark"]
    display["label"] = display["position_group"].str.title()
    widest = display.loc[display["gap"].idxmin()]
    headline = f"{widest['label']} is the widest rating gap to the top four"
    return display, headline


def prepare_screen4_packages(df: pd.DataFrame) -> tuple[pd.DataFrame, str]:
    """Prepare ranked signing packages and the one-package headline."""
    display = df.sort_values("extra_points", ascending=False).reset_index(drop=True)
    largest = display.iloc[0]
    headline = (
        f"{largest['package']} add the most: "
        f"+{float(largest['extra_points']):.2f} points a season"
    )
    return display, headline


def prepare_screen4_pass_on(df: pd.DataFrame) -> tuple[pd.DataFrame, str]:
    """Prepare pass-on rows and a headline for the selected position group."""
    display = df.copy()
    count = len(display)
    names = display["player_name"].tolist()
    group = display["position_group"].iloc[0] if "position_group" in display else "player"
    if group in ("forward", "midfielder", "defender"):
        plural = {"forward": "forwards", "midfielder": "midfielders", "defender": "defenders"}[group]
    else:
        plural = "players"
    example = "Wayne Rooney" if "Wayne Rooney" in names else (names[0] if names else None)
    headline = f"{count} {plural} to pass on" + (f", including {example}" if example else "")
    return display, headline


def format_pass_on_reasons(df: pd.DataFrame) -> pd.DataFrame:
    """Make M18 reason labels readable on screen."""
    display = df.copy()
    display["reason"] = display["reason"].map({
        "rating fell": "Rating fell",
        "weak fit": "Weak fit",
        "both": "Both",
    }).fillna(display["reason"])
    return display


def prepare_screen4_shortlist(df: pd.DataFrame, group: str) -> tuple[pd.DataFrame, str]:
    """Prepare the ranked shortlist and Screen 4 Q12 headline."""
    display = df.sort_values("fit_score", ascending=False).reset_index(drop=True)
    first = display.iloc[0]
    labels = {"forward": "Top forward", "midfielder": "Top midfielder", "defender": "Top defender"}
    headline = f"{labels[group]} target: {first['player_name']}, fit {float(first['fit_score']):.1f}"
    return display, headline


def package_assumptions() -> list[str]:
    """The three plain-language assumptions beside the package figure."""
    return [
        "Rated at the top-four benchmark",
        "Replaces an average starter",
        "Rating-to-points link is straight-line",
    ]


def prepare_screen3_skill_gaps(df: pd.DataFrame, group: str) -> tuple[pd.DataFrame, str]:
    """Prepare one position group's five skill gaps and headline."""
    display = df[df["position_group"] == group].copy()
    display = display.sort_values("gap", ascending=False)
    biggest = display.iloc[0]
    skill_labels = {
        "finishing": "finish better",
        "shot_power": "have more shot power",
        "vision": "have better vision",
        "stamina": "have better stamina",
        "interceptions": "make more interceptions",
        "strength": "are stronger",
    }
    label = skill_labels.get(str(biggest["skill"]), f"lead on {biggest['skill']}")
    skill_name = str(biggest["skill"]).replace("_", " ").title()
    headline = f"Top-four {group}s {label}: {skill_name} +{float(biggest['gap']):.2f}"
    display["label"] = display["skill"].str.replace("_", " ").str.title()
    return display, headline


def _ordinal(n: int) -> str:
    suffix = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


def season_bars(df: pd.DataFrame) -> go.Figure:
    """Liverpool's points (beside the top-four average) and league position, by season.

    df has season, points, top_four_avg and position. Bars are gold in the seasons
    Liverpool finished in the top four, gray otherwise. Position bars hang from the
    top, so the shorter the bar, the better the finish.
    """
    from plotly.subplots import make_subplots

    data = df.sort_values("season")
    colors = [ACCENT if p <= 4 else NEUTRAL for p in data["position"]]
    fig = make_subplots(
        rows=1, cols=2, horizontal_spacing=0.08,
        subplot_titles=("Points (white diamond: top-four average)",
                        "League position (shorter bar is better)"),
    )
    fig.add_bar(
        x=data["season"], y=data["points"], marker_color=colors,
        text=[f"{v:.0f}" for v in data["points"]], textposition="outside", cliponaxis=False,
        hovertemplate="%{x}: %{y:.0f} points<extra></extra>", row=1, col=1,
    )
    fig.add_scatter(
        x=data["season"], y=data["top_four_avg"], mode="markers",
        marker={"symbol": "diamond", "size": 11, "color": "#FFFFFF",
                "line": {"color": "#3B0610", "width": 1}},
        hovertemplate="%{x}: top-four average %{y:.1f}<extra></extra>", row=1, col=1,
    )
    fig.add_bar(
        x=data["season"], y=data["position"], marker_color=colors,
        text=[_ordinal(int(p)) for p in data["position"]], textposition="outside", cliponaxis=False,
        hovertemplate="%{x}: finished %{text}<extra></extra>", row=1, col=2,
    )
    fig.update_yaxes(visible=False, range=[0, max(data["points"].max(), data["top_four_avg"].max()) * 1.18],
                     row=1, col=1)
    fig.update_yaxes(visible=False, range=[data["position"].max() + 2.5, 0], row=1, col=2)
    fig.update_xaxes(showgrid=False)
    fig.update_annotations(font={"color": "#FFFFFF", "size": 15})
    fig = _house(fig, height=420)
    fig.update_layout(margin={"l": 0, "r": 20, "t": 60, "b": 36})  # room for the panel titles
    return fig


def gap_line(df: pd.DataFrame, season: str, gap: str, value: str, benchmark: str) -> go.Figure:
    """A gap over time: one accent line around a zero line (the benchmark).

    The latest gap is labeled with its sign. Hovering shows the team's own
    value and the benchmark behind each gap.
    """
    data = df.sort_values(season)
    fig = px.line(
        data, x=season, y=gap, markers=True, custom_data=[value, benchmark]
    )
    fig.update_traces(
        line={"color": ACCENT, "width": 3},
        hovertemplate=(
            "%{x}: gap %{y:+,.2f}<br>Liverpool %{customdata[0]:,.0f}, "
            "top-four average %{customdata[1]:,.2f}<extra></extra>"
        ),
    )
    fig.add_hline(
        y=0, line={"color": NEUTRAL, "width": 2},
        annotation_text="Top-four average", annotation_position="bottom left",
    )
    last = data.iloc[-1]
    fig.add_annotation(
        x=last[season], y=last[gap], text=f"{last[gap]:+,.2f}",
        showarrow=False, xanchor="left", xshift=8, font={"color": "#FFFFFF", "size": 14},
    )
    fig.update_xaxes(title=None, showgrid=False, type="category")
    fig.update_yaxes(title=None, tickformat="+,.0f", gridcolor="#ECEEF1", zeroline=False)
    return _house(fig, height=320)


def show(fig: go.Figure) -> None:
    """Put a chart on the page, full width, without the toolbar."""
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})


def nothing_to_show(what: str = "these filters") -> None:
    """The note shown when a filter leaves no rows."""
    st.info(f"No data for {what}. Widen the filters to see results.")


def _house(fig: go.Figure, height: int) -> go.Figure:
    fig.update_layout(
        height=height,
        margin={"l": 0, "r": 60, "t": 10, "b": 36},  # room for the season labels
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        font={"color": "#FFFFFF", "size": 14},
        showlegend=False,
    )
    return fig
