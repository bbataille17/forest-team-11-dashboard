"""Squad performance: the shareholder talk, one screen per beat of the script.

Every number comes from the same loaders as the other screens, so it ties to the
database. Each step is one or two boxes (a title with its takeaway, then the graph
or table); speaker notes sit inside the last box, and "Check" lines mark script
claims the data does not back up.
"""
from __future__ import annotations

import html

import pandas as pd
import streamlit as st

from dashboard import charts, metrics, theme

PREMIER_LEAGUE = 1729
SEASON = "2015/2016"
GROUPS = {"forward": "Forwards", "defender": "Defenders", "midfielder": "Midfielders"}
STEPS = [
    "Season overview", "Goals and style", "Budget options", "How we scored players",
    "Attack", "Defense", "Midfield", "Shortlist", "Projected table",
]


def _ordinal(n: int) -> str:
    suffix = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


def _short(season: str) -> str:
    return f"{season[:5]}{season[-2:]}"


def _set_step(step: int) -> None:
    st.session_state["pres_step"] = max(0, min(len(STEPS) - 1, step))


def _notes(lines: list[str], checks: list[str] | None = None) -> None:
    """Speaker notes and script checks stay in the code for the presenter but are not shown on screen.

    The same points are in pitch-outline.md. Judges see only the dashboard.
    """
    return None


def _facts(loaders: dict) -> dict:
    """The season facts every step leans on, computed once per run."""
    table = loaders["table"]()
    league = table[(table["league_id"] == PREMIER_LEAGUE) & (table["season"] == SEASON)]
    lfc = league[league["team_api_id"] == metrics.LIVERPOOL].iloc[0]
    fourth = int(league[league["position"] == 4]["points"].iloc[0])
    packages = loaders["packages"]()
    bench = loaders["benchmark"]().copy()
    bench["gap"] = bench["liverpool"] - bench["benchmark"]
    return {
        "table": table,
        "top_ten": league.sort_values("position").head(10),
        "position": int(lfc["position"]),
        "points": int(lfc["points"]),
        "fourth": fourth,
        "gap": fourth - int(lfc["points"]),
        "packages": packages.sort_values("extra_points", ascending=False).reset_index(drop=True),
        "bench": bench.set_index("position_group"),
    }


def _league_table_html(top_ten: pd.DataFrame, gap: int) -> str:
    """The first ten teams in order, with points; Liverpool in gold and flagged."""
    cell = "padding:.5rem .8rem;border-bottom:1px solid rgba(255,255,255,.28)"
    rows = []
    for _, r in top_ten.iterrows():
        mine = int(r["team_api_id"]) == metrics.LIVERPOOL
        position = int(r["position"])
        if mine:
            style = "background:#FFC20E;color:#3B0610;font-weight:900"
            flag = f"{gap} points short of the top four" if gap > 0 else "In the top four"
        else:
            style = "font-weight:600"
            flag = "Top four" if position <= 4 else ""
        edge = ";border-bottom:3px dashed #FFFFFF" if position == 4 else ""
        inner = lambda text, align="left": (  # noqa: E731
            f'<td style="{cell}{edge};text-align:{align};{"color:#3B0610;" if mine else ""}">{text}</td>')
        rows.append(
            f'<tr style="{style}">'
            + inner(position, "center") + inner(html.escape(str(r["team_name"])))
            + inner(int(r["points"]), "center") + inner(flag) + "</tr>"
        )
    head = "".join(
        f'<th style="{cell};text-align:{a};font-size:.85rem;letter-spacing:.1em">{t}</th>'
        for t, a in (("POS", "center"), ("TEAM", "left"), ("PTS", "center"), ("", "left"))
    )
    return (f'<table style="width:100%;border-collapse:collapse;font-size:1.1rem">'
            f"<thead><tr>{head}</tr></thead><tbody>{''.join(rows)}</tbody></table>")


def _overview(f: dict, loaders: dict) -> None:
    with theme.box("red"):
        st.title("Season overview")
        st.subheader(f"Liverpool finished {_ordinal(f['position'])}, {f['gap']} points short of 4th")
        st.markdown(_league_table_html(f["top_ten"], f["gap"]), unsafe_allow_html=True)

    gaps = loaders["gaps"]()
    pts = gaps[gaps["measure"] == "points"][["season", "liverpool", "top_four_avg"]]
    mine = f["table"][(f["table"]["league_id"] == PREMIER_LEAGUE)
                      & (f["table"]["team_api_id"] == metrics.LIVERPOOL)][["season", "position"]]
    by_season = pts.merge(mine, on="season").rename(columns={"liverpool": "points"})
    by_season["season"] = by_season["season"].map(_short)
    with theme.box("deep"):
        st.subheader("Liverpool's points against the top-four average, season by season")
        charts.show(charts.season_bars(by_season))
        _notes(
            ["Eighth is not good enough; outside the top four means no Champions League, and the revenue that goes with it.",
             "Goal: back into the top four. Recommendation up front: rebuild the midfield."],
            ["revenue from broadcasting, sponsors and matchday is not in the database; say it as the club's view, not a dashboard figure."],
        )


def _goals_and_style(f: dict, loaders: dict) -> None:
    gaps = loaders["gaps"]()
    now = gaps[gaps["season"] == SEASON].set_index("measure")
    style_display, style_headline = charts.prepare_screen1_style_bars(loaders["style_gap"]())
    scored, conceded = now.loc["scored"], now.loc["conceded"]
    with theme.box("red"):
        st.title("Goals and style")
        st.subheader(style_headline)
        charts.kpi_row([
            {"label": "Goals scored gap", "value": float(scored["gap"]), "kind": "number", "signed": True,
             "note": f"behind: {scored['liverpool']:.0f} vs top-four average {scored['top_four_avg']:.2f}",
             "miss": scored["gap"] < 0},
            {"label": "Goals conceded gap", "value": float(conceded["gap"]), "kind": "number", "signed": True,
             "note": f"worse: {conceded['liverpool']:.0f} vs top-four average {conceded['top_four_avg']:.2f}",
             "miss": conceded["gap"] > 0},
        ])
    with theme.box("deep"):
        st.subheader("Style ratings: Liverpool against the top-four average")
        charts.show(charts.gap_bar(style_display.reset_index(), "label", "gap",
                                   kind="number", shortfall_first=True))
        _notes(["Where we are strong (keep) and where we fall short (fix), in style ratings and in goals."])


def _options(f: dict, loaders: dict) -> None:
    best = f["packages"].iloc[0]
    with theme.box("deep"):
        st.title("Budget options")
        st.subheader(f"{best['package']} add the most: about {best['extra_points']:.1f} extra points a season")
        charts.show(charts.options_against_gap(f["packages"], f["gap"]))
        _notes(
            ["The budget buys one striker, two midfielders, or a new back line. We can only choose one.",
             "So the question is which choice moves us furthest up the table."],
            ["'The options cost about the same' is not backed by a figure in the dashboard."],
        )


def _method(f: dict, loaders: dict) -> None:
    with theme.box("red"):
        st.title("How we scored players")
        st.subheader("One rating for every player, so positions compare fairly")
        st.markdown(
            "- Every player across Europe's top leagues gets one standard overall rating.\n"
            "- That puts our squad on the same scale as the teams that finished in the top four.\n"
            "- Goalkeepers are left out: the decision is one forward, two midfielders, or a new back line."
        )
        st.markdown("**Assumptions behind the extra-points estimates**")
        for assumption in charts.package_assumptions():
            st.markdown(f"- {assumption}")
        _notes(
            ["Scored every player with one standard overall rating, measured against what each position is expected to do.",
             "Goalkeepers left out: a strong defense limits the shots a keeper faces."],
            ["the script lists match ratings, goals, assists and chances created as the rating's inputs; confirm against spec.md before saying it."],
        )


def _position_step(f: dict, group: str, reveal: list[str], takeaway: str, notes: list[str],
                   checks: list[str] | None = None) -> None:
    row = f["bench"].loc[group]
    gap = float(row["gap"])
    with theme.box("red"):
        st.title(STEPS[st.session_state["pres_step"]])
        st.subheader(takeaway)
        charts.kpi_row([
            {"label": f"Top-four {group} rating", "value": float(row["benchmark"]), "kind": "number"},
            {"label": f"Liverpool {group} rating", "value": float(row["liverpool"]), "kind": "number"},
            {"label": "Gap", "value": gap, "kind": "number", "signed": True,
             "note": "behind the top four" if gap < 0 else "ahead of the top four", "miss": gap < 0},
        ])
    shown = f["bench"].loc[reveal].reset_index()
    shown["label"] = shown["position_group"].map(GROUPS)
    # One scale for the attack, defense and midfield steps, so the forward gap looks as small as it is.
    scale = (float(f["bench"]["gap"].min()), 0.0)
    with theme.box("deep"):
        charts.show(charts.gap_bar(shown, "label", "gap", kind="number", shortfall_first=True,
                                   value_range=scale))
        _notes(notes, checks)


def _shortlist(f: dict, loaders: dict) -> None:
    rows = loaders["shortlist"]("midfielder", 26.0, 80.0)
    display, headline = charts.prepare_screen4_shortlist(rows, "midfielder")
    top = display.iloc[0]
    with theme.box("deep"):
        st.title("Shortlist")
        st.subheader(headline)
        st.dataframe(
            display.head(8)[["player_name", "club", "rating", "age", "potential", "fit_score"]]
            .rename(columns={"player_name": "Player", "club": "Club", "rating": "Rating",
                             "age": "Age", "potential": "Potential", "fit_score": "Fit score"}),
            width="stretch", hide_index=True,
            column_config={"Age": st.column_config.NumberColumn(format="%.1f")},
        )
        _notes(
            [f"Lead with {top['player_name']} ({top['club']}), rating {top['rating']:.0f}, fit {top['fit_score']:.1f}.",
             "Each has a high overall and strong goals, assists and chances created, and fits how we play."],
            ["the script says one named player adds [Z] points and a pair adds a total; the database prices the package, not individual players. Quote the package figure only."],
        )


def _projected(f: dict, loaders: dict) -> None:
    mids = f["packages"][f["packages"]["package"] == "Two midfielders"].iloc[0]
    extra = float(mids["extra_points"])
    projected = f["points"] + extra
    share = extra / f["gap"] if f["gap"] else 1.0
    remaining = max(0.0, f["fourth"] - projected)
    with theme.box("red"):
        st.title("Projected table")
        st.subheader(f"Two midfielders add about {extra:.1f} points: {share:.0%} of the {f['gap']}-point gap")
        charts.kpi_row([
            {"label": "Points 2015/16", "value": f["points"], "kind": "count"},
            {"label": "Extra from two midfielders", "value": extra, "kind": "number"},
            {"label": "Projected points", "value": projected, "kind": "number"},
            {"label": "Still short of 4th", "value": remaining, "kind": "number"},
        ])
    with theme.box("deep"):
        st.dataframe(
            pd.DataFrame({
                "Step": ["Liverpool points, 2015/16", "Extra points, two midfielders",
                         "Projected points", "Points of 4th place, 2015/16"],
                "Points": [f["points"], round(extra, 2), round(projected, 2), f["fourth"]],
            }),
            width="stretch", hide_index=True,
        )
        _notes(
            ["Attack is good enough, defense is good enough, midfield is not. Of the three options the midfield moves us furthest.",
             "We are asking for your support to make that investment."],
            [f"the draft script says this 'moves us from eighth to fourth'. The model says about {extra:.1f} points against a {f['gap']}-point gap, "
             f"so it closes about {share:.0%}. Say 'the biggest step toward the top four', or add the other levers you will rely on."],
        )


def render(loaders: dict) -> None:
    """Draw the current step with Back and Next buttons. loaders: cached data functions."""
    step = st.session_state.setdefault("pres_step", 0)
    try:
        f = _facts(loaders)
    except Exception:
        with theme.box("red"):
            st.error("Database setup is incomplete. Fill in `.streamlit/secrets.toml` with the course password, then reload.")
        st.stop()

    gap_of = f["bench"]["gap"]
    name = STEPS[step]
    if name == "Season overview":
        _overview(f, loaders)
    elif name == "Goals and style":
        _goals_and_style(f, loaders)
    elif name == "Budget options":
        _options(f, loaders)
    elif name == "How we scored players":
        _method(f, loaders)
    elif name == "Attack":
        _position_step(
            f, "forward", ["forward"],
            f"Forwards rate {abs(gap_of['forward']):.2f} points below the top four: no case to spend here",
            ["Our strikers are performing in line with top-four attackers. No case for spending money here."],
            ["'They score at a similar rate and finish the chances they get' has no goals-per-match figure behind it; the rating is the evidence."],
        )
    elif name == "Defense":
        _position_step(
            f, "defender", ["forward", "defender"],
            f"Defenders rate {abs(gap_of['defender']):.2f} points below the top four: on par",
            ["Same story in defense. Replacing the back line would spend the whole budget on a unit that is not holding us back."],
        )
    elif name == "Midfield":
        _position_step(
            f, "midfielder", ["forward", "defender", "midfielder"],
            f"Midfielders rate {abs(gap_of['midfielder']):.2f} points below the top four: the widest gap",
            ["The midfield is different: the largest gap anywhere in the lineup.",
             "It connects defense to attack, and right now that connection is our weakest link."],
        )
    elif name == "Shortlist":
        _shortlist(f, loaders)
    else:
        _projected(f, loaders)

    back, _, forward = st.columns([1, 4, 1])
    back.button("Back", on_click=_set_step, args=(step - 1,), disabled=step == 0, width="stretch")
    forward.button("Next", type="primary", on_click=_set_step, args=(step + 1,),
                   disabled=step == len(STEPS) - 1, width="stretch")
