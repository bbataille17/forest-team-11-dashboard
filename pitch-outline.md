# Pitch outline: Liverpool 2016, who to sign (about 6 minutes, live app)

Numbers were read off the app. Check each against the live version before presenting.

## 1. Cover page (45 sec)
- Headline: **Two new midfielders add the most squad value**, +3.3 extra points a season.
- For: Brendan Rodgers, Sporting Director. Goal: back into the top four. Data: `pitchside`, 2008/09 to 2015/16.
- Click the letter so the pencil underlines the four questions. "Four questions. Here are the answers."

## 2. Where we fall short: Squad performance (75 sec)
- Finished **8th on 60 points, 6 short of 4th (66)**. Liverpool is the gold row.
- Top four only twice: 2008/09 and 2013/14, both 2nd (the gold bars).
- Goals: scored 63 vs top-four average 68.25 (-5.25); conceded 50 vs 37 (+13.00).
- Strength to keep: build-up speed. Fix: chance-creation crossing.
- Rating gap to the top four: forwards -0.83, defenders -0.54, **midfielders -2.16 (widest)**.

## 3. Styles of play (45 sec)
- Top-four teams press harder: +3.80 on defensive pressure, the biggest edge.
- We are in the best class on build-up passing; shooting trails the best by 0.248.
- Answer: no style rebuild, only targeted fixes.

## 4. Players that win (60 sec)
- Rating turns into points for every position (correlation 0.71 forwards, 0.75 midfielders, 0.74 defenders). Defenders turn a rating point into the most points per match: 0.083.
- Where the top four are better, by position: forwards **finishing +6.89**, midfielders **vision +7.15** (the biggest gap on the page), defenders **interceptions +6.41**.
- Average rating, top four vs Liverpool: forwards 81.07 vs 80.24, midfielders 79.30 vs 77.14, defenders 77.97 vs 77.44. The midfield is the only real hole.
- Top-four starters are no younger (27.0 vs 27.1) but have higher potential (83.0 vs 77.5): sign young, high-potential players.

## 5. The call (45 sec)
- Extra points a season: one forward **1.06**, new back line **1.69**, two midfielders **3.28**.
- Say plainly: no option alone covers the 6-point gap. Midfielders close about half of it (3.28 of 6).

## 6. Who to sign (60 sec)
- Opens on Midfielder. Move the age slider to show it is live: max age 26 gives 157 players, 22 gives 46.
- Top of the shortlist (fit score): Paul Pogba 86.2, Kevin de Bruyne 85.8, Marco Verratti 85.2, Christian Eriksen 84.6.
- Pass-on table: 22 midfielders, e.g. Iker Muniain, marked "Weak fit".
- Close with the ask: **fund the two midfielders.**

## Wrap (30 sec)
- Repeat the call and its honest limit: the biggest step toward the top four, not a guarantee.

---

## Likely questions, with answers

1. **Why not a forward?** Our forwards rate only 0.83 below the top four (80.24 vs 81.07), and one forward adds 1.06 points a season against 3.28 for two midfielders. The one forward gap is finishing, +6.89.
2. **Why not a new back line?** It adds 1.69 points a season, about half the midfield option, and our defenders are close to the top four (77.44 vs 77.97). Defenders do turn rating into points fastest (0.083 per match), so it is the runner-up.
3. **Does this get us back into the top four?** Not on its own. Two midfielders add about 3.3 points against a 6-point gap, so about half. It is the biggest step of the three options, not a guarantee.
4. **What does "squad value" mean?** Extra league points a season, from a model with three assumptions: the signing rates at the top-four benchmark, replaces an average starter, and the rating-to-points link is straight-line.
5. **How reliable are the player names?** They are a fit score. It ignores price, wages and whether the club will sell, so treat them as examples of the profile, not a signing list.
6. **We conceded 13 more goals than the top four, yet defenders rate about the same. Why fix midfield?** The data cannot separate the two. Be honest: the rating gap is widest in midfield (-2.16), and goals against is a team-wide result. Say it is a limit of the model.
7. **Why trust eight seasons of data?** Top-four finishes come from teams that win consistently, not one season, which is what the brief asked for.
8. **Why do the style pages start in 2010/11, not 2008/09?** The style ratings were incomplete before 2010/11, so we only use seasons where the data is complete. A note at the bottom of the Styles page says so.
9. **What would you check next?** Price and availability of the shortlist, and a second season of ratings to confirm the midfield gap.

---

## Pitch Lead checklist

- **Rehearse once out loud on the live app**, with a timer. Target 5 to 8 minutes.
- **Crest:** add the club logo as `assets/logo.png` (PNG, transparent background) before code freeze. Until then the top-left shows only the club name.
- **Roles:** decide who presents each section and who drives the screen. A natural split is one voice for sections 1 to 3, another for 4 to 6, and a third to take questions.
- **Before you present:** never say "eighth to fourth"; say "the biggest step toward the top four". Hide or review the speaker notes. Reboot and load the live app a few minutes early; keep the local run ready: `streamlit run streamlit_app.py`.
- **After the demos:** submit the judging form, which counts toward your individual grade, rate every other team 1 to 5 on the four criteria, and cast one best-in-show vote for a team other than your own.
