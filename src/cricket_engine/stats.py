"""Ready-made player tables (per season and career) for Sheets, AI tools and videos.

Counting rules follow common scorecard conventions:

* Balls faced exclude wides. Bowler runs exclude byes and leg byes.
* Bowler wickets count bowled, caught, lbw, stumped and hit wicket (not run outs).
* Average = runs / dismissals. Strike rate = runs per 100 balls.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

PHASES = ["powerplay", "middle", "death"]


def _ratio(a: pd.Series, b: pd.Series, scale: float = 1.0) -> pd.Series:
    return (a * scale / b.replace(0, np.nan)).round(2)


def _with_match_info(deliveries: pd.DataFrame, matches: pd.DataFrame) -> pd.DataFrame:
    cols = ["match_id", "season", "year", "match_type", "gender"]
    return deliveries.merge(matches[cols], on="match_id", how="left")


def _player_key(df: pd.DataFrame, id_col: str, name_col: str) -> pd.Series:
    return df[id_col].fillna("name:" + df[name_col])


def batting_table(deliveries: pd.DataFrame, matches: pd.DataFrame, by_season: bool) -> pd.DataFrame:
    d = _with_match_info(deliveries, matches)
    d["player_id"] = _player_key(d, "batter_id", "batter")
    d["faced_dot"] = d["is_ball_faced"] & (d["runs_batter"] == 0)
    keys = ["player_id", "match_type", "gender"] + (["season"] if by_season else [])

    # Dismissals are credited to whoever was out (sometimes the non-striker).
    outs = d[d["player_out"].notna() & (d["wickets_on_ball"] > 0)].copy()
    name_to_id = dict(zip(d["batter"], d["player_id"]))
    outs["player_id"] = outs["player_out"].map(name_to_id).fillna("name:" + outs["player_out"])
    dismissals = outs.groupby(keys).size().rename("dismissals")

    per_innings = d.groupby(keys + ["match_id", "innings"])["runs_batter"].sum()
    g = d.groupby(keys)
    t = pd.DataFrame(
        {
            "player": g["batter"].agg(lambda s: s.mode().iat[0]),
            "team": g["batting_team"].agg(lambda s: s.mode().iat[0]),
            "innings": per_innings.groupby(keys).size(),
            "runs": g["runs_batter"].sum(),
            "balls": g["is_ball_faced"].sum(),
            "fours": g["is_four"].sum(),
            "sixes": g["is_six"].sum(),
            "dots": g["faced_dot"].sum(),
            "highest": per_innings.groupby(keys).max(),
            "fifties": per_innings.groupby(keys).apply(lambda s: ((s >= 50) & (s < 100)).sum()),
            "hundreds": per_innings.groupby(keys).apply(lambda s: (s >= 100).sum()),
        }
    ).join(dismissals).fillna({"dismissals": 0})
    t["not_outs"] = (t["innings"] - t["dismissals"]).clip(lower=0)
    t["average"] = _ratio(t["runs"], t["dismissals"])
    t["strike_rate"] = _ratio(t["runs"], t["balls"], 100)
    t["dot_pct"] = _ratio(t["dots"], t["balls"], 100)
    t["boundary_pct"] = _ratio(t["fours"] + t["sixes"], t["balls"], 100)

    for phase in PHASES:
        p = d[d["phase"] == phase].groupby(keys)
        runs, balls = p["runs_batter"].sum(), p["is_ball_faced"].sum()
        t[f"{phase}_runs"] = runs
        t[f"{phase}_balls"] = balls
        t[f"{phase}_strike_rate"] = _ratio(runs, balls, 100)

    t = t.reset_index()
    count_cols = [c for c in t.columns if c.endswith(("_runs", "_balls"))]
    t[count_cols] = t[count_cols].fillna(0).astype(int)
    t = t.astype({"dismissals": int, "not_outs": int})
    order = ["player", "player_id", "team", "match_type", "gender"] + (["season"] if by_season else [])
    return t[order + [c for c in t.columns if c not in order]].sort_values(
        (["season"] if by_season else []) + ["runs"], ascending=[True] * by_season + [False]
    )


def bowling_table(deliveries: pd.DataFrame, matches: pd.DataFrame, by_season: bool) -> pd.DataFrame:
    d = _with_match_info(deliveries, matches)
    d["player_id"] = _player_key(d, "bowler_id", "bowler")
    keys = ["player_id", "match_type", "gender"] + (["season"] if by_season else [])

    per_innings = d.groupby(keys + ["match_id", "innings"]).agg(
        w=("is_bowler_wicket", "sum"), r=("bowler_runs", "sum")
    )
    g = d.groupby(keys)
    t = pd.DataFrame(
        {
            "player": g["bowler"].agg(lambda s: s.mode().iat[0]),
            "team": g["bowling_team"].agg(lambda s: s.mode().iat[0]),
            "innings": per_innings.groupby(keys).size(),
            "balls": g["is_legal"].sum(),
            "runs_conceded": g["bowler_runs"].sum(),
            "wickets": g["is_bowler_wicket"].sum(),
            "dots": g["is_dot"].sum(),
            "fours_conceded": g["is_four"].sum(),
            "sixes_conceded": g["is_six"].sum(),
            "wides": g["wides"].sum(),
            "noballs": g["noballs"].sum(),
            "three_plus_wkts": per_innings["w"].ge(3).groupby(keys).sum(),
            "five_plus_wkts": per_innings["w"].ge(5).groupby(keys).sum(),
        }
    )
    t["overs"] = (t["balls"] // 6).astype(str) + "." + (t["balls"] % 6).astype(str)
    t["economy"] = _ratio(t["runs_conceded"], t["balls"], 6)
    t["average"] = _ratio(t["runs_conceded"], t["wickets"])
    t["strike_rate"] = _ratio(t["balls"], t["wickets"])
    t["dot_pct"] = _ratio(t["dots"], t["balls"], 100)

    for phase in PHASES:
        p = d[d["phase"] == phase].groupby(keys)
        balls, runs = p["is_legal"].sum(), p["bowler_runs"].sum()
        t[f"{phase}_balls"] = balls
        t[f"{phase}_runs"] = runs
        t[f"{phase}_wickets"] = p["is_bowler_wicket"].sum()
        t[f"{phase}_economy"] = _ratio(runs, balls, 6)

    t = t.reset_index()
    count_cols = [c for c in t.columns if c.endswith(("_balls", "_runs", "_wickets"))]
    t[count_cols] = t[count_cols].fillna(0).astype(int)
    order = ["player", "player_id", "team", "match_type", "gender"] + (["season"] if by_season else [])
    return t[order + [c for c in t.columns if c not in order]].sort_values(
        (["season"] if by_season else []) + ["wickets"], ascending=[True] * by_season + [False]
    )


def player_tables(deliveries: pd.DataFrame, matches: pd.DataFrame) -> dict[str, pd.DataFrame]:
    if deliveries.empty:
        return {}
    return {
        "batting_by_season": batting_table(deliveries, matches, by_season=True),
        "bowling_by_season": bowling_table(deliveries, matches, by_season=True),
        "batting_career": batting_table(deliveries, matches, by_season=False),
        "bowling_career": bowling_table(deliveries, matches, by_season=False),
    }
