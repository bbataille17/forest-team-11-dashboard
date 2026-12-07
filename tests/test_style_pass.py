"""Issue #32 style-rule pass checks."""

import pandas as pd

from dashboard import charts


def test_ratings_and_gaps_use_two_decimal_precision():
    assert charts.fmt(72.0, "number") == "72.00"
    assert charts.fmt(-12.0, "number") == "-12.00"


def test_points_per_match_and_slopes_use_three_decimal_precision():
    assert charts.fmt(1.542, "ratio") == "1.542"


def test_gap_and_ranked_bars_start_at_zero():
    gaps = pd.DataFrame({"label": ["A", "B"], "value": [-12.0, 3.0]})
    gap_fig = charts.gap_bar(gaps, "label", "value", kind="number")
    assert gap_fig.layout.xaxis.rangemode == "tozero" or gap_fig.layout.xaxis.range is not None

    ranked = pd.DataFrame({"label": ["A", "B"], "value": [1.542, 1.365]})
    ranked_fig = charts.ranked_bar(ranked, "label", "value", kind="ratio")
    assert ranked_fig.layout.xaxis.rangemode == "tozero"
