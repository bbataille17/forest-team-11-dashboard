"""AC-21: first visits are fast enough. The heavy position-rating query runs once and is shared."""

import pandas as pd

from dashboard import metrics


def test_ac21_heavy_rating_query_runs_once_for_every_metric_that_needs_it(engine, monkeypatch):
    calls = []
    real = metrics._position_group_rating_query
    monkeypatch.setattr(metrics, "_position_group_rating_query", lambda e: calls.append(1) or real(e))
    metrics._RATING_CACHE.clear()
    metrics.rating_points_slope(engine)
    metrics.top_four_benchmark(engine)
    metrics.package_value(engine)
    metrics.pass_on_list(engine, "midfielder")
    assert len(calls) == 1


def test_ac21_shared_ratings_equal_a_fresh_query(engine):
    metrics._RATING_CACHE.clear()
    fresh = metrics._position_group_rating_query(engine)
    shared = metrics.position_group_rating(engine)
    pd.testing.assert_frame_equal(fresh, shared)


def test_ac21_changing_a_returned_table_does_not_change_the_next_answer(engine):
    metrics._RATING_CACHE.clear()
    first = metrics.position_group_rating(engine)
    first["rating"] = -1.0
    again = metrics.position_group_rating(engine)
    assert (again["rating"] != -1.0).all()
