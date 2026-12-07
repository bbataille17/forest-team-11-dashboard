"""Acceptance tests for Screen 2 style class tables (Issue #22)."""

import pandas as pd

from dashboard import charts


def test_ac8_ac9_ac10_screen2_style_classes():
    classes = pd.DataFrame([
        {"style": "buildupplaypassingclass", "class": "Short", "points_per_match": 1.542, "team_seasons": 60, "too_few": False},
        {"style": "buildupplaypassingclass", "class": "Mixed", "points_per_match": 1.365, "team_seasons": 489, "too_few": False},
        {"style": "buildupplaypassingclass", "class": "Long", "points_per_match": 1.208, "team_seasons": 37, "too_few": False},
        {"style": "chancecreationshootingclass", "class": "Lots", "points_per_match": 1.578, "team_seasons": 95, "too_few": False},
        {"style": "chancecreationshootingclass", "class": "Normal", "points_per_match": 1.331, "team_seasons": 482, "too_few": False},
        {"style": "chancecreationshootingclass", "class": "Little", "points_per_match": 0.0, "team_seasons": 9, "too_few": True},
    ])
    lfc = pd.DataFrame([
        {"style": "buildupplaypassingclass", "class": "Short", "best_class": "Short", "gap": 0.0},
        {"style": "chancecreationshootingclass", "class": "Normal", "best_class": "Lots", "gap": 0.247},
    ])

    class_table, lfc_table, headline = charts.prepare_screen2_style_classes(classes, lfc)
    assert list(class_table[class_table["style"] == "buildupplaypassingclass"].points_per_match)[:3] == [1.542, 1.365, 1.208]
    assert class_table[(class_table["class"] == "Little")].iloc[0].team_seasons == 9
    assert class_table[(class_table["class"] == "Little")].iloc[0].display_value == "too few teams"
    assert lfc_table.set_index("style").loc["buildupplaypassingclass", "gap"] == 0.0
    assert lfc_table.set_index("style").loc["chancecreationshootingclass", "gap"] == 0.247
    assert "Liverpool are in the best class on build-up passing" in headline
