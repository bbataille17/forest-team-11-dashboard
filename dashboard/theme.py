"""The Liverpool look: a green pitch behind red boxes, a ball-and-cleat section menu, a crest slot.

Every block of content (heading, tile, chart, table, text) is its own red box with white
type, so no text ever sits on the pitch. Colors for charts live in charts.py (gold and
sky blue on deep red, safe for red/green colorblindness): red and green never appear
inside a chart, only in the page.
"""
from __future__ import annotations

import base64
import os
from pathlib import Path
from urllib.parse import quote

import streamlit as st

from dashboard.charts import CARD

RED = "#C8102E"
DARK_RED = "#9E0B23"
GOLD = "#FFC20E"

# Drop the club's own crest here (a PNG with a transparent background). It shows
# next to the club name in the top left. LFC_LOGO points the app at a different
# file, for trying one out.
LOGO_PATH = Path(os.environ.get("LFC_LOGO") or Path(__file__).resolve().parent.parent / "assets" / "logo.png")


def _svg_url(svg: str) -> str:
    return 'url("data:image/svg+xml;utf8,' + quote(svg) + '")'


def _pitch_css() -> str:
    """A full pitch, 105 x 68, in mown stripes with the chalk lines.

    Halfway line and centre circle, both penalty areas, six-yard boxes, penalty
    spots and arcs, and the goals.
    """
    stripes = "".join(
        f"<rect x='{i * 10.5:.2f}' y='0' width='10.5' height='68' fill='{'#2F8F43' if i % 2 else '#2A8239'}'/>"
        for i in range(10)
    )
    line = "fill='none' stroke='white' stroke-width='0.35' stroke-linejoin='round'"
    lines = (
        f"<rect x='2' y='2' width='101' height='64' {line}/>"                         # touchlines
        f"<line x1='52.5' y1='2' x2='52.5' y2='66' stroke='white' stroke-width='0.35'/>"  # halfway line
        f"<circle cx='52.5' cy='34' r='9.15' {line}/>"                                  # centre circle
        f"<circle cx='52.5' cy='34' r='0.5' fill='white'/>"                             # centre spot
        f"<rect x='2' y='13.84' width='16.5' height='40.32' {line}/>"                   # left penalty area
        f"<rect x='2' y='24.84' width='5.5' height='18.32' {line}/>"                    # left six-yard box
        f"<circle cx='13' cy='34' r='0.45' fill='white'/>"                              # left penalty spot
        f"<path d='M18.5 26.69 A9.15 9.15 0 0 1 18.5 41.31' {line}/>"                   # left penalty arc
        f"<rect x='86.5' y='13.84' width='16.5' height='40.32' {line}/>"                # right penalty area
        f"<rect x='97.5' y='24.84' width='5.5' height='18.32' {line}/>"                 # right six-yard box
        f"<circle cx='92' cy='34' r='0.45' fill='white'/>"                              # right penalty spot
        f"<path d='M86.5 26.69 A9.15 9.15 0 0 0 86.5 41.31' {line}/>"                   # right penalty arc
        f"<rect x='0.2' y='30.34' width='1.8' height='7.32' {line}/>"                   # left goal
        f"<rect x='103' y='30.34' width='1.8' height='7.32' {line}/>"                   # right goal
    )
    svg = f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 105 68' width='105' height='68'>{stripes}{lines}</svg>"
    return (f".stApp {{ background-color: #2A8239; background-image: {_svg_url(svg)}; "
            f"background-size: cover; background-position: center; background-attachment: fixed; }}")


_CLEAT = (
    "url(\"data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 40 24'>"
    "<path d='M2 18V8q0-3 3-3h11l6 6 14 2q3 1 3 4v2H2z' fill='white'/>"
    "<rect x='6' y='19' width='3' height='4' fill='white'/>"
    "<rect x='17' y='19' width='3' height='4' fill='white'/>"
    "<rect x='30' y='19' width='3' height='4' fill='white'/></svg>\")"
)

_CSS = f"""
<style>
/* Page: a green pitch. Nothing but boxes sits on it. */
{_pitch_css()}
[data-testid="stHeader"] {{ background: {RED}; }}
[data-testid="stMainBlockContainer"] {{
  background: transparent; width: calc(100% - 3rem); max-width: 1100px;
  margin: 1rem auto 2rem; padding: 1rem 0 2rem !important;
}}

/* One box per section: a keyed container with a chalk-white edge and bold white type.
   Everything inside shares the box, so a title, its graph and its notes read as one block. */
[class*="st-key-lfcbox_"] {{
  background: {RED}; border: 3px solid #FFFFFF; border-radius: 14px;
  padding: 1.3rem 1.7rem; box-shadow: 0 5px 0 rgba(0,0,0,.3);
}}
/* Charts and tables get the deeper red, so gold and sky blue stand out */
[class*="st-key-lfcbox_deep_"] {{ background: {CARD}; }}
/* The call page: roomier boxes, much bigger numbers */
[class*="st-key-lfcbox_big_"] {{ padding: 1.8rem 2.2rem; }}
[class*="st-key-lfcbox_big_"] [data-testid="stMetricLabel"] * {{ font-size: 1.25rem !important; }}
[class*="st-key-lfcbox_big_"] [data-testid="stMetricValue"] * {{
  font-size: 4.4rem !important; line-height: 1.1 !important; font-weight: 900 !important;
}}
[class*="st-key-lfcbox_big_"] p {{ font-size: 1.25rem; }}
[data-testid="stMainBlockContainer"], [data-testid="stMainBlockContainer"] * {{ color: #FFFFFF; }}
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] * {{
  color: #FFFFFF !important; opacity: 1 !important;
}}
/* The style sheet's own (empty) block is not shown */
[data-testid="stElementContainer"]:has(style) {{ display: none; }}
/* Notes inside a box get a lighter inner edge instead of a second box */
[data-testid="stMainBlockContainer"] [data-testid="stExpander"] {{
  background: rgba(0,0,0,.18); border: 2px solid rgba(255,255,255,.7); border-radius: 10px;
}}
h1, h2, h3, h4 {{ color: #FFFFFF !important; }}

/* Headline-number tiles: bold white type inside their box */
[data-testid="stMetric"] {{ background: transparent; padding: 0; border: none; }}
[data-testid="stMetric"] * {{ font-weight: 800 !important; }}
[data-testid="stMetricDelta"] {{
  background: rgba(255,255,255,.2) !important; border-radius: 6px; padding: 0 .4rem;
}}

/* Buttons: gold primary, chalk-outline secondary */
[data-testid="stMainBlockContainer"] button[data-testid="stBaseButton-primary"] {{
  background: {GOLD} !important; border: none !important; box-shadow: 0 3px 0 rgba(0,0,0,.35);
}}
[data-testid="stMainBlockContainer"] button[data-testid="stBaseButton-primary"] * {{
  color: #3B0610 !important; font-weight: 900 !important;
}}
[data-testid="stMainBlockContainer"] button[data-testid="stBaseButton-secondary"] {{
  background: {RED} !important; border: 3px solid #FFFFFF !important; box-shadow: 0 3px 0 rgba(0,0,0,.35);
}}
[data-testid="stMainBlockContainer"] button[data-testid="stBaseButton-secondary"] * {{ font-weight: 800 !important; }}

/* Sidebar sliders: white track and handle, visible on red */
[data-testid="stSidebar"] [data-testid="stSlider"] [role="group"] > div > div:nth-child(1) {{
  background: rgba(255,255,255,.5) !important;
}}
[data-testid="stSidebar"] [data-testid="stSlider"] [role="group"] > div > div:nth-child(2) {{
  background: #FFFFFF !important; border: 3px solid {DARK_RED} !important;
  box-shadow: 0 0 0 2px #FFFFFF;
}}

/* Sidebar: red, white type; the club name with its crest at the top left */
[data-testid="stSidebar"] {{ background: {RED}; }}
[data-testid="stSidebar"] * {{ color: #FFFFFF !important; }}
.lfc-brand {{
  display: flex; align-items: center; gap: .7rem; padding: .2rem 0 .5rem;
  border-bottom: 3px solid #FFFFFF; margin-bottom: .4rem;
}}
.lfc-crest {{ width: 3rem; height: 3rem; object-fit: contain; border-radius: 50%; background: #FFFFFF; padding: .25rem; }}
.lfc-crest-slot {{ font-size: 2.4rem; line-height: 1; }}
.lfc-wordmark {{ font-weight: 900; letter-spacing: .16em; font-size: 1.25rem; line-height: 1.1; }}

/* Section menu: each section is a soccer ball; picking one makes a cleat kick it */
[data-testid="stSidebar"] [data-testid="stRadio"] label[data-testid="stRadioOption"] > div > div:first-child {{
  display: none;
}}
[data-testid="stSidebar"] [data-testid="stRadio"] label[data-testid="stRadioOption"] {{
  position: relative; display: flex; align-items: center; gap: .6rem;
  padding: .55rem .4rem .55rem .2rem; margin: .1rem 0; border-radius: 8px;
  cursor: pointer; transition: background .2s;
}}
[data-testid="stSidebar"] [data-testid="stRadio"] label[data-testid="stRadioOption"]:hover {{
  background: rgba(255,255,255,.14);
}}
[data-testid="stSidebar"] [data-testid="stRadio"] label[data-testid="stRadioOption"]::before {{
  content: "\\26BD"; font-size: 1.5rem; line-height: 1; display: inline-block;
  filter: grayscale(.2); transition: transform .25s;
}}
[data-testid="stSidebar"] [data-testid="stRadio"] label[data-testid="stRadioOption"]:hover::before {{
  transform: rotate(40deg) scale(1.1);
}}
[data-testid="stSidebar"] [data-testid="stRadio"] label[data-testid="stRadioOption"][data-selected="true"] {{
  background: rgba(255,255,255,.22); font-weight: 800;
  box-shadow: inset 4px 0 0 #FFFFFF;
}}
[data-testid="stSidebar"] [data-testid="stRadio"] label[data-testid="stRadioOption"][data-selected="true"]::before {{
  animation: lfc-ball .9s cubic-bezier(.2,.7,.3,1) 1;
}}
/* The cleat swings in from the left, strikes, and the ball rolls out and back */
[data-testid="stSidebar"] [data-testid="stRadio"] label[data-testid="stRadioOption"][data-selected="true"]::after {{
  content: ""; position: absolute; left: -.3rem; top: 50%; width: 2.2rem; height: 1.3rem;
  margin-top: -.65rem; background: {_CLEAT} center / contain no-repeat;
  pointer-events: none; opacity: 0; animation: lfc-cleat .9s ease-out 1;
}}
@keyframes lfc-cleat {{
  0%   {{ transform: translateX(-1.4rem) rotate(-25deg); opacity: 1; }}
  35%  {{ transform: translateX(.9rem) rotate(10deg); opacity: 1; }}
  55%  {{ transform: translateX(1.1rem) rotate(0); opacity: 1; }}
  100% {{ transform: translateX(-.4rem) rotate(-10deg); opacity: 0; }}
}}
@keyframes lfc-ball {{
  0%, 35% {{ transform: translateX(0) rotate(0); }}
  60%  {{ transform: translateX(.5rem) translateY(-.9rem) rotate(300deg); }}
  80%  {{ transform: translateX(.25rem) translateY(-.2rem) rotate(520deg); }}
  100% {{ transform: translateX(0) rotate(720deg); }}
}}
@media (prefers-reduced-motion: reduce) {{
  [data-testid="stSidebar"] [data-testid="stRadio"] label::before,
  [data-testid="stSidebar"] [data-testid="stRadio"] label::after {{ animation: none !important; }}
}}
</style>
"""


_boxes = 0


def box(kind: str = "red"):
    """One box of content: use as `with theme.box("deep"): ...`.

    kind: "red" for headings, tiles and text; "deep" for a chart or table (the
    deeper red that gold and sky blue stand out on); "big" for the call page's
    roomy box with very large numbers. A title, takeaway, graph and notes that
    belong together go in one box.
    """
    global _boxes
    _boxes += 1
    return st.container(key=f"lfcbox_{kind}_{_boxes}")


def _brand() -> str:
    """The club name with its crest beside it; with no crest file, just the name."""
    if LOGO_PATH.is_file():
        mime = "image/svg+xml" if LOGO_PATH.suffix.lower() == ".svg" else "image/png"
        data = base64.b64encode(LOGO_PATH.read_bytes()).decode()
        crest = f'<img class="lfc-crest" alt="Liverpool FC crest" src="data:{mime};base64,{data}">'
    else:
        crest = ""  # no placeholder: the club name stands alone until a crest is added
    return f'<div class="lfc-brand">{crest}<div class="lfc-wordmark">LIVERPOOL<br>FC</div></div>'


def apply() -> None:
    """Inject the look and draw the sidebar header. Call once, after set_page_config."""
    global _boxes
    _boxes = 0  # box keys restart each run
    st.markdown(_CSS, unsafe_allow_html=True)
    st.sidebar.markdown(_brand(), unsafe_allow_html=True)
