# Design

How the dashboard looks: each screen as drawn, and the style rules every
chart follows. `/dashkit:design` draws the screens from `spec.md` and builds
`mockup.py`; `/dashkit:review-dashboard` checks the finished app against this
file. The rules live in code in `dashboard/charts.py` and
`.streamlit/config.toml`; change a rule here and there together. Once the
dashboard is finished, the team makes the look its own in Make it yours
(`/dashkit:make-it-yours`).

---

## Screens

### Chart choices

Agreed by the team. Goalkeepers are not shown anywhere: the decision is one
forward, two midfielders, or a new back line, so every position view uses
forward, midfielder and defender only. Charts use the helpers in
`dashboard/charts.py`; "gap" is Liverpool minus the top-four average unless a
row says otherwise.

| Q | Screen | Chart | Why | Headline tiles for the screen |
|---|---|---|---|---|
| 1 | 1 Where we fall short | Line: Liverpool's gap to the top-four average, by season | Change over time | Points gap, goals-scored gap, goals-conceded gap for the latest season in the range, each against the top-four average |
| 2 | 1 | Horizontal bars of the gap per style rating, biggest shortfall on top; red below, accent color above | Ranked by size; says fix or keep | |
| 3 | 1 | Horizontal bars of the gap for forward, midfielder, defender | Ranked by size | |
| 4 | 2 Styles of play | Horizontal bars of top-four minus the rest, per style rating | Ranked by size | Biggest top-four style edge; number of styles where Liverpool is in the best class; Liverpool's biggest class gap |
| 5 | 2 | Table: style, class, points per match, team-seasons; "too few teams" under 10 | Exact values | |
| 6 | 2 | Table: Liverpool's class, best class, gap, per style | Exact values | |
| 7 | 3 Players that win | Horizontal bars of extra points per match for each rating point, for forward, midfielder, defender | Ranked by size; feeds the package figure | Top-four rating against Liverpool's for the chosen group; correlation; biggest skill gap |
| 8 | 3 | Horizontal bars of the top-four skill gap for the chosen group's five key skills | Ranked by size | |
| 9 | 3 | Table: top-four benchmark against Liverpool, per group | Exact values | |
| 10 | 3 | Table: age and potential, top four against the rest | Exact values | |
| 11 | 4 Who to sign | Horizontal bars of extra points per season: one forward, two midfielders, a new back line; largest on top | Ranked by size; settles the one-package choice | Extra points for each package against Liverpool's gap to 4th place |
| 12 | 4 | Table: shortlist ranked by fit score | Exact values | |
| 13 | 4 | Table: pass-on list with the reason | Exact values | |

### Screen drawings

Four screens, one per question in Brendan's email, in his order. Each opens
with the takeaway sentence and the headline tiles, then one section per
framed question. Every headline carries its number, computed from the data;
the sentences below show the shape with 2015/16 values. Goalkeepers appear
nowhere.

### Screen 1: Where we fall short

```
+-------------------+----------------------------------------------------+
| SIDEBAR           | In 2015/16 Liverpool finished 12 points behind the |
| Season range      | top-four average; goals conceded was the widest    |
| [2008/09-2015/16] | gap.                                               |
|                   |                                                    |
| Style figures use | [Points gap]   [Goals scored gap] [Goals conceded  |
| 2010/11 onward    |  -12.00 vs      -5.25 vs top-four  gap]            |
| (note)            |  top-four avg   average            +13.00 (worse)  |
|                   |                                                    |
|                   | Q1  Headline: "Liverpool finished 12 points behind |
|                   |     the top four in 2015/16"                       |
|                   |     Caption: metric, period, filters               |
|                   |     LINE: Liverpool's gap to the top-four average, |
|                   |     by season (switch: points / scored / conceded) |
|                   |                                                    |
|                   | Q2  Headline: "Build-up speed is a strength to     |
|                   |     keep; crossing is a shortfall to fix"          |
|                   |     BARS: gap per style rating, biggest shortfall  |
|                   |     on top. Red = below, accent = above            |
|                   |                                                    |
|                   | Q3  Headline: "Midfield is the widest rating gap   |
|                   |     to the top four"                               |
|                   |     BARS: gap for forward, midfielder, defender    |
+-------------------+----------------------------------------------------+
```

### Screen 2: Styles of play

```
+-------------------+----------------------------------------------------+
| SIDEBAR           | Top-four teams press harder and shoot more; Short  |
| Season range      | build-up passing earns the most points per match.  |
| [2010/11-2015/16] |                                                    |
|                   | [Biggest top-four  [Styles where Liverpool [Biggest|
|                   |  style edge         are in the best class   class  |
|                   |  Defensive pressure  x of 6                 gap]   |
|                   |  +3.80 vs the rest                          0.247] |
|                   |                                                    |
|                   | Q4  Headline: "Top-four teams press harder: +3.80" |
|                   |     BARS: top four minus the rest, per rating      |
|                   |                                                    |
|                   | Q5  Headline: "Short build-up earns 1.54 points a  |
|                   |     match against 1.21 for Long"                   |
|                   |     TABLE: style | class | points per match |      |
|                   |     team-seasons ("too few teams" under 10)        |
|                   |                                                    |
|                   | Q6  Headline: "Liverpool are in the best class on  |
|                   |     build-up passing, not on shooting"             |
|                   |     TABLE: style | Liverpool class | best class |   |
|                   |     gap                                            |
+-------------------+----------------------------------------------------+
```

### Screen 3: Players that win

```
+-------------------+----------------------------------------------------+
| SIDEBAR           | Defenders and midfielders turn rating into points  |
| Position group    | fastest, and top-four teams field higher-rated     |
| (o) Forward       | players in every group.                            |
| ( ) Midfielder    |                                                    |
| ( ) Defender      | [Top-four rating  [Correlation,   [Biggest skill   |
| Season range      |  vs Liverpool,     chosen group]   gap, chosen     |
| [2008/09-2015/16] |  chosen group]      0.71            group]         |
|                   |  81.07 vs 80.24                    Finishing +6.89 |
|                   |                                                    |
|                   | Q7  Headline: "Each rating point is worth 0.08     |
|                   |     points a match for defenders, 0.07 for         |
|                   |     forwards"                                      |
|                   |     BARS: points per match per rating point,       |
|                   |     3 groups (ignores the group filter)           |
|                   |                                                    |
|                   | Q8  Headline: "Top-four forwards finish better:    |
|                   |     +6.89"  (follows the group filter)             |
|                   |     BARS: top-four skill gap, 5 key skills         |
|                   |                                                    |
|                   | Q9  Headline: "A top-four team fields 81.1 up      |
|                   |     front; Liverpool 80.2"                         |
|                   |     TABLE: group | top-four benchmark | Liverpool  |
|                   |                                                    |
|                   | Q10 Headline: "Top-four starters are no younger,   |
|                   |     but have higher potential"                     |
|                   |     TABLE: age, potential | top four | the rest    |
+-------------------+----------------------------------------------------+
```

### Screen 4: Who to sign, who to pass on

```
+-------------------+----------------------------------------------------+
| SIDEBAR           | Two midfielders is the best use of the one         |
| Position group    | signing: about 3.3 extra points a season.          |
| (o) Forward       |                                                    |
| ( ) Midfielder    | [Two midfielders] [A new back line] [One forward]  |
| ( ) Defender      |  +3.28 pts/season  +1.69             +1.06         |
| Maximum age [26]  |  each against the 6-point gap to 4th place         |
| Minimum           |                                                    |
| potential [80]    |                                                    |
|                   | Q11 Headline: "Two midfielders add the most:       |
| (the package      |     +3.28 points a season"                         |
| figure ignores    |     BARS: extra points per season, 3 packages,     |
| these filters)    |     largest on top                                 |
|                   |     Beside it: the 3 assumptions, in plain words   |
|                   |                                                    |
|                   | Q12 Headline: "Top forward target: Neymar, fit     |
|                   |     88.4"                                          |
|                   |     TABLE: rank | player | club | rating | age |    |
|                   |     potential | fit score                          |
|                   |                                                    |
|                   | Q13 Headline: "2 forwards to pass on, including    |
|                   |     Wayne Rooney"                                  |
|                   |     TABLE: player | club | rating | reason         |
+-------------------+----------------------------------------------------+
```

### Cover page: The call

The app opens here. A club-red banner states the decision ("Two new midfielders
add the most squad value.", where squad value is extra league points a season)
with a gold badge of the figure (+3.3) and how much of the gap to 4th it
closes, then three numbers (league position, points short of 4th, extra
points), the three packages charted against a line at the gap, a button to Who
to sign, and the stakeholder brief word for word. The database name (pitchside)
is in the caption above the banner.

### Presentation (the shareholder talk)

One screen per beat of the talk, in the order it is spoken, with Back and Next
buttons, a progress bar and collapsed speaker notes. Each opens with a
computed headline and tiles, then one chart or table.

| Step | Shows |
|---|---|
| 1. Season overview | Position, points, 4th place's points, the gap; line of Liverpool against the top-four average |
| 2. Budget options | The three packages against the gap line |
| 3. How we scored players | One standard rating; the package assumptions |
| 4. Attack | Forward rating gap (bar of one) |
| 5. Defense | Forward and defender gaps |
| 6. Midfield | All three gaps; the midfield is the widest |
| 7. Shortlist | Top midfielders by fit score |
| 8. Projected table | Points now, extra from two midfielders, projected, 4th place's points |

The speaker notes flag script claims the data does not back up (the cost of
the options, per-player projections, "eighth to fourth"). The model closes
part of the gap, so the screen says so.

---

## Make it yours

The dashboard now looks like a night at Anfield: a full green pitch with its
chalk lines behind red boxes with bold white type, a club-red sidebar with the
crest beside the club name, and gold bars and lines on deeper-red chart cards.
Each section in the left menu is a soccer ball; picking one makes a cleat kick
it (a short CSS animation, off for anyone who asks their device to reduce
motion). The app opens on the decision, "The call", with a gold "extra points a
season" badge, and a Presentation view walks the shareholder talk in order.
Charts avoid red and green entirely, so they work for red/green colorblind
viewers: gold marks the subject, sky blue a shortfall, light gray the rest. The
club's crest goes in `assets/logo.png` (transparent background); until then a
football holds its place beside the club name.

---

## Style rules

These are the house style. Until Make it yours, change a rule only for a
reason the stakeholder gives; in Make it yours the look is the team's to
change, with this file updated in the same commit.

### Page

- Each screen opens with one sentence stating the main takeaway, then a row
  of three or four headline numbers (`charts.kpi_row`), each shown against a
  comparison: last year, a target, or the average.
- Then one section per framed question, in the order the stakeholder's
  decision needs them.
- Filters sit in the sidebar and apply to the whole screen. Their defaults
  show the most recent complete period.
- The sidebar lists: The call, Presentation, then the four question screens.
- The cover page, where the app opens, is the exception to the rules above:
  it shows the database's name and the stakeholder brief, word for word, and
  needs no takeaway, headline numbers, or filters. How it looks is the
  team's, from Make it yours.

### Choosing a chart

| The question compares | Chart | Helper |
|---|---|---|
| Items ranked by size | Horizontal bars, largest at the top | `charts.ranked_bar` |
| Change over time | A line | `charts.trend_line` |
| Shares of a whole (up to five parts) | Horizontal bars of percentages, not a pie | `charts.ranked_bar(kind="percent")` |
| Exact values someone will look up | A table | `st.dataframe` |
| Gaps above and below zero | Horizontal bars, gold above and sky blue below; one shared scale when bars are shown on separate screens | `charts.gap_bar` |

Anything else (a distribution, two measures against each other): agree on
the chart with the team before building it, and add a row here.

### Words

- Every section's headline states its takeaway with the number, computed
  from the data: "The South earns 35% of sales", not "Sales by region"
  (`charts.headline`).
- Under the headline, one caption: the metric, its period, and its filters,
  as `spec.md` defines them.
- Labels in plain words, never column names: "Revenue", not
  `total_revenue`. Sentence case.

### Numbers

- Money in whole dollars ($1,234), with cents under $10 ($5.65); counts
  with separators (1,234); percentages to one decimal (12.3%).
- Ratings, gaps and points in a season to two decimals (72.00); points per
  match and rating slopes to three (1.542). Gaps carry their sign.
- Bars start at zero.

### Color

- One accent color (gold, `#FFC20E`) for what the headline is about; neutral
  light gray for everything else; sky blue (`#7DB9FF`) for a loss or a miss.
  Gold and sky blue sit on the blue-yellow axis that red/green colorblindness
  keeps, and each reads against the deep-red chart card (contrast over 4.5).
  Lines are gold too. Charts never use red or green.
- Club red (`#C8102E`) and a pitch green belong to the page, never to a chart.
  The page background is a full green pitch with its chalk lines (halfway line
  and centre circle, both penalty areas and six-yard boxes, penalty spots and
  arcs, goals). There is no white panel: every block of content (heading,
  caption, headline-number tile, text, button, expander) is its own red box with
  a chalk-white edge and bold white type, so no text ever sits on the pitch.
  Charts and tables sit in a deeper red (`#7A0A1E`) so gold and sky blue stand
  out. Primary buttons are gold with dark type.
- Red and green are opposites, so the boxes stand out sharply on the pitch; the
  chalk-white edge keeps them separate for red/green colorblind viewers.
- The left menu shows a soccer ball for each section; the chosen one is
  kicked by a cleat. Motion is off when the viewer's device asks for less.
- A category keeps the same color on every chart.
- Color never carries a meaning alone: the headline or a label says it too.
- Nothing decorative: no 3-D, no background images, gridlines only where
  reading a value needs them.

### When there is nothing to show

- A filter that leaves no rows shows a short note (`charts.nothing_to_show`)
  in place of an error or an empty chart.

## Clean-boxes round (supersedes the older Screen 1 / Presentation / cover notes)

- **One box per section.** A box holds its title, takeaway and graph or table together. No separate caption, "Big five" or filter-summary blocks. Boxes come from `theme.box(kind)`: red, deep (charts), big (large-number tiles).
- **Menu:** The call, Squad performance, Styles of play, Players that win, Who to sign, The brief.
- **Squad performance** replaces both "Where we fall short" and "Presentation". Nine steps: Season overview (top-ten table with Liverpool in gold and the points short of the top four, then points and position bars, gold in top-four seasons), Goals and style, Budget options, How we scored players, Attack, Defense, Midfield, Shortlist, Projected table. No step counter or progress line.
- **The call:** no database caption; larger tile numbers; chart header "No option alone covers the N-point gap". The brief is not shown here.
- **The brief:** a paper letter on its own page (`dashboard/letter.py`), words unchanged from `briefs/stakeholder-email.md`. Clicking it makes a pencil underline the key lines. Linked from nowhere else.
- **Styles, Players, Who to sign:** each graph or table's headline is its title, in the same box. Who to sign has one deep "One-package choice" box with three short assumption bullets beside the chart.
