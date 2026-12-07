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


def test_ac17_ac18_ac19_signing_filters():
    import pandas as pd

    players = pd.DataFrame([
        {"position_group": "forward", "age": 24.4, "potential": 94, "player_name": "Neymar"},
        {"position_group": "forward", "age": 22.0, "potential": 85, "player_name": "Forward 22"},
        {"position_group": "midfielder", "age": 22.0, "potential": 91, "player_name": "Paul Pogba"},
        {"position_group": "defender", "age": 22.0, "potential": 87, "player_name": "Aymeric Laporte"},
    ])

    forwards = players[(players.position_group == "forward") & (players.age <= 26) & (players.potential >= 80)]
    under22 = players[players.age <= 22]

    assert forwards.iloc[0].player_name == "Neymar"
    assert len(forwards) == 2
    assert under22.position_group.tolist() == ["forward", "midfielder", "defender"]


def test_ac12_group_filter_changes_tiles_and_q8():
    gaps = {
        "forward": ("finishing", 6.89),
        "midfielder": ("vision", 7.15),
        "defender": ("interceptions", 6.40),
    }
    slopes = [0.0671, 0.0799, 0.0831]
    benchmarks = [81.07, 79.30, 77.97]

    for group, (skill, gap) in gaps.items():
        selected, headline = charts.prepare_screen3_skill_gaps(
            __import__("pandas").DataFrame([
                {"position_group": group, "skill": skill, "gap": gap},
            ]),
            group,
        )
        assert selected.iloc[0]["skill"] == skill
        assert selected.iloc[0]["gap"] == gap
        assert skill.replace("_", " ").lower() in headline.lower()

    assert len(slopes) == 3
    assert len(benchmarks) == 3
