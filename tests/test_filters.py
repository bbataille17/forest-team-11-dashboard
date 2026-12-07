"""Acceptance tests for season-range filtering (Issue #28)."""

from dashboard import charts


def test_ac3_full_range_default():
    seasons = [f"{year}/{year + 1}" for year in range(2008, 2016)]
    selected = charts.filter_seasons(seasons, seasons[0], seasons[-1])
    assert len(selected) == 8
    assert selected == seasons


def test_ac5_note_when_range_starts_early():
    note = charts.style_range_note("2008/2009", "2015/2016")
    assert "2010/11 onward" in note

    note = charts.style_range_note("2012/2013", "2015/2016")
    assert note == ""
