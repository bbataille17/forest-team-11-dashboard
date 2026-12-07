"""M14: package value (extra points per season for each signing package)."""

import pytest

from dashboard import metrics

# group -> (signings k, starters n), as the spec's M14 row defines them
PACKAGES = {"forward": (1, 2), "midfielder": (2, 4), "defender": (4, 4)}


@pytest.fixture(scope="module")
def packages(engine):
    return metrics.package_value(engine)


def _row(packages, group):
    rows = packages[packages.position_group == group]
    assert len(rows) == 1
    return rows.iloc[0]


def test_ac15_package_values_and_largest(packages):
    """Two midfielders +3.28, a back line +1.69, one forward +1.06 (to 0.1);
    the midfield package is the only one marked largest."""
    assert _row(packages, "midfielder").extra_points == pytest.approx(3.28, abs=0.05)
    assert _row(packages, "defender").extra_points == pytest.approx(1.69, abs=0.05)
    assert _row(packages, "forward").extra_points == pytest.approx(1.06, abs=0.05)
    assert list(packages[packages.largest].position_group) == ["midfielder"]


def test_m14_one_row_per_package(packages):
    assert sorted(packages.position_group) == ["defender", "forward", "midfielder"]
    for group, (k, n) in PACKAGES.items():
        row = _row(packages, group)
        assert (row.signings, row.starters) == (k, n)


def test_m14_package_value_reconciles_to_slope_and_benchmark(engine, packages):
    """Rebuild each figure from the slope (M10) and the benchmark and Liverpool
    rating (M11), which have their own reconciliation tests."""
    slope = metrics.rating_points_slope(engine).set_index("position_group").slope
    bench = metrics.top_four_benchmark(engine).set_index("position_group")
    for group, (k, n) in PACKAGES.items():
        expected = slope[group] * 38 * (k / n) * (
            bench.loc[group, "benchmark"] - bench.loc[group, "liverpool"]
        )
        assert _row(packages, group).extra_points == pytest.approx(expected, abs=1e-6)


def test_m14_viewer_signing_rating_replaces_the_benchmark(engine):
    """A chosen signing rating is the target for every package."""
    chosen = 82.0
    slope = metrics.rating_points_slope(engine).set_index("position_group").slope
    liverpool = metrics.top_four_benchmark(engine).set_index("position_group").liverpool
    result = metrics.package_value(engine, signing_rating=chosen)
    for group, (k, n) in PACKAGES.items():
        expected = slope[group] * 38 * (k / n) * (chosen - liverpool[group])
        row = _row(result, group)
        assert row.target == pytest.approx(chosen)
        assert row.extra_points == pytest.approx(expected, abs=1e-6)


def test_m14_packages_are_ranked_largest_first(packages):
    """Screen 4 shows the largest package on top."""
    assert list(packages.extra_points) == sorted(packages.extra_points, reverse=True)
    assert packages.iloc[0].position_group == "midfielder"


def test_m14_no_package_is_largest_when_none_adds_points(engine):
    """A signing rating below Liverpool's own leaves every package at zero or less,
    so none is marked as the one to fund."""
    result = metrics.package_value(engine, signing_rating=1.0)
    assert (result.extra_points < 0).all()
    assert not result.largest.any()
