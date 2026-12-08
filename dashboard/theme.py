"""The Liverpool look: red and white page, a ball-and-cleat section menu, a logo slot.

Colors for charts live in charts.py (blue and amber, safe for red/green
colorblindness). Red appears only in the page, never as a chart color.
"""
from __future__ import annotations

from pathlib import Path

import streamlit as st

RED = "#C8102E"
DARK_RED = "#9E0B23"
BLUSH = "#FBE9EC"

# Drop the club's own crest here (PNG or SVG); it replaces the text wordmark.
LOGO_PATH = Path(__file__).resolve().parent.parent / "assets" / "logo.png"

_CLEAT = (
    "url(\"data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 40 24'>"
    "<path d='M2 18V8q0-3 3-3h11l6 6 14 2q3 1 3 4v2H2z' fill='white'/>"
    "<rect x='6' y='19' width='3' height='4' fill='white'/>"
    "<rect x='17' y='19' width='3' height='4' fill='white'/>"
    "<rect x='30' y='19' width='3' height='4' fill='white'/></svg>\")"
)

_CSS = f"""
<style>
/* Page: red-and-white pinstripe, charts sit on white cards so they stay readable */
.stApp {{
  background: repeating-linear-gradient(135deg, #FFFFFF 0 26px, {BLUSH} 26px 52px);
}}
[data-testid="stHeader"] {{ background: {RED}; }}
[data-testid="stPlotlyChart"], [data-testid="stDataFrame"], [data-testid="stMetric"] {{
  background: #FFFFFF; border-radius: 10px; padding: .6rem;
  border: 1px solid #EAD3D7; box-shadow: 0 1px 3px rgba(158,11,35,.12);
}}
h1, h2, h3 {{ color: {DARK_RED}; }}

/* Sidebar: red, white type */
[data-testid="stSidebar"] {{ background: {RED}; }}
[data-testid="stSidebar"] * {{ color: #FFFFFF !important; }}
.lfc-wordmark {{
  font-weight: 800; letter-spacing: .18em; font-size: 1.25rem;
  padding: .2rem 0 .1rem; border-bottom: 3px solid #FFFFFF; margin-bottom: .4rem;
}}

/* Section menu: each section is a soccer ball; picking one makes a cleat kick it */
[data-testid="stSidebar"] [data-testid="stRadio"] label[data-baseweb="radio"] > div:first-child {{
  display: none;
}}
[data-testid="stSidebar"] [data-testid="stRadio"] label[data-baseweb="radio"] {{
  position: relative; display: flex; align-items: center; gap: .6rem;
  padding: .55rem .4rem .55rem .2rem; margin: .1rem 0; border-radius: 8px;
  cursor: pointer; transition: background .2s;
}}
[data-testid="stSidebar"] [data-testid="stRadio"] label[data-baseweb="radio"]:hover {{
  background: rgba(255,255,255,.14);
}}
[data-testid="stSidebar"] [data-testid="stRadio"] label[data-baseweb="radio"]::before {{
  content: "\\26BD"; font-size: 1.5rem; line-height: 1; display: inline-block;
  filter: grayscale(.2); transition: transform .25s;
}}
[data-testid="stSidebar"] [data-testid="stRadio"] label[data-baseweb="radio"]:hover::before {{
  transform: rotate(40deg) scale(1.1);
}}
[data-testid="stSidebar"] [data-testid="stRadio"] label[data-baseweb="radio"]:has(input:checked) {{
  background: rgba(255,255,255,.22); font-weight: 800;
  box-shadow: inset 4px 0 0 #FFFFFF;
}}
[data-testid="stSidebar"] [data-testid="stRadio"] label[data-baseweb="radio"]:has(input:checked)::before {{
  animation: lfc-ball .9s cubic-bezier(.2,.7,.3,1) 1;
}}
/* The cleat swings in from the left, strikes, and the ball rolls out and back */
[data-testid="stSidebar"] [data-testid="stRadio"] label[data-baseweb="radio"]:has(input:checked)::after {{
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
  60%  {{ transform: translateX(1.8rem) translateY(-.5rem) rotate(300deg); }}
  80%  {{ transform: translateX(.9rem) translateY(0) rotate(520deg); }}
  100% {{ transform: translateX(0) rotate(720deg); }}
}}
@media (prefers-reduced-motion: reduce) {{
  [data-testid="stSidebar"] [data-testid="stRadio"] label::before,
  [data-testid="stSidebar"] [data-testid="stRadio"] label::after {{ animation: none !important; }}
}}
</style>
"""


def apply() -> None:
    """Inject the look and draw the sidebar header. Call once, after set_page_config."""
    st.markdown(_CSS, unsafe_allow_html=True)
    if LOGO_PATH.exists():
        st.sidebar.image(str(LOGO_PATH), width=96)
    st.sidebar.markdown('<div class="lfc-wordmark">LIVERPOOL FC</div>', unsafe_allow_html=True)
