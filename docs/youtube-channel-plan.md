# Cricket Engine: YouTube channel plan

Last updated: 8 Dec 2026

## Direct answer

The chess analogy is the hook. Chess channels win because every game has an "engine" that scores each move. Cricsheet gives you every ball of 23,554 matches, which is enough to build a cricket engine: a win-probability bar that moves ball by ball, plus a grade for every ball and every captaincy decision. Build the channel around that one visual idea, credit Cricsheet in every video, and never use broadcast footage.

**Working name:** Cricket Engine (placeholder, check handle availability).

**Confidence: 7/10.** Data coverage, fields and licence were checked on cricsheet.org on 8 Dec 2026. Competitor sizes, YouTube Partner Program thresholds and Indian gaming-ad rules are from memory and need verifying. Audience demand is untested until a pilot ships.

## Assumptions

- English-first channel, India-first audience (18 to 35, follows IPL and international cricket), global stats fans as a secondary audience.
- You voice it yourself and are comfortable with Python, or will use code written for you.
- Goal is a side project that can grow into income, not a full-time studio from day one.

## What Cricsheet gives you (and what it doesn't)

**Coverage (cricsheet.org, 8 Dec 2026):** 23,554 matches. Men from 2001, women from 2003. Includes 930 Tests, 3,254 ODIs, 5,913 T20Is, 1,243 IPL, 88 WPL, 662 BBL, 357 PSL, 389 The Hundred, 828 Syed Mushtaq Ali Trophy, and many more leagues. Downloads are JSON (main), YAML, plus experimental CSV and XML. New matches appear within days.

**Gap to know:** 388 matches involving Afghanistan or the Afghanistan Premier League are withheld. Some older matches are missing too, so confirm a match exists before scripting it.

**Fields per ball (JSON format 1.3.0):**

- `batter`, `bowler`, `non_striker`
- `runs` (batter, extras, total) and `extras` (wides, noballs, byes, legbyes, penalty)
- `wickets` (kind, player_out, fielders)
- `review` (DRS reviews), `replacements` (substitutes, impact players)

**Per innings:** `target`, `powerplays`, `miscounted_overs`. **Per match (`info`):** dates, season, event, venue, city, toss, outcome, player_of_match, `balls_per_over`, players, and a `registry` of unique people and venue IDs.

**Not in the data:** line and length, ball speed, shot type, field placements, ball tracking, wagon wheels. So the engine is a **game-state engine** (score, wickets, balls left, target, venue, era), not a ball-physics engine. That is fine: chess engines also judge positions, not how the piece was moved.

## Positioning

**One line:** "The engine for cricket. Every match, graded ball by ball."

**Who is already here (not a full audit, verify sizes):**

- ESPNcricinfo: Forecaster and Superstats, mostly on their site, some explainer videos.
- CricViz: professional analytics, mostly B2B and media partnerships.
- Analyst creators such as Jarrod Kimber and Himanish Ganjoo: strong talk and essay formats, less animated replay content.

**The gap:** nobody clearly owns the *visual, replay-style* format chess fans know (eval bar plus move grades plus a narrator). Compete on format and storytelling, not on having better data.

**Brand pillars:**

1. One recurring visual: the win-probability bar, always on screen during replays.
2. A grading system fans can learn: Brilliant, Great, Good, Inaccuracy, Mistake, Blunder (based on win-probability swing).
3. Transparent method: publish how the engine works, so stats fans trust it.

## Chess formats that translate to cricket

| Chess format | Cricket version | How it is built from Cricsheet |
|---|---|---|
| Engine eval bar | Live win-probability bar | Model on runs needed, balls left, wickets, venue, season |
| Move grades (brilliant, blunder) | Ball and decision grades | Win probability added (WPA) per ball, bucketed into grades |
| Game review replay | Full match replay with narration | Replay `deliveries` in order with the bar animating |
| Elo ratings | Batter vs bowler Elo, updated every ball | `batter`, `bowler`, `runs`, `wickets` per delivery |
| Opening theory | Powerplay strategy by team and era | Overs 1 to 6, `powerplays`, `season` |
| Puzzles | "Captain's Puzzle": who should bowl the 19th? | Freeze a game state, reveal what happened and what the engine prefers |
| Accuracy score | Match "accuracy" for each player | Sum of WPA per player per match |
| What-if analysis | Simulate a match 10,000 times from any ball | Monte Carlo on ball-outcome probabilities |

## 14 video ideas

Each idea is tied to real fields. Before scripting any specific match, confirm it is in the download.

| # | Video | Format | Key fields | Effort |
|---|---|---|---|---|
| 1 | Engine reviews an IPL final, ball by ball | Replay, 12 to 15 min | `deliveries`, `target`, `wickets` | High |
| 2 | Brilliancies and blunders of IPL 2026 | Countdown | WPA per ball, `bowler`, `batter` | Medium |
| 3 | Cricket Elo: the best T20 batter since 2005 | Ranking | `batter`, `bowler`, `runs`, `wickets`, `registry` | High |
| 4 | The rivalry files: Batter X vs Bowler Y, every ball ever | Head-to-head | `batter`, `bowler`, `wickets.player_out` | Low |
| 5 | Does winning the toss matter? Venue by venue | Myth-buster | `info.toss`, `outcome`, `venue` | Low |
| 6 | Who is the best finisher? WPA in overs 17 to 20 | Ranking | Over number, WPA, `batter` | Medium |
| 7 | Captain's Puzzle: who bowls the last over? | Short | Game state at a chosen ball | Low |
| 8 | Who uses DRS best? Review success by team | Explainer | `review` | Low |
| 9 | The hidden cost of wides and no-balls | Explainer | `extras`, WPA | Low |
| 10 | Powerplay "opening theory": how teams changed since 2008 | Trend | Overs 1 to 6, `season`, `runs` | Medium |
| 11 | T20 scoring inflation, season by season | Trend | `season`, `runs.total` | Low |
| 12 | Engine reviews a WPL final | Replay | Women's data, `deliveries` | High |
| 13 | Did the Impact Player rule change the IPL? | Before/after | `replacements`, `season` | Medium |
| 14 | Rerun a famous chase 10,000 times | What-if | Ball-outcome model, Monte Carlo | High |

**Pilot pick:** idea 1 (match replay) proves the whole format. Ideas 4, 5 and 7 are quick wins for the first month.

## Production pipeline

1. **Ingest:** download `all_json.zip`, parse into Parquet or DuckDB (one table of deliveries, one of matches, one of people from the Register).
2. **Model:** win-probability model for T20 first (logistic regression or gradient boosting on game state). Check calibration on held-out seasons. Add an Elo script. Tests and ODIs later (Tests need a 3-way win/draw/loss model).
3. **Story selection:** a script ranks matches by total WP swing to find the most dramatic games automatically.
4. **Script:** hook in the first 15 seconds, the "turning point" ball, then the replay.
5. **Visuals:** matplotlib or Plotly for static charts, Remotion for templated eval-bar replays, Manim for concept explainers.
6. **Voice:** your own voice builds trust. If you use AI voice, follow YouTube's synthetic content disclosure.
7. **Edit:** DaVinci Resolve (free version is enough to start).
8. **Thumbnails:** Figma or Canva, built around the eval bar plus one big number.

| Tool | Use | Cost |
|---|---|---|
| Python, pandas, DuckDB | Data and models | Free |
| Remotion | Eval-bar replay template | Free for individuals (verify licence for companies) |
| Manim | Explainer animations | Free |
| DaVinci Resolve | Editing | Free |
| USB mic | Voiceover | Roughly ₹5,000 to ₹10,000 (estimate) |

## Cadence and Shorts

- **Months 1 to 3:** 1 long video a week (8 to 15 min) plus 3 Shorts a week.
- **Shorts formats:** Captain's Puzzle, "Blunder of the week", one-chart myth-busters, 30-second eval-bar clips of a single over.
- **Match-day angle:** Cricsheet is not live, so aim for "engine verdict" Shorts within 1 to 3 days of a big match, not same-night reactions.
- **Recurring series:** Engine Replay, Brilliancies and Blunders, Cricket Elo, Captain's Puzzle, Myth-busters.
- **Review loop:** after every 4 videos, check click-through rate and average view duration in YouTube Studio and double down on the format that holds viewers.

## Licensing and IP risks

*Not legal advice. Verify anything high-stakes with a lawyer.*

| Item | Status | What to do |
|---|---|---|
| Cricsheet match data | Open Data Commons Attribution License (ODC-By 1.0), announced 7 Oct 2026. XML files are CC BY 4.0. Commercial use is allowed with attribution. | Credit in every description and on screen: "Ball-by-ball data: Cricsheet (cricsheet.org), ODC-By 1.0". Keep the LICENSE.txt from the zip. |
| Your engine and charts | Your own work | Fine to monetise |
| Broadcast footage and highlights | Owned by boards and broadcasters | Do not use. Content ID claims and strikes are likely. Use animation only. |
| Player photos | Copyrighted by photographers and agencies | Use illustrations, initials or licensed images |
| Team and league logos (IPL, franchises) | Trademarks | Avoid logos in thumbnails. Use names, colours and abbreviations factually. |
| Betting and real-money fantasy sponsors | India restricted real-money online gaming and its promotion in 2025 (verify current status) | Do not take these sponsors or show odds |

## Monetisation

1. **YouTube Partner Program:** as last known, ad revenue needs 1,000 subscribers plus 4,000 watch hours in 12 months, or 10 million Shorts views in 90 days. A lower tier (around 500 subscribers) unlocks memberships and Super Thanks. Verify current thresholds.
2. **Sponsorships:** cricket gear, data and edtech brands, analytics tools. Avoid gaming and betting.
3. **Memberships or Patreon:** early access, downloadable notebooks, "engine requests" for any match.
4. **Courses:** "Cricket analytics with Python" is a natural spin-off for this audience.
5. **Newsletter:** weekly engine report, a sponsor slot later.

Indian ad rates are generally lower than US or UK rates, so an English channel with a global stats audience helps. No reliable current CPM figures were available, so revenue is not estimated.

## Risks

| Risk | Mitigation |
|---|---|
| Model looks wrong in a famous moment | Publish method, show calibration, call it "an engine, not a prophet" |
| Too nerdy for a mass audience | Story first, one chart per point, the bar does the explaining |
| Data lag or missing matches | Check before scripting, focus on evergreen and 1 to 3 day turnaround |
| Burnout | Template everything (Remotion), batch-record voiceovers |

## 30-day launch plan

| Week | Goal |
|---|---|
| 1 | Data pipeline and T20 win-probability model v1 |
| 2 | Pilot episode script and eval-bar template |
| 3 | Pilot edit, 5 Shorts, channel art and handle |
| 4 | Publish pilot and Shorts, review first analytics |

## Next steps

1. Build the data pipeline and win-probability model (Python, in this repo).
2. Script and storyboard the pilot replay episode.
3. Build the Remotion eval-bar replay template.

## Sources checked

- https://cricsheet.org/ (coverage counts)
- https://cricsheet.org/downloads/ (formats, withheld matches)
- https://cricsheet.org/format/json/ (field names)
- https://cricsheet.org/article/licensing-and-venues-registry/ (licence)
