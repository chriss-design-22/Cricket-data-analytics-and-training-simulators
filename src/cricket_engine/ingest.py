"""Turn Cricsheet JSON match files into three flat tables: matches, deliveries, players.

Cricsheet format reference: https://cricsheet.org/format/json/

Every delivery row carries the scoreboard *before* the ball, so the same table
can later feed charts, replays, a win-probability engine and a live feed.
"""

from __future__ import annotations

import json
import zipfile
from pathlib import Path
from typing import Iterable, Iterator

import pandas as pd

# Dismissals that do not cost the batting side a wicket.
NON_WICKET_KINDS = {"retired hurt", "retired not out"}


def iter_match_files(src: str | Path) -> Iterator[tuple[str, dict]]:
    """Yield ``(match_id, json_dict)`` from a Cricsheet zip or a folder of JSON files."""
    src = Path(src)
    if src.is_file() and src.suffix == ".zip":
        with zipfile.ZipFile(src) as zf:
            for name in sorted(zf.namelist()):
                if name.endswith(".json"):
                    yield Path(name).stem, json.loads(zf.read(name))
    elif src.is_dir():
        for path in sorted(src.glob("*.json")):
            yield path.stem, json.loads(path.read_text(encoding="utf-8"))
    else:
        raise FileNotFoundError(f"Expected a Cricsheet .zip or a folder of .json files: {src}")


def _season_year(season: str | int) -> int:
    """Cricsheet seasons look like ``2023`` or ``2007/08``. Use the first year."""
    return int(str(season).split("/")[0])


def _result(info: dict) -> tuple[str | None, str]:
    """Return ``(winner, result)``. ``result`` is win, tie, draw or no result."""
    outcome = info.get("outcome", {})
    if "winner" in outcome:
        return outcome["winner"], "win"
    result = outcome.get("result", "unknown")
    # Ties settled by a super over or bowl-out name an eliminator.
    return outcome.get("eliminator"), result


def _overs_to_balls(overs: float | int, balls_per_over: int) -> int:
    """Convert cricket overs notation (e.g. ``17.3``) to balls."""
    whole, part = divmod(round(float(overs) * 10), 10)
    return int(whole) * balls_per_over + int(part)


def parse_match(match_id: str, data: dict) -> tuple[dict, list[dict], dict[str, str]]:
    """Parse one match into ``(match_row, delivery_rows, players{id: name})``."""
    info = data["info"]
    winner, result = _result(info)
    balls_per_over = info.get("balls_per_over", 6)
    scheduled_overs = info.get("overs")  # absent for Tests
    teams = info["teams"]
    registry = info.get("registry", {}).get("people", {})
    by = info.get("outcome", {}).get("by", {})

    match_row = {
        "match_id": match_id,
        "date": info["dates"][0],
        "season": _season_year(info["season"]),
        "match_type": info.get("match_type"),
        "gender": info.get("gender"),
        "team_type": info.get("team_type"),
        "event": info.get("event", {}).get("name"),
        "match_number": info.get("event", {}).get("match_number"),
        "stage": info.get("event", {}).get("stage"),
        "venue": info.get("venue"),
        "city": info.get("city"),
        "team1": teams[0],
        "team2": teams[1],
        "toss_winner": info.get("toss", {}).get("winner"),
        "toss_decision": info.get("toss", {}).get("decision"),
        "batting_first": None,
        "result": result,
        "winner": winner,
        "win_by_runs": by.get("runs"),
        "win_by_wickets": by.get("wickets"),
        "method": info.get("outcome", {}).get("method"),
        "player_of_match": "; ".join(info.get("player_of_match", [])) or None,
        "balls_per_over": balls_per_over,
        "scheduled_overs": scheduled_overs,
        "has_super_over": any(inn.get("super_over") for inn in data.get("innings", [])),
    }

    deliveries: list[dict] = []
    innings_list = [inn for inn in data.get("innings", []) if not inn.get("super_over")]
    if innings_list:
        match_row["batting_first"] = innings_list[0]["team"]

    totals: list[int] = []
    for innings_no, innings in enumerate(innings_list, start=1):
        batting_team = innings["team"]
        bowling_team = teams[1] if batting_team == teams[0] else teams[0]

        balls_available = (
            scheduled_overs * balls_per_over if scheduled_overs is not None else None
        )
        target = innings.get("target", {})
        target_runs = target.get("runs")
        if target_runs is None and innings_no == 2 and scheduled_overs is not None and totals:
            target_runs = totals[0] + 1  # limited-overs chase without an explicit target
        if "overs" in target:  # revised (e.g. DLS) chases have fewer balls
            balls_available = _overs_to_balls(target["overs"], balls_per_over)

        runs = wickets = legal_balls = 0
        ball_seq = 0
        for over in innings.get("overs", []):
            for ball_in_over, delivery in enumerate(over.get("deliveries", []), start=1):
                extras = delivery.get("extras", {})
                is_legal = "wides" not in extras and "noballs" not in extras
                wicket_list = delivery.get("wickets", [])
                wickets_on_ball = sum(
                    1 for w in wicket_list if w.get("kind") not in NON_WICKET_KINDS
                )
                total = delivery["runs"]["total"]
                review = delivery.get("review", {})
                first_wicket = wicket_list[0] if wicket_list else {}

                deliveries.append(
                    {
                        "match_id": match_id,
                        "innings": innings_no,
                        "ball_seq": ball_seq,
                        "over": over["over"],
                        "ball_in_over": ball_in_over,
                        "batting_team": batting_team,
                        "bowling_team": bowling_team,
                        "batter": delivery["batter"],
                        "bowler": delivery["bowler"],
                        "non_striker": delivery["non_striker"],
                        "batter_id": registry.get(delivery["batter"]),
                        "bowler_id": registry.get(delivery["bowler"]),
                        # Scoreboard before the ball
                        "runs_before": runs,
                        "wickets_before": wickets,
                        "legal_balls_before": legal_balls,
                        "balls_available": balls_available,
                        "target": target_runs,
                        # What happened on the ball
                        "runs_batter": delivery["runs"]["batter"],
                        "runs_extras": delivery["runs"]["extras"],
                        "runs_total": total,
                        "is_legal": is_legal,
                        "is_four": delivery["runs"]["batter"] == 4
                        and not delivery["runs"].get("non_boundary", False),
                        "is_six": delivery["runs"]["batter"] == 6,
                        "wides": extras.get("wides", 0),
                        "noballs": extras.get("noballs", 0),
                        "byes": extras.get("byes", 0),
                        "legbyes": extras.get("legbyes", 0),
                        "wickets_on_ball": wickets_on_ball,
                        "wicket_kind": first_wicket.get("kind"),
                        "player_out": first_wicket.get("player_out"),
                        "fielders": "; ".join(
                            f.get("name", "") for f in first_wicket.get("fielders", [])
                        )
                        or None,
                        "review_by": review.get("by"),
                        "review_decision": review.get("decision"),
                        "batting_team_won": (batting_team == winner) if winner else None,
                    }
                )
                runs += total
                wickets += wickets_on_ball
                legal_balls += int(is_legal)
                ball_seq += 1
        totals.append(runs)

    for i, total in enumerate(totals[:4], start=1):
        match_row[f"innings{i}_runs"] = total

    players = {pid: name for name, pid in registry.items()}
    return match_row, deliveries, players


def build_tables(
    files: Iterable[tuple[str, dict]],
    match_types: set[str] | None = None,
    gender: str | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Parse many matches into ``(matches, deliveries, players)`` DataFrames.

    Keeps every format and result by default. Filter with ``match_types`` (e.g.
    ``{"T20", "IT20"}``) or ``gender`` (``"male"`` / ``"female"``).
    """
    matches, deliveries = [], []
    players: dict[str, str] = {}
    for match_id, data in files:
        info = data["info"]
        if match_types and info.get("match_type") not in match_types:
            continue
        if gender and info.get("gender") != gender:
            continue
        match_row, rows, people = parse_match(match_id, data)
        matches.append(match_row)
        deliveries.extend(rows)
        players.update(people)

    players_df = (
        pd.DataFrame(sorted(players.items()), columns=["player_id", "name"])
        if players
        else pd.DataFrame(columns=["player_id", "name"])
    )
    return pd.DataFrame(matches), pd.DataFrame(deliveries), players_df


def write_tables(
    tables: dict[str, pd.DataFrame], out_dir: str | Path, csv: bool = True
) -> list[Path]:
    """Write each table as Parquet (fast, small) and optionally CSV (opens anywhere)."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for name, df in tables.items():
        path = out_dir / f"{name}.parquet"
        df.to_parquet(path, index=False)
        written.append(path)
        if csv:
            path = out_dir / f"{name}.csv.gz"
            df.to_csv(path, index=False, compression="gzip")
            written.append(path)
    return written


def ingest(src: str | Path, out_dir: str | Path, csv: bool = True, **filters) -> dict[str, pd.DataFrame]:
    """Parse ``src`` and write matches, deliveries and players tables to ``out_dir``."""
    matches, deliveries, players = build_tables(iter_match_files(src), **filters)
    tables = {"matches": matches, "deliveries": deliveries, "players": players}
    write_tables(tables, out_dir, csv=csv)
    return tables
