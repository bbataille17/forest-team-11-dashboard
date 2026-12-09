# Dashboard spec

## Stakeholder and decision

**Reader:** Brendan Rodgers, Sporting Director, Liverpool FC.

**When he uses it:** he opens it before the end-of-season review with the manager and the owners, and uses it in the room.

**Decision:** which one signing package to fund this summer (2016): one new forward, two midfielders, or a new back line. Budget allows only one of the three. The goal is the best shot at a top-four finish and the Champions League in 2016-17, after finishing 8th.

**Data window:** Liverpool's league and the other top European leagues, 2008/09 to 2015/16.

**Style:** easy and simple, a tool for making calls.

## Framed questions

Each brief question is split into answerable questions. Numbers run in one sequence. "Top four" means the four highest-placed teams in a league season. Seasons run 2008/09 to 2015/16.

**Brief question 1: Where do we fall short of the top-four teams, and what strengths should we keep?**

1. In each Premier League season, how far was Liverpool behind the average top-four team in points, goals scored and goals conceded?
2. On each team-style rating (build-up speed, passing, chance creation, defensive pressure and so on), where is Liverpool below the top-four average, and where above?
3. By position group (forwards, midfielders, defenders), how does Liverpool's average player rating compare with the top-four average?

**Brief question 2: What styles of play have the most successful teams used, and should we change our approach?**

4. Across the leagues, which team-style ratings are highest among top-four finishers compared with the rest?
5. When teams are grouped by the style classes in the data (for example fast or slow build-up, high or low pressure), which groups earn the most points per match?
6. Which style group does Liverpool sit in, and how far is that from the best-performing group?

**Brief question 3: What kind of players make the biggest difference to winning, and in which positions?**

7. For forwards, midfielders and defenders separately, how much do team points per match rise as the average player rating of that position group rises?
8. Within each position group, which player attributes (for example finishing, passing, tackling) differ most between top-four teams and the rest?
9. What average rating does a top-four team typically field at each position group?
10. Do top-four teams field older or younger players, or players with higher potential, than the rest?

**Brief question 4: Which players should we go after, and which should we pass on? (One package only: a forward, two midfielders, or a back line.)**

11. If Liverpool raised the forward line, the midfield or the back line to the top-four average rating, how many extra points per season would each package be worth?
12. For a chosen position group, which players across the leagues have the highest ratings on the attributes that matter, filtered by age and potential?
13. For a chosen position group, which highly rated players have a weak spot on the key attributes, or a falling rating over recent years?

Note: the database has no transfer fees or wages, so questions 12 and 13 judge quality and fit only, not value for money (see Out of scope).

## Metric definitions

Scope for every metric: the big five leagues (England Premier League id 1729, Spain 21518, Germany 7809, Italy 10257, France 4769), seasons 2008/09 to 2015/16, unless a row says otherwise. Liverpool is `team_api_id` 8650. Style metrics use 2010/11 to 2015/16 only, because `team_attributes` starts in February 2010.

| ID | Metric | Formula | Granularity | Filters | Source |
|---|---|---|---|---|---|
| M1 | Final table | Points = 3 per win, 1 per draw, 0 per loss, summed over home and away matches. Goals for (GF), goals against (GA), goal difference (GD). Position = rank by points, then GD, then GF. Top four = position 1 to 4. | One row per team per league-season | Big five, all seasons | `match`: league_id, season, home_team_api_id, away_team_api_id, home_team_goal, away_team_goal |
| M2 | Points per match | M1 points / matches played | One row per team per league-season | As M1 | `match` |
| M3 | Top-four gap | Liverpool's M1 value (points, GF, GA) minus the average of the four top-four teams' values in the same season | One row per season per measure | Premier League only, 2008/09 to 2015/16 | `match` |
| M4 | Team style rating | Value of each rating from the most recent record on or before the season's first match: buildupplayspeed, buildupplaypassing, chancecreationpassing, chancecreationcrossing, chancecreationshooting, defencepressure, defenceaggression, defenceteamwidth. Build-up dribbling is left out (969 of 1,458 values are empty). | One row per team per season per rating | 2010/11 to 2015/16; a team with no record on or before the season start (1 team each in 2014/15 and 2015/16) is left out of style figures | `team_attributes`: team_api_id, date and the columns above; `match`: date |
| M5 | Style gap | For Liverpool: Liverpool's M4 minus the average M4 of the season's top-four teams (Premier League). For the league-wide view: average M4 of top-four teams minus average M4 of all other teams (big five). | One row per rating | As M4 | `team_attributes`, `match` |
| M6 | Style class results | Average M2 of team-seasons in each class of: buildupplayspeedclass, buildupplaypassingclass, chancecreationpassingclass, chancecreationshootingclass, defencepressureclass, defenceaggressionclass. Liverpool's class is read from the same record as M4. | One row per class column per class value | As M4; a class value with fewer than 10 team-seasons is marked "too few teams" | `team_attributes`: the class columns; `match` |
| M7 | Player rating on the day | The player's `overall_rating` from the most recent record on or before the match date | One row per player per match started | Starters only (players 1 to 11, home and away) | `player_attributes`: player_api_id, date, overall_rating; `match`: home_player_1 to 11, away_player_1 to 11, date |
| M8 | Position group | From the lineup row coordinate y: 1 = goalkeeper, 2 to 4 = defender, 5 to 8 = midfielder, 9 to 11 = forward | One row per player per match started | Lineup rows with a missing y are skipped | `match`: home_player_y1 to 11, away_player_y1 to 11 |
| M9 | Position group rating | For each match and side: the average M7 of the starters in the group. Then the average across the team's matches in the season. | One row per team per season per group (defender, midfielder, forward; goalkeeper kept for reference) | A team's side of a match with fewer than 11 starters that have a position and a rating is skipped (971 of 29,170 sides, 3.3%, in the big five) | `match`, `player_attributes` |
| M10 | Rating-to-points slope | Regression slope of M2 (y) on M9 (x), with the correlation, per group | One row per group | All big-five team-seasons 2008/09 to 2015/16 (784); defender, midfielder, forward | M2, M9 |
| M11 | Top-four benchmark | Average M9 across top-four team-seasons, per group, with Liverpool's 2015/16 M9 alongside | One row per group | Big five, all seasons for the benchmark | M1, M9 |
| M12 | Attribute gap | Average of each key skill among starters of top-four teams minus the average among starters of all other teams, from the record used for M7. Key skills by group: forward = finishing, shot_power, positioning, ball_control, dribbling; midfielder = short_passing, long_passing, vision, ball_control, stamina; defender = marking, standing_tackle, interceptions, heading_accuracy, strength. | One row per group per key skill (15 rows) | Defender, midfielder, forward | `player_attributes` skill columns, `match` |
| M13 | Age and potential | Age = (match date minus birthday) / 365.25. Potential from the record used for M7. Each averaged over starters per team-season, then top-four versus the rest. | One row per team per season | Records with a missing potential are left out (836 of 183,978) | `player`: birthday; `player_attributes`: potential; `match` |
| M14 | Package value | Extra points per season = slope (M10) x 38 x (k / n) x (target minus Liverpool's 2015/16 M9). Forward: k=1, n=2. Midfield: k=2, n=4. Back line: k=4, n=4. Target = top-four benchmark (M11) unless the viewer sets a signing rating. | One row per package | Liverpool, 2015/16 | M9, M10, M11 |
| M15 | Player profile | For each player: position group (the most common M8 over his 2015/16 starts), club, latest rating, potential and skill attributes (latest record on or before 2016-07-07), age on 1 July 2016 | One row per player | Players with at least 10 starts in the big five in 2015/16 | `match`, `player`, `player_attributes`, `team` |
| M16 | Fit score | Average of the player's M15 values on the five key skills of his group (the M12 list) | One row per player | As M15 | M12, M15 |
| M17 | Shortlist | M15 players in the chosen group, ranked by M16, shown with rating, age, potential | One row per player | Group chosen by the viewer; maximum age and minimum potential chosen by the viewer | M15, M16 |
| M18 | Pass-on flag | A player rated at or above his group's M11 benchmark who also meets one of: his rating fell by 1 or more points against the record at least 12 months earlier, or his M16 is in the bottom third of his group (at or below the group's one-third cut-off). The earlier record is the player's latest record with a rating on or before 2015-07-07. The reason is shown. | One row per player | As M15 | M11, M15, M16, `player_attributes` |

Assumptions behind M14: a new signing is rated at the benchmark (or the viewer's chosen rating), he replaces a starter of average quality for Liverpool in that group, and the link between rating and points is a straight line.

## Data sources

Every table and column below was confirmed with a read-only query. The big five have 14,585 matches (29,170 team-sides); 971 sides lack a full set of 11 starters with a position and a rating.

| Table | Columns used |
|---|---|
| `match` | id, league_id, season, date, home_team_api_id, away_team_api_id, home_team_goal, away_team_goal, home_player_1 to 11, away_player_1 to 11, home_player_y1 to 11, away_player_y1 to 11 |
| `team_attributes` | team_api_id, date, buildupplayspeed, buildupplaypassing, chancecreationpassing, chancecreationcrossing, chancecreationshooting, defencepressure, defenceaggression, defenceteamwidth, and the matching class columns (buildupplayspeedclass, buildupplaypassingclass, chancecreationpassingclass, chancecreationshootingclass, defencepressureclass, defenceaggressionclass) |
| `player_attributes` | player_api_id, date, overall_rating, potential, and the 14 key skill columns (finishing, shot_power, positioning, ball_control, dribbling, short_passing, long_passing, vision, stamina, marking, standing_tackle, interceptions, heading_accuracy, strength) |
| `player` | player_api_id, player_name, birthday |
| `team` | team_api_id, team_long_name |
| `league` | id, name |

Not used: possession (filled in for only 14,217 of about 26,000 matches, stored as text), betting odds, shots and cards.

## Screens and interactions

Four screens, one per question in Brendan's email, in his order. Each screen opens with a one-line takeaway, then the figures that support it. Filters pass values to the queries; there is no box for typing SQL.

### Screen 1: Where we fall short

Answers brief question 1.

| Framed question | What the screen shows | Metrics |
|---|---|---|
| 1 | Liverpool against the top-four average in points, goals scored and goals conceded, season by season, with the gap | M1, M3 |
| 2 | Each team-style rating: Liverpool against the top-four average, marked as below (fix) or above (keep) | M4, M5 |
| 3 | Liverpool's average rating by position group (forward, midfielder, defender) against the top-four average | M9, M11 |

Filters: season range (2008/09 to 2015/16; the style figures use only 2010/11 onward and say so on screen).

### Screen 2: Styles of play

Answers brief question 2.

| Framed question | What the screen shows | Metrics |
|---|---|---|
| 4 | Each style rating for top-four teams against the rest, across the big five | M4, M5 |
| 5 | Points per match for each style class (for example fast, balanced and slow build-up), with groups under 10 teams marked "too few teams" | M6 |
| 6 | Liverpool's class on each style, and how far that is from the best-performing class | M6 |

Filters: season range (2010/11 to 2015/16).

### Screen 3: Players that win

Answers brief question 3.

| Framed question | What the screen shows | Metrics |
|---|---|---|
| 7 | For the chosen position group, how team points per match rise with the group's average rating | M10 |
| 8 | For the chosen position group, the skill attributes that differ most between top-four teams and the rest | M12 |
| 9 | The rating a top-four team typically fields in each position group, with Liverpool's beside it | M11 |
| 10 | Average age and potential of top-four starters against the rest | M13 |

Filters: position group (forward, midfielder, defender); season range (2008/09 to 2015/16).

### Screen 4: Who to sign, who to pass on

Answers brief question 4. It opens with the package comparison, the figure that settles the one-package choice.

| Framed question | What the screen shows | Metrics |
|---|---|---|
| 11 | Extra points per season for each package (one forward, two midfielders, a new back line), with the assumptions stated beside the figure | M14 |
| 12 | A ranked shortlist for the chosen position group: player, club, rating, age, potential, fit score | M15, M16, M17 |
| 13 | A pass-on list for the chosen position group with the reason for each player | M15, M16, M18 |

Filters: position group; maximum age; minimum potential. The package comparison always uses Liverpool's 2015/16 squad and does not change with the filters.

## Acceptance criteria

Each criterion is checked by a test. Values were computed from the database on 2026-11-30; a test compares the dashboard figure with an independent SQL answer, so the numbers below are the expected result, not the method. Ratings and averages match to 0.05 unless a criterion says otherwise; points and goals match exactly.

- **AC-1** (question 1): Given the Premier League 2015/16 final table, when screen 1 shows that season, then Liverpool are 8th with 60 points, 63 goals scored and 50 conceded; the top-four average is 72.00 points, 68.25 scored and 37.00 conceded; and the gaps read -12.00, -5.25 and +13.00 (goals conceded, worse).
- **AC-2** (question 1): Given the season 2013/14, when screen 1 shows that season, then Liverpool are 2nd with 84 points, 101 scored and 50 conceded against a top-four average of 82.75, 85.50 and 38.75, so the points gap is +1.25 (ahead).
- **AC-3** (question 1): Given the season range 2008/09 to 2015/16, when screen 1 shows the points trend, then it has 8 rows, and Liverpool's points read 86, 63, 58, 52, 61, 84, 62, 60 in season order.
- **AC-4** (question 2): Given Premier League 2015/16, when screen 1 shows style ratings, then build-up speed reads Liverpool 71 against a top-four average of 55.50 (above, a strength to keep), and chance-creation crossing reads 41 against 56.25 (below, a shortfall to fix).
- **AC-5** (question 2): Given a season range that starts before 2010/11, when screen 1 or 2 shows style figures, then the style figures use only 2010/11 onward and a note on screen says so.
- **AC-6** (question 3): Given Liverpool 2015/16, when screen 1 shows position ratings, then forwards read 80.24, midfielders 77.14 and defenders 77.44, against top-four benchmarks of 81.07, 79.30 and 77.97.
- **AC-7** (question 4): Given the big five, 2010/11 to 2015/16 (586 team-seasons with a style record), when screen 2 compares top-four teams with the rest, then defensive pressure reads +3.80, chance-creation shooting +2.58 and build-up passing -4.47 (top four minus the rest).
- **AC-8** (question 5): Given build-up passing classes, when screen 2 shows points per match, then Short reads 1.542 (60 team-seasons), Mixed 1.365 (489) and Long 1.208 (37).
- **AC-9** (question 5): Given chance-creation shooting classes, when screen 2 shows points per match, then Lots reads 1.578 (95 team-seasons), Normal 1.331 (482), and Little (9 team-seasons) is marked "too few teams".
- **AC-10** (question 6): Given Liverpool 2015/16, when screen 2 shows Liverpool's class, then build-up passing is Short (the best-performing class, gap 0.000) and chance-creation shooting is Normal against a best class of Lots (gap 0.247 points per match).
- **AC-11** (question 7): Given all 784 big-five team-seasons, when screen 3 shows the rating-to-points link, then the slope in points per match per rating point reads 0.0671 for forwards, 0.0799 for midfielders and 0.0831 for defenders (to 0.001), with correlations 0.706, 0.754 and 0.741 (to 0.01).
- **AC-12** (question 8): Given the key skills, when screen 3 shows the top-four gap, then forward finishing reads +6.89 and shot power +5.03, midfielder vision +7.15 and stamina +3.63, defender interceptions +6.40 and strength +2.34 (to 0.05).
- **AC-13** (question 9): Given the big five across all seasons (160 top-four team-seasons), when screen 3 shows what a top-four team fields, then the benchmarks read 81.07 for forwards, 79.30 for midfielders and 77.97 for defenders.
- **AC-14** (question 10): Given the big five across all seasons, when screen 3 shows age and potential, then top-four starters average about 27.0 years against 27.1 for the rest, and potential about 83.0 against 77.5 (to 0.2).
- **AC-15** (question 11): Given Liverpool 2015/16 and the default signing rating (the top-four benchmark), when screen 4 shows the package comparison, then two midfielders read +3.28 points a season, a new back line +1.69 and one forward +1.06 (to 0.1), and the midfield package is marked as the largest.
- **AC-16** (question 11): Given the package comparison, when screen 4 shows it, then the three assumptions (signing rated at the benchmark, replaces an average starter, straight-line link) are shown beside the figure.
- **AC-17** (question 12): Given position group forward, maximum age 26 and minimum potential 80, when screen 4 shows the shortlist, then the first row is Neymar (FC Barcelona, rating 90, age 24.4, potential 94, fit 88.4). For midfielder it is Paul Pogba (Juventus, 86, 23.3, 91, 86.2); for defender it is Aymeric Laporte (Athletic Club de Bilbao, 83, 22.1, 87, 85.4).
- **AC-18** (question 12): Given no filters, when screen 4 counts the players profiled, then there are 1,500 (637 midfielders, 600 defenders, 263 forwards), every one with at least 10 starts in 2015/16, and setting a maximum age of 22 shows only players aged 22.0 or under.
- **AC-19** (question 13): Given no filters beyond the position group, when screen 4 shows the pass-on list, then it has 2 forwards (including Wayne Rooney), 22 midfielders (including Arjen Robben) and 22 defenders (including Vincent Kompany).
- **AC-20** (question 13): Given any pass-on list, when screen 4 shows it, then every player shows his reason: a rating that fell by 1 or more points, a fit score in the bottom third of his group, or both.
- **AC-21** (questions 1 to 13): Given any filter choice on any screen, when the screen loads, then every query finishes inside the server's 30-second limit and a repeat visit within 10 minutes is served from the cache.
- **AC-22** (question 12): Given a maximum age and minimum potential that leave no players for the chosen position group, when screen 4 loads, then it shows a short note instead of an error, and the shortlist and pass-on tables are replaced by that note.

## Out of scope

- **Transfer fees, wages and contracts.** The database has none, so the shortlist and pass-on list judge quality and fit, not value for money.
- **Goalkeepers.** They are not one of the three packages. Their rating is kept for reference only.
- **The smaller leagues.** Belgium, Netherlands, Portugal, Scotland, Poland and Switzerland are in the database but left out of every figure; the comparison uses the big five.
- **Possession, shots, cards and betting odds.** Possession is filled in for only about half of matches and is stored as text; the others do not answer Brendan's four questions.
- **Forecasts and newer data.** No prediction of next season's table, and nothing after the 2015/16 season. Package values are estimates from past seasons.
- **Typing queries.** Viewers choose values with filters only; there is no box for typing SQL.
