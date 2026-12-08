"""The look holds: chart colors are colorblind-safe and distinct, gap bars can share a scale,
and the page keeps content off the speckled background. No database needed."""

import colorsys
from urllib.parse import unquote

import pandas as pd

from dashboard import charts, theme


def _hue_and_light(hex_color: str) -> tuple[float, float]:
    r, g, b = (int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5))
    h, l, _ = colorsys.rgb_to_hls(r, g, b)
    return h, l


def test_chart_colors_avoid_red_and_green():
    for color in (charts.ACCENT, charts.NEGATIVE, charts.NEUTRAL):
        hue, _ = _hue_and_light(color)
        assert not (hue < 0.04 or hue > 0.96), f"{color} reads as red"
        assert not (0.2 < hue < 0.45), f"{color} reads as green"


def _luminance(hex_color: str) -> float:
    """Relative brightness as WCAG defines it (0 black, 1 white)."""
    def channel(c: float) -> float:
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (channel(int(hex_color[i:i + 2], 16) / 255) for i in (1, 3, 5))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def test_chart_colors_stand_out_on_the_red_card():
    """Every chart color reads against the deep-red card behind it (WCAG contrast over 4.5)."""
    card = _luminance(charts.CARD)
    for color in (charts.ACCENT, charts.NEGATIVE, charts.NEUTRAL):
        assert (_luminance(color) + 0.05) / (card + 0.05) > 4.5, color


def test_accent_and_shortfall_differ_in_hue():
    """Gold against sky blue sits on the blue-yellow axis that red/green colorblindness keeps."""
    gold, _ = _hue_and_light(charts.ACCENT)
    blue, _ = _hue_and_light(charts.NEGATIVE)
    assert abs(gold - blue) > 0.3


def test_gap_bar_shared_scale_keeps_a_small_gap_small():
    one = pd.DataFrame({"label": ["Forwards"], "gap": [-0.83]})
    alone = charts.gap_bar(one, "label", "gap")
    shared = charts.gap_bar(one, "label", "gap", value_range=(-2.16, 0.0))
    assert shared.layout.xaxis.range[0] < alone.layout.xaxis.range[0]
    assert shared.layout.xaxis.range[0] <= -2.16


def test_page_is_a_pitch_behind_red_boxes():
    css = unquote(theme._CSS)  # the pitch drawing is stored URL-encoded
    for part in ("2A8239",        # green pitch
                 "x1='52.5'",     # halfway line
                 "r='9.15'",      # centre circle and penalty arcs
                 "height='40.32'",  # penalty area
                 "height='18.32'"):  # six-yard box
        assert part in css, part
    assert "lfcbox_" in css and charts.CLUB_RED in css  # every block is a red box
    assert "stMetric" in css and "font-weight: 800" in css  # bold tile type


def test_crest_sits_beside_the_club_name(tmp_path, monkeypatch):
    logo = tmp_path / "logo.png"
    logo.write_bytes(b"png")
    monkeypatch.setattr(theme, "LOGO_PATH", logo)
    html = theme._brand()
    assert "LIVERPOOL" in html and html.index("lfc-crest") < html.index("lfc-wordmark")


def test_no_ball_placeholder_without_a_crest(tmp_path, monkeypatch):
    monkeypatch.setattr(theme, "LOGO_PATH", tmp_path / "missing.png")
    html = theme._brand()
    assert "LIVERPOOL" in html and "9917" not in html and "lfc-crest" not in html
