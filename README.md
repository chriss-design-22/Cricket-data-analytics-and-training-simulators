# Cricket data analytics and training simulators

Data-driven cricket analysis built on [Cricsheet](https://cricsheet.org) ball-by-ball data, starting with a chess-style YouTube channel ("Cricket Engine"): win-probability bars, ball and decision grades, and Elo-style ratings.

## Get the data (no coding needed)

The repository builds clean, ready-to-use cricket tables by itself.

1. Open the **Actions** tab, pick **Build cricket data**, then click **Run workflow**.
2. Wait a few minutes for the green tick.
3. Open **Releases**, then **Cricket data (latest)**, and download a zip (e.g. `ipl.zip`).

It also rebuilds automatically every Monday at 6:00 AM India time, so new matches appear without you doing anything.

Each zip has `matches`, `deliveries` (one row per ball), `players` and ready-made player batting and bowling tables (per season and career, with powerplay, middle and death splits) as CSV (opens in Google Sheets or any AI tool) and Parquet, plus a summary and a [data dictionary](docs/data.md) you can paste into an AI tool so it understands every column.

Team and ground names are cleaned (renamed franchises and grounds merged). To fix another name, add a row to [lookups/teams.csv](lookups/teams.csv) or [lookups/venues.csv](lookups/venues.csv) on GitHub.

**Change which competitions are built:** edit [datasets.txt](datasets.txt) on GitHub (pencil icon), add or remove a line, and commit.

## Contents

- [docs/data.md](docs/data.md): what every table and column means.
- [docs/youtube-channel-plan.md](docs/youtube-channel-plan.md): channel strategy, video ideas, production pipeline, licensing and monetisation.
- `lookups/`: editable name clean-up lists.
- `src/cricket_engine/`: the code that turns Cricsheet files into tables.
- `.github/workflows/`: the automatic data build and the tests.

## For developers (optional)

```bash
pip install -e ".[dev]"
python -m cricket_engine.cli build --src ipl_json.zip --out data/ipl
pytest
```

## Data licence

Ball-by-ball data: Cricsheet (cricsheet.org), licensed under the Open Data Commons Attribution License (ODC-By 1.0). Credit Cricsheet wherever you publish anything made from it. Raw and built data are not committed to this repository; they live in the `data-latest` release.
