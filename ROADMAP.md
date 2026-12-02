# Roadmap

Phases in critical-path order: each one needs the one before it. Every task
is a GitHub Issue small enough to finish in one fresh session, with its
acceptance criteria and the tests that prove it.

| Phase | Goal | Issues |
|---|---|---|
| 1. Data connection | The app reads the team's database, locally and on Community Cloud | |
| 2. Data layer | Every metric in the spec has a tested function in `dashboard/metrics.py` | |
| 3. Views | Each stakeholder question has a screen section that answers it, built as `design.md` draws it | |
| 4. Filters | The interactions the spec lists work, and the numbers still reconcile | |
| 5. Polish and deploy | The app follows every rule in `design.md`; `mockup.py` is gone; the live app link is in the README | |
| 6. Make it yours | The team makes the dashboard its own, starting from a cover page; every test still passes. | |

## Critical path

<Which Issues block which; filled in from the spec.>

---

## Dashboard review

When the dashboard is finished, a Pitch Lead (or the Pitch Lead side-quest holder) runs the final review. Each fix
becomes a GitHub Issue labeled `phase-1` through `phase-6`, for the phase it
belongs to, and each review adds one line below.

<Filled in by /dashkit:review-dashboard: one line per review, "- YYYY-MM-DD: fixes in #n, #n".>

---

## Task draft

| # | Phase | Task | AC IDs | Tests that prove it | Depends on | Assignee | Issue |
|---|---|---|---|---|---|---|---|
| T1 | 1 | Database connection works locally | task criteria | none new; suite green | none | bbataille17 | #5 |
| T2 | 1 | Hello-world deploy on Community Cloud | task criteria | none new; suite green | T1 | bbataille17 | #6 |
| T3 | 2 | M1, M2: final table, points per match | AC-1, AC-2 (table rows) | `test_ac1_pl_2015_16_table_reconciles`, `test_ac2_pl_2013_14_table_reconciles` | T1 | bbataille17 | #7 |
| T4 | 2 | M3: top-four gap | AC-1, AC-2, AC-3 | `test_ac1_gap_2015_16`, `test_ac2_gap_2013_14`, `test_ac3_points_trend_8_seasons` | T3 | bbataille17 | #8 |
| T5 | 2 | M4, M5: style rating and gap | AC-4, AC-5, AC-7 | `test_ac4_style_gap_liverpool_2015_16`, `test_ac5_style_starts_2010_11`, `test_ac7_top_four_vs_rest_style` | T3 | bbataille17 | #9 |
| T6 | 2 | M6: style class results | AC-8, AC-9, AC-10 | `test_ac8_buildup_passing_classes`, `test_ac9_shooting_classes_too_few`, `test_ac10_liverpool_class_gap` | T5 | bbataille17 | #10 |
| T7 | 2 | M7, M8, M9: player rating on the day, position group, group rating | AC-6 (Liverpool's three ratings) | `test_ac6_liverpool_group_ratings_reconcile` | T3 | bbataille17 | #11 |
| T8 | 2 | M10: rating-to-points slope | AC-11 | `test_ac11_slopes_and_correlations` | T3, T7 | bbataille17 | #12 |
| T9 | 2 | M11: top-four benchmark | AC-6 (benchmarks), AC-13 | `test_ac6_top_four_benchmarks`, `test_ac13_benchmarks_160_team_seasons` | T3, T7 | jmprc12 | #13 |
| T10 | 2 | M12: attribute gap | AC-12 | `test_ac12_key_skill_gaps` | T7 | ArhamAhanaf | #14 |
| T11 | 2 | M13: age and potential | AC-14 | `test_ac14_age_potential_top_four_vs_rest` | T7 | jcurrietodd | #15 |
| T12 | 2 | M14: package value | AC-15 | `test_ac15_package_values_and_largest` | T8, T9 | jmprc12 | #16 |
| T13 | 2 | M15, M16: player profile and fit score | AC-18 (1,500 players, group counts, 10+ starts) | `test_ac18_profile_counts_and_min_starts` | T7, T9, T10 | jcurrietodd | #17 |
| T14 | 2 | M17, M18: shortlist and pass-on flag | AC-17, AC-18 (age cap), AC-19, AC-20 | `test_ac17_top_of_shortlist_per_group`, `test_ac18_max_age_22`, `test_ac19_pass_on_counts`, `test_ac20_every_row_has_reason` | T13 | jmprc12 | #18 |
| T15 | 3 | Screen 1 shell, tiles and Q1 (gap line) | AC-1, AC-2, AC-3 | `test_ac1_screen1_tiles_2015_16`, `test_ac2_screen1_2013_14`, `test_ac3_screen1_trend_rows` | T2, T4 | ArhamAhanaf | #19 |
| T16 | 3 | Screen 1 Q2 (style bars), Q3 (position bars) | AC-4, AC-6 | `test_ac4_screen1_style_bars`, `test_ac6_screen1_position_bars` | T15, T5, T9 | jcurrietodd | #20 |
| T17 | 3 | Screen 2 tiles and Q4 (style edge bars) | AC-7 | `test_ac7_screen2_style_edge` | T15, T5 | ArhamAhanaf | #21 |
| T18 | 3 | Screen 2 Q5, Q6 (class tables) | AC-8, AC-9, AC-10 | `test_ac8_screen2_buildup_table`, `test_ac9_screen2_too_few_teams`, `test_ac10_screen2_liverpool_class` | T17, T6 | jcurrietodd | #22 |
| T19 | 3 | Screen 3 tiles, Q7 (slopes), Q8 (skill gap) | AC-11, AC-12 | `test_ac11_screen3_slopes`, `test_ac12_screen3_skill_gaps` | T15, T8, T9, T10 | ArhamAhanaf | #23 |
| T20 | 3 | Screen 3 Q9 (benchmark table), Q10 (age and potential) | AC-13, AC-14 | `test_ac13_screen3_benchmarks`, `test_ac14_screen3_age_potential` | T19, T11 | jcurrietodd | #24 |
| T21 | 3 | Screen 4 tiles and Q11 (package bars, assumptions) | AC-15, AC-16 | `test_ac15_screen4_packages`, `test_ac16_screen4_assumptions_shown` | T15, T12 | ArhamAhanaf | #25 |
| T22 | 3 | Screen 4 Q12 (shortlist) | AC-17, AC-18 | `test_ac17_screen4_shortlist_first_rows`, `test_ac18_screen4_player_count` | T21, T14 | jcurrietodd | #26 |
| T23 | 3 | Screen 4 Q13 (pass-on list) | AC-19, AC-20 | `test_ac19_screen4_pass_on_counts`, `test_ac20_screen4_reasons` | T22 | ArhamAhanaf | #27 |
| T24 | 4 | Season-range filter and the "2010/11 onward" note (Screens 1 to 3) | AC-3, AC-5 | `test_ac3_full_range_default`, `test_ac5_note_when_range_starts_early` | T16, T18, T20 | jcurrietodd | #28 |
| T25 | 4 | Position-group filter on Screen 3 | AC-12 | `test_ac12_group_filter_changes_tiles_and_q8` | T20 | jmprc12 | #29 |
| T26 | 4 | Position, max-age and min-potential filters on Screen 4 (package figure ignores them) | AC-17, AC-18, AC-19 | `test_ac17_group_filter`, `test_ac18_age_filter_22`, `test_ac19_pass_on_follows_group` | T23 | jmprc12 | #30 |
| T27 | 4 | Caching and 30-second limit on every loader | AC-21 | `test_ac21_loaders_cached_and_under_30s` | T24, T25, T26 | jmprc12 | #31 |
| T28 | 5 | Style-rule pass (number formats, colors, words, "nothing to show") | task criteria | none new; suite green | T27 | jmprc12 | #32 |
| T29 | 5 | No mockup file left, live link in README, final deploy | task criteria | none new; suite green | T28 | ArhamAhanaf | #33 |
| T30 | 6 | Make it yours | task criteria | new numbers get a reconciliation test; suite green | T28, T29 | ArhamAhanaf | #34 |
