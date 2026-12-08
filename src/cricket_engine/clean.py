"""Clean the raw tables: one name per team and ground, plus easy-to-use columns.

The fixes live in two editable CSV files in ``lookups/`` so they can be changed on
GitHub without touching code:

* ``teams.csv``: renamed franchises (Delhi Daredevils -> Delhi Capitals ...)
* ``venues.csv``: renamed grounds and spelling variants, with a clean city
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

TEAM_COLUMNS_MATCHES = ["team1", "team2", "toss_winner", "batting_first", "winner"]
TEAM_COLUMNS_DELIVERIES = ["batting_team", "bowling_team"]

# Dismissals credited to the bowler.
BOWLER_WICKET_KINDS = {"bowled", "caught", "caught and bowled", "lbw", "stumped", "hit wicket"}


def load_lookups(folder: str | Path | None) -> tuple[dict[str, str], pd.DataFrame]:
    """Return ``(team_map, venue_table)``. Missing files mean no changes."""
    team_map: dict[str, str] = {}
    venues = pd.DataFrame(columns=["name_in_data", "clean_name", "clean_city"])
    if folder is None:
        return team_map, venues
    folder = Path(folder)
    if (folder / "teams.csv").exists():
        t = pd.read_csv(folder / "teams.csv", dtype=str).dropna(subset=["name_in_data", "clean_name"])
        team_map = dict(zip(t["name_in_data"].str.strip(), t["clean_name"].str.strip()))
    if (folder / "venues.csv").exists():
        venues = pd.read_csv(folder / "venues.csv", dtype=str).dropna(subset=["name_in_data", "clean_name"])
        venues = venues.apply(lambda c: c.str.strip())
    return team_map, venues


def _phase(over: pd.Series, scheduled_overs: pd.Series) -> pd.Series:
    """Powerplay / middle / death for 20- and 50-over cricket; empty otherwise."""
    conditions = [
        (scheduled_overs == 20) & (over <= 5),
        (scheduled_overs == 20) & (over <= 14),
        (scheduled_overs == 20),
        (scheduled_overs == 50) & (over <= 9),
        (scheduled_overs == 50) & (over <= 39),
        (scheduled_overs == 50),
    ]
    choices = ["powerplay", "middle", "death"] * 2
    return pd.Series(np.select(conditions, choices, default=None), index=over.index)


def clean_tables(
    tables: dict[str, pd.DataFrame], team_map: dict[str, str], venues: pd.DataFrame
) -> dict[str, pd.DataFrame]:
    matches = tables["matches"].copy()
    deliveries = tables["deliveries"].copy()
    if matches.empty:
        return {**tables, "matches": matches, "deliveries": deliveries}

    # ---- teams: keep what Cricsheet called them, use the current name everywhere
    matches["team1_name_at_the_time"] = matches["team1"]
    matches["team2_name_at_the_time"] = matches["team2"]
    for col in TEAM_COLUMNS_MATCHES:
        matches[col] = matches[col].replace(team_map)
    for col in TEAM_COLUMNS_DELIVERIES:
        deliveries[col] = deliveries[col].replace(team_map)

    # ---- venues: one name per ground, and a city for every match where known
    matches["venue_name_at_the_time"] = matches["venue"]
    vmap = dict(zip(venues["name_in_data"], venues["clean_name"]))
    cmap = dict(zip(venues["name_in_data"], venues["clean_city"]))
    looked_up_city = matches["venue"].map(cmap).astype(object)
    matches["venue"] = matches["venue"].replace(vmap)
    matches["city"] = looked_up_city.fillna(matches["city"])
    # Fill remaining gaps with the most common city recorded for that ground.
    known = matches.dropna(subset=["city"]).groupby("venue")["city"].agg(lambda s: s.mode().iat[0])
    matches["city"] = matches["city"].fillna(matches["venue"].map(known))

    # ---- easy columns on every ball
    sched = deliveries["match_id"].map(matches.set_index("match_id")["scheduled_overs"])
    deliveries["over_number"] = deliveries["over"] + 1
    deliveries["phase"] = _phase(deliveries["over"], sched)
    deliveries["is_dot"] = deliveries["is_legal"] & (deliveries["runs_total"] == 0)
    deliveries["is_boundary"] = deliveries["is_four"] | deliveries["is_six"]
    deliveries["is_ball_faced"] = deliveries["wides"] == 0
    deliveries["bowler_runs"] = (
        deliveries["runs_batter"] + deliveries["wides"] + deliveries["noballs"]
    )
    deliveries["is_bowler_wicket"] = deliveries["wicket_kind"].isin(BOWLER_WICKET_KINDS)

    return {**tables, "matches": matches, "deliveries": deliveries}
