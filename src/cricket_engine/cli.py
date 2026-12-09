"""Command line entry point.

    python -m cricket_engine.cli build --src ipl_json.zip --out data/ipl

Writes matches / deliveries / players tables plus a SUMMARY.md that a person
(or an AI tool) can read to see what is inside.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from .clean import clean_tables, load_lookups
from .ingest import build_tables, iter_match_files, write_tables
from .stats import player_tables


def summarise(name: str, tables: dict[str, pd.DataFrame]) -> str:
    matches, deliveries, players = tables["matches"], tables["deliveries"], tables["players"]
    lines = [f"# Dataset: {name}", ""]
    if matches.empty:
        return "\n".join(lines + ["No matches found."]) + "\n"

    lines += [
        f"- Matches: {len(matches):,}",
        f"- Deliveries (balls): {len(deliveries):,}",
        f"- Players: {len(players):,}",
        f"- Teams: {pd.concat([matches['team1'], matches['team2']]).nunique():,} (renamed franchises merged)",
        f"- Grounds: {matches['venue'].nunique():,} (renamed grounds merged)",
        f"- Date range: {matches['date'].min()} to {matches['date'].max()}",
        "",
        "## Matches by format and gender",
        "",
        "| Format | Gender | Matches |",
        "|---|---|---|",
    ]
    by_type = matches.groupby(["match_type", "gender"]).size().reset_index(name="n")
    lines += [f"| {r.match_type} | {r.gender} | {r.n:,} |" for r in by_type.itertuples()]
    lines += ["", "## Results", "", "| Result | Matches |", "|---|---|"]
    lines += [f"| {k} | {v:,} |" for k, v in matches["result"].value_counts().items()]
    lines += ["", "## Matches by season", "", "| Season | Matches |", "|---|---|"]
    lines += [f"| {k} | {v:,} |" for k, v in matches["season"].value_counts().sort_index().items()]
    lines += [
        "",
        "Data: Cricsheet (https://cricsheet.org), Open Data Commons Attribution License (ODC-By 1.0).",
    ]
    return "\n".join(lines) + "\n"


def cmd_build(args: argparse.Namespace) -> None:
    out = Path(args.out)
    matches, deliveries, players = build_tables(iter_match_files(args.src))
    raw = {"matches": matches, "deliveries": deliveries, "players": players}
    team_map, venues = load_lookups(args.lookups)
    tables = clean_tables(raw, team_map, venues)
    tables.update(player_tables(tables["deliveries"], tables["matches"]))
    write_tables(tables, out, csv=not args.no_csv)
    name = args.name or out.name
    (out / "SUMMARY.md").write_text(summarise(name, tables), encoding="utf-8")
    m, d = len(tables["matches"]), len(tables["deliveries"])
    print(f"{name}: {m:,} matches, {d:,} deliveries -> {out}")


def cmd_extras(args: argparse.Namespace) -> None:
    from .extras import build_extras

    build_extras(
        Path(args.data),
        Path(args.out),
        Path(args.lookups),
        [d.strip() for d in args.weather.split(",") if d.strip()],
        Path(args.previous_weather) if args.previous_weather else None,
    )


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="cricket-engine")
    sub = parser.add_subparsers(dest="command", required=True)

    build = sub.add_parser("build", help="Build data tables from a Cricsheet JSON zip or folder")
    build.add_argument("--src", required=True, help="Cricsheet *_json.zip file or folder of .json files")
    build.add_argument("--out", required=True, help="Output folder")
    build.add_argument("--name", help="Dataset name for the summary (defaults to the folder name)")
    build.add_argument(
        "--lookups",
        default="lookups" if Path("lookups").is_dir() else None,
        help="Folder with teams.csv and venues.csv clean-up lists (default: ./lookups)",
    )
    build.add_argument("--no-csv", action="store_true", help="Only write Parquet files")
    build.set_defaults(func=cmd_build)

    extras = sub.add_parser("extras", help="Add player profiles, ground locations and weather from open sources")
    extras.add_argument("--data", default="out", help="Folder holding the built dataset folders (default: out)")
    extras.add_argument("--out", default="out/extras", help="Output folder (default: out/extras)")
    extras.add_argument("--lookups", default="lookups", help="Folder with the manual/ files (default: lookups)")
    extras.add_argument("--weather", default="ipl,wpl,smat", help="Datasets that get match weather (comma list)")
    extras.add_argument("--previous-weather", help="match_weather.csv from the last build, so only new matches are fetched")
    extras.set_defaults(func=cmd_extras)

    args = parser.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
