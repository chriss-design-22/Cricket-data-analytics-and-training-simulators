# Cricket data: what's in each file

Built from [Cricsheet](https://cricsheet.org) ball-by-ball data. Licence: Open Data Commons Attribution License (ODC-By 1.0). Credit "Data: Cricsheet (cricsheet.org)" wherever you publish anything made from it.

**Tip for AI tools:** paste this whole page into ChatGPT, Claude or any AI builder along with the CSV file. It tells the tool exactly what every column means.

## Datasets

Each zip in the repository's `data-latest` release is one dataset, listed in `datasets.txt`:

| Name | What it covers |
|---|---|
| ipl | Indian Premier League |
| wpl | Women's Premier League |
| t20i | T20 internationals (men and women) |
| odi | One-day internationals (men and women) |
| test | Test matches (men and women) |

Each zip holds the same three tables, in two formats:

- `.csv.gz`: opens in Google Sheets, Excel or any AI tool (unzip first if needed).
- `.parquet`: smaller and faster, for Python, DuckDB or data apps.

Plus `SUMMARY.md` (match counts by season and format) and this dictionary.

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
| venue, city | Ground and city |
| team1, team2 | The two teams |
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

## players: one row per player

| Column | Meaning |
|---|---|
| player_id | Cricsheet register ID, stable even if a name is spelled differently |
| name | Name as used in the data |

## Known gaps

- Cricsheet withholds matches involving Afghanistan (see cricsheet.org for why).
- Some older matches are missing. Check a match exists before building content on it.
- No ball-tracking: no line, length, speed, shot type or fielding positions.
