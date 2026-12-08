"""The Presentation view: the shareholder talk, one screen per beat of the script.

Every number comes from the same loaders as the other screens, so it ties to the
database. Speaker notes sit under each screen; "Check" lines mark script claims
the data does not back up.
"""
from __future__ import annotations

import pandas as pd
import streamlit as st

from dashboard import charts, metrics

PREMIER_LEAGUE = 1729
SEASON = "2015/2016"
GROUPS = {"forward": "Forwards", "defender": "Defenders", "midfielder": "Midfielders"}
STEPS = [
    "Season overview", "Budget options", "How we scored players",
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
    with st.expander("Speaker notes"):
        for line in lines:
            st.markdown(line)
        for check in checks or []:
            st.warning(f"Check before presenting: {check}")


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
        "position": int(lfc["position"]),
        "points": int(lfc["points"]),
        "fourth": fourth,
        "gap": fourth - int(lfc["points"]),
        "packages": packages.sort_values("extra_points", ascending=False).reset_index(drop=True),
        "bench": bench.set_index("position_group"),
    }


def _overview(f: dict, loaders: dict) -> None:
    charts.headline(
        f"Liverpool finished {_ordinal(f['position'])}, {f['gap']} points short of 4th",
        f"Premier League {_short(SEASON)}. Finishing outside the top four means no Champions League.",
    )
    charts.kpi_row([
        {"label": "League position", "value": f["position"], "kind": "count"},
        {"label": "Liverpool points", "value": f["points"], "kind": "count"},
        {"label": "Points of 4th place", "value": f["fourth"], "kind": "count"},
        {"label": "Points short of 4th", "value": f["gap"], "kind": "count"},
    ])
    gaps = loaders["gaps"]()
    trend = gaps[gaps["measure"] == "points"]
    st.caption("Liverpool's points against the top-four average, season by season.")
    charts.show(charts.gap_line(
        trend.assign(season=trend["season"].map(_short)),
        "season", "gap", "liverpool", "top_four_avg",
    ))
    _notes(
        ["Eighth is not good enough; outside the top four means no Champions League, and the revenue that goes with it.",
         "Goal: back into the top four. Recommendation up front: rebuild the midfield."],
        ["revenue from broadcasting, sponsors and matchday is not in the database; say it as the club's view, not a dashboard figure."],
    )


def _options(f: dict, loaders: dict) -> None:
    best = f["packages"].iloc[0]
    charts.headline(
        f"{best['package']} add the most: about {best['extra_points']:.1f} extra points a season",
        f"Estimated extra points per season for each package, against the {f['gap']}-point gap to 4th.",
    )
    charts.show(charts.options_against_gap(f["packages"], f["gap"]))
    _notes(
        ["The budget buys one striker, two midfielders, or a new back line. We can only choose one.",
         "So the question is which choice moves us furthest up the table."],
        ["'The options cost about the same' is not backed by a figure in the dashboard."],
    )


def _method(f: dict, loaders: dict) -> None:
    charts.headline("One rating for every player, so positions compare fairly",
                    "How the numbers behind this talk were built.")
    st.markdown(
        "- Every player across Europe's top leagues gets one standard overall rating.\n"
        "- That puts our squad on the same scale as the teams that finished in the top four.\n"
        "- Goalkeepers are left out: the decision is one forward, two midfielders, or a new back line."
    )
    st.caption("Assumptions behind the extra-points estimates")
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
    charts.headline(takeaway, f"Position rating, Liverpool minus the top-four benchmark, {_short(SEASON)}.")
    charts.kpi_row([
        {"label": f"Top-four {group} rating", "value": float(row["benchmark"]), "kind": "number"},
        {"label": f"Liverpool {group} rating", "value": float(row["liverpool"]), "kind": "number"},
        {"label": "Gap", "value": gap, "kind": "number", "signed": True,
         "note": "behind the top four" if gap < 0 else "ahead of the top four", "miss": gap < 0},
    ])
    shown = f["bench"].loc[reveal].reset_index()
    shown["label"] = shown["position_group"].map(GROUPS)
    # One scale for steps 4 to 6, so the forward gap looks as small as it is.
    scale = (float(f["bench"]["gap"].min()), 0.0)
    charts.show(charts.gap_bar(shown, "label", "gap", kind="number", shortfall_first=True,
                               value_range=scale))
    _notes(notes, checks)


def _shortlist(f: dict, loaders: dict) -> None:
    rows = loaders["shortlist"]("midfielder", 26.0, 80.0)
    display, headline = charts.prepare_screen4_shortlist(rows, "midfielder")
    charts.headline(headline, "Midfielders | maximum age 26 | minimum potential 80 | ranked by fit score")
    st.dataframe(
        display.head(8)[["player_name", "club", "rating", "age", "potential", "fit_score"]]
        .rename(columns={"player_name": "Player", "club": "Club", "rating": "Rating",
                         "age": "Age", "potential": "Potential", "fit_score": "Fit score"}),
        width="stretch", hide_index=True,
        column_config={"Age": st.column_config.NumberColumn(format="%.1f")},
    )
    top = display.iloc[0]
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
    charts.headline(
        f"Two midfielders add about {extra:.1f} points: {share:.0%} of the {f['gap']}-point gap",
        "Estimated, per season, from the one-package model.",
    )
    charts.kpi_row([
        {"label": "Points 2015/16", "value": f["points"], "kind": "count"},
        {"label": "Extra from two midfielders", "value": extra, "kind": "number"},
        {"label": "Projected points", "value": projected, "kind": "number"},
        {"label": "Still short of 4th", "value": remaining, "kind": "number"},
    ])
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
        st.error("Database setup is incomplete. Fill in `.streamlit/secrets.toml` with the course password, then reload.")
        st.stop()

    st.caption(f"Presentation | step {step + 1} of {len(STEPS)}")
    st.progress((step + 1) / len(STEPS))
    st.title(STEPS[step])

    gap_of = f["bench"]["gap"]
    if step == 0:
        _overview(f, loaders)
    elif step == 1:
        _options(f, loaders)
    elif step == 2:
        _method(f, loaders)
    elif step == 3:
        _position_step(
            f, "forward", ["forward"],
            f"Forwards rate {abs(gap_of['forward']):.2f} points below the top four: no case to spend here",
            ["Our strikers are performing in line with top-four attackers. No case for spending money here."],
            ["'They score at a similar rate and finish the chances they get' has no goals-per-match figure behind it; the rating is the evidence."],
        )
    elif step == 4:
        _position_step(
            f, "defender", ["forward", "defender"],
            f"Defenders rate {abs(gap_of['defender']):.2f} points below the top four: on par",
            ["Same story in defense. Replacing the back line would spend the whole budget on a unit that is not holding us back."],
        )
    elif step == 5:
        _position_step(
            f, "midfielder", ["forward", "defender", "midfielder"],
            f"Midfielders rate {abs(gap_of['midfielder']):.2f} points below the top four: the widest gap",
            ["The midfield is different: the largest gap anywhere in the lineup.",
             "It connects defense to attack, and right now that connection is our weakest link."],
        )
    elif step == 6:
        _shortlist(f, loaders)
    else:
        _projected(f, loaders)

    back, _, forward = st.columns([1, 4, 1])
    back.button("Back", on_click=_set_step, args=(step - 1,), disabled=step == 0, width="stretch")
    forward.button("Next", type="primary", on_click=_set_step, args=(step + 1,),
                   disabled=step == len(STEPS) - 1, width="stretch")
