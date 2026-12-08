# Cricket data: what's in each file

Built from [Cricsheet](https://cricsheet.org) ball-by-ball data. Licence: Open Data Commons Attribution License (ODC-By 1.0). Credit "Data: Cricsheet (cricsheet.org)" wherever you publish anything made from it.

**Tip for AI tools:** paste this whole page into ChatGPT, Claude or any AI builder along with the CSV file. It tells the tool exactly what every column means.

## Datasets

Each zip in the repository's `data-latest` release is one dataset, listed in `datasets.txt`:

| Name | What it covers |
|---|---|
| ipl | Indian Premier League |
| smat | Syed Mushtaq Ali Trophy (India domestic T20) |
| wpl | Women's Premier League |
| t20i | T20 internationals (men and women) |
| odi | One-day internationals (men and women) |
| test | Test matches (men and women) |

Each zip holds the same tables, in two formats:

- `.csv.gz`: opens in Google Sheets, Excel or any AI tool (unzip first if needed).
- `.parquet`: smaller and faster, for Python, DuckDB or data apps.

Plus `SUMMARY.md` (match counts by season and format) and this dictionary.

| Table | One row per |
|---|---|
| matches | match |
| deliveries | ball bowled |
| players | player |
| batting_by_season | player, season (and format) |
| bowling_by_season | player, season (and format) |
| batting_career | player (and format) |
| bowling_career | player (and format) |

## What has been cleaned

- **Teams:** renamed franchises use their current name everywhere (Delhi Daredevils is Delhi Capitals, Kings XI Punjab is Punjab Kings, Royal Challengers Bangalore is Royal Challengers Bengaluru). The name used at the time is kept in `team1_name_at_the_time` and `team2_name_at_the_time`.
- **Grounds:** one name per ground (Feroz Shah Kotla is Arun Jaitley Stadium, Motera is Narendra Modi Stadium, Bangalore is Bengaluru, and so on). The original name is kept in `venue_name_at_the_time`. Every match has a city where one is known.
- **Rules live in two editable files:** `lookups/teams.csv` and `lookups/venues.csv`. Add a row on GitHub to fix another name; the next build applies it.

## matches: one row per match

| Column | Meaning |
|---|---|
| match_id | Cricsheet match number. Links to the deliveries table. |
| date | First day of the match, YYYY-MM-DD |
| season | Season as Cricsheet labels it, e.g. 2024 or 2007/08 (IPL 2008 is labelled 2007/08) |
| year | Calendar year the match started, e.g. 2008 |
| match_type | T20, ODI, Test, IT20, ODM, MDM |
| gender | male or female |
| team_type | international or club |
| event | Tournament name, e.g. Indian Premier League |
| match_number, stage | Match number or stage (e.g. Final), when given |
| venue, city | Ground (one clean name per ground) and city |
| venue_name_at_the_time | Ground name as recorded on the day |
| team1, team2 | The two teams (current franchise names) |
| team1_name_at_the_time, team2_name_at_the_time | Team names as used on the day |
| toss_winner, toss_decision | Who won the toss and chose bat or field |
| batting_first | Team that batted first |
| result | win, tie, draw or no result |
| winner | Winning team (for ties settled by a super over, the super over winner). Empty when no winner. |
| win_by_runs, win_by_wickets | Margin |
| method | e.g. D/L when a rain rule decided it |
| player_of_match | Player(s) of the match |
| scheduled_overs | Overs per innings (empty for Tests) |
| has_super_over | True if a super over was played |
| innings1_runs ... innings4_runs | Total runs in each innings |

## deliveries: one row per ball bowled

The "before" columns show the scoreboard just before the ball, which is what win-probability charts and live tools need.

| Column | Meaning |
|---|---|
| match_id | Links to matches |
| innings | 1, 2 (3 and 4 in Tests). Super overs are not included. |
| ball_seq | Order of the ball within the innings, from 0 |
| over | Over number, starting at 0 (over 0 is the first over) |
| ball_in_over | Delivery number within the over, extras included |
| batting_team, bowling_team | Teams |
| batter, bowler, non_striker | Player names |
| batter_id, bowler_id | Stable player IDs (see players table) |
| runs_before, wickets_before | Score and wickets before this ball |
| legal_balls_before | Legal balls already bowled in the innings |
| balls_available | Legal balls the innings could last (120 in a T20, fewer after rain cuts; empty in Tests) |
| target | Runs needed to win, for a chase |
| runs_batter, runs_extras, runs_total | Runs off this ball |
| is_legal | False for wides and no-balls |
| is_four, is_six | Boundary hit |
| wides, noballs, byes, legbyes | Extras on this ball |
| wickets_on_ball | Wickets that count (retired hurt does not) |
| wicket_kind, player_out, fielders | Dismissal details |
| review_by, review_decision | DRS review on this ball, if any |
| batting_team_won | True or False; empty when the match had no winner |
| over_number | Over as fans count it (1 = first over) |
| phase | powerplay, middle or death. T20: overs 1-6, 7-15, 16-20. ODI: 1-10, 11-40, 41-50. Empty in Tests. |
| is_dot | Legal ball with no runs of any kind |
| is_boundary | Four or six |
| is_ball_faced | Counts as a ball faced by the batter (everything except wides) |
| bowler_runs | Runs charged to the bowler (bat runs + wides + no-balls; byes and leg byes excluded) |
| is_bowler_wicket | Wicket credited to the bowler (not run outs) |

## players: one row per player

| Column | Meaning |
|---|---|
| player_id | Cricsheet register ID, stable even if a name is spelled differently |
| name | Name as used in the data |

## batting_by_season and batting_career

| Column | Meaning |
|---|---|
| player, player_id | Name and stable ID |
| team | Team they batted for most in that period |
| match_type, gender, season | Grouping (career tables have no season) |
| innings, runs, balls, fours, sixes, dots | Totals |
| highest, fifties, hundreds | Best innings and milestone counts |
| dismissals, not_outs | Times out and innings not out (retired hurt counts as not out) |
| average | Runs per dismissal |
| strike_rate | Runs per 100 balls |
| dot_pct, boundary_pct | Share of balls faced that were dots or boundaries |
| powerplay_ / middle_ / death_ runs, balls, strike_rate | Phase splits |

## bowling_by_season and bowling_career

| Column | Meaning |
|---|---|
| player, player_id, team | As above |
| innings, balls, overs | Workload (overs shown as 23.4) |
| runs_conceded | Runs charged to the bowler |
| wickets | Bowler wickets (no run outs) |
| economy | Runs per over |
| average | Runs per wicket |
| strike_rate | Balls per wicket |
| dots, dot_pct, fours_conceded, sixes_conceded, wides, noballs | Detail |
| three_plus_wkts, five_plus_wkts | Innings with 3+ and 5+ wickets |
| powerplay_ / middle_ / death_ balls, runs, wickets, economy | Phase splits |

## extras.zip: data from other free sources

One extra zip, shared by all datasets. Licences and credit lines are in its `SOURCES.md`.
Join it to the tables above with `player_id`, `venue` or `match_id`.

**player_profiles** (Wikidata + Wikipedia, matched through the Cricsheet register)

| Column | Meaning |
|---|---|
| player_id, name | Same as the players table |
| cricinfo_id, wikidata_id, wikipedia_title | Where the details came from |
| date_of_birth | YYYY-MM-DD |
| country | Country the player is listed as playing for (several are joined with "; ") |
| batting_hand | right or left |
| batting_style, bowling_style, role | As written on Wikipedia (e.g. "Right-arm off break") |
| bowling_type | pace or spin |
| role_group | batter, bowler, all-rounder or wicket-keeper |
| source | wikidata/wikipedia, manual, or empty when nothing was found |

**venue_places**: venue, city, country, latitude, longitude, wikipedia_title, check ("ok", or "please check match" when the page found may be the wrong ground; its position is then left blank).

**match_weather** (NASA POWER, IPL, WPL and SMAT; first day of the match, local time)

| Column | Meaning |
|---|---|
| match_id, date, venue | Join keys |
| afternoon_temp_c, afternoon_humidity_pct | Average 2 PM to 6 PM |
| evening_temp_c, evening_humidity_pct, evening_dew_point_c, evening_wind_ms | Average 7 PM to 11 PM |
| rain_mm_day | Rain over the whole day |
| dew_risk_evening | high, medium or low: our rule of thumb from temperature, dew point and humidity |

Weather is a model estimate for an area of about 50 km, not a reading at the ground.

**Hand-written files** (edit them on GitHub in `lookups/manual/`; the next build picks them up)

| File | What it holds |
|---|---|
| ipl_auction.csv | Player, team, base and sold price (in ₹ lakh and as text) per auction. Has 2026 so far |
| player_availability.csv | Players withdrawn (injury, national board, personal), replacement and fee. Has 2026 so far |
| pitch_notes.csv | Pitch notes per match, in our own words. Empty template |
| players_manual.csv, venue_places_manual.csv | Fixes. Anything typed here replaces the automatic value |

## Known gaps

- Player roles, batting hand and bowling style come from Wikipedia (extras.zip), so players without a Wikipedia page have none.
- No Ranji Trophy, Vijay Hazare or other Indian domestic first-class or one-day events: Cricsheet does not cover them.

- Cricsheet withholds matches involving Afghanistan (see cricsheet.org for why).
- Some older matches are missing. Check a match exists before building content on it.
- No ball-tracking: no line, length, speed, shot type or fielding positions.
