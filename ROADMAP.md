# Roadmap

Phases in critical-path order: each one needs the one before it. Every task
is a GitHub Issue small enough to finish in one fresh session, with its
acceptance criteria and the tests that prove it.

| Phase | Goal | Issues |
|---|---|---|
| 1. Data connection | The app reads the team's database, locally and on Community Cloud | #5, #6 |
| 2. Data layer | Every metric in the spec has a tested function in `dashboard/metrics.py` | #7 to #18 |
| 3. Views | Each stakeholder question has a screen section that answers it, built as `design.md` draws it | #19 to #27 |
| 4. Filters | The interactions the spec lists work, and the numbers still reconcile | #28 to #31 |
| 5. Polish and deploy | The app follows every rule in `design.md`; `mockup.py` is gone; the live app link is in the README | #32, #33 |
| 6. Make it yours | The team makes the dashboard its own, starting from a cover page; every test still passes. | #34 |

## Critical path

Each phase needs the one before it. Within them:

- **Longest chain (the one that sets the finish date):** #5 connection, then #7 league tables, then #11 player ratings by position, then #13 (benchmark), then #16 (package value) and #17, #18 (player profile, shortlist and pass-on flag), which both feed Screen 4, then #25 package comparison and #26 shortlist, then #27 pass-on list, then #30 Screen 4 filters, then #31 caching, then #32 style pass, then #33 final deploy, then #34 Make it yours.
- **#5 blocks** #6 and #7. **#7 blocks** #8, #9 and #11. **#9 blocks** #10.
- **#11 (positions) blocks** #12, #13, #14, #15 and #17: it is the biggest single hold-up in the data layer.
- **#17 blocks** #18 (shortlist and pass-on flag).
- **#6 (hello-world deploy) and #8 (top-four gap) block** #19, the Screen 1 shell. **#19 blocks** every other screen: #20, #21, #23, #25.
- **#20, #22, #24 (Screens 1 to 3 views) block** the filters #28; **#24 blocks** #29; **#27 blocks** #30.
- **#28, #29, #30 block** #31 (caching). **#31 blocks** #32; **#32 blocks** #33; **#32 and #33 block** #34.

---

## Dashboard review

When the dashboard is finished, a Pitch Lead (or the Pitch Lead side-quest holder) runs the final review. Each fix
becomes a GitHub Issue labeled `phase-1` through `phase-6`, for the phase it
belongs to, and each review adds one line below.

<Filled in by /dashkit:review-dashboard: one line per review, "- YYYY-MM-DD: fixes in #n, #n".>

