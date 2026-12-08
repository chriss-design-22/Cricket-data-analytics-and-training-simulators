"""Command line entry point.

    python -m cricket_engine.cli build --src ipl_json.zip --out data/ipl

Writes matches / deliveries / players tables plus a SUMMARY.md that a person
(or an AI tool) can read to see what is inside.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from .ingest import ingest


def summarise(name: str, tables: dict[str, pd.DataFrame]) -> str:
    matches, deliveries, players = tables["matches"], tables["deliveries"], tables["players"]
    lines = [f"# Dataset: {name}", ""]
    if matches.empty:
        return "\n".join(lines + ["No matches found."]) + "\n"

    lines += [
        f"- Matches: {len(matches):,}",
        f"- Deliveries (balls): {len(deliveries):,}",
        f"- Players: {len(players):,}",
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
    tables = ingest(args.src, out, csv=not args.no_csv)
    name = args.name or out.name
    (out / "SUMMARY.md").write_text(summarise(name, tables), encoding="utf-8")
    m, d = len(tables["matches"]), len(tables["deliveries"])
    print(f"{name}: {m:,} matches, {d:,} deliveries -> {out}")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="cricket-engine")
    sub = parser.add_subparsers(dest="command", required=True)

    build = sub.add_parser("build", help="Build data tables from a Cricsheet JSON zip or folder")
    build.add_argument("--src", required=True, help="Cricsheet *_json.zip file or folder of .json files")
    build.add_argument("--out", required=True, help="Output folder")
    build.add_argument("--name", help="Dataset name for the summary (defaults to the folder name)")
    build.add_argument("--no-csv", action="store_true", help="Only write Parquet files")
    build.set_defaults(func=cmd_build)

    args = parser.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
