from pathlib import Path

import pandas as pd

from cricket_engine.clean import clean_tables, load_lookups
from cricket_engine.ingest import build_tables, iter_match_files
from cricket_engine.stats import player_tables

FIXTURES = Path(__file__).parent / "fixtures"
REPO_LOOKUPS = Path(__file__).parent.parent / "lookups"


def cleaned(tmp_path):
    (tmp_path / "teams.csv").write_text(
        "name_in_data,clean_name,note\nTeam A,Team Alpha,renamed\n"
    )
    (tmp_path / "venues.csv").write_text(
        "name_in_data,clean_name,clean_city,note\n"
        "Synthetic Stadium,\"Synthetic Stadium, Testville\",Test City,adds city\n"
    )
    m, d, p = build_tables(iter_match_files(FIXTURES))
    team_map, venues = load_lookups(tmp_path)
    return clean_tables({"matches": m, "deliveries": d, "players": p}, team_map, venues)


def test_team_and_venue_renames(tmp_path):
    t = cleaned(tmp_path)
    m = t["matches"].set_index("match_id").loc["synthetic_t20"]
    assert m["team1"] == "Team Alpha"
    assert m["batting_first"] == "Team Alpha"
    assert m["team1_name_at_the_time"] == "Team A"
    assert m["venue"] == "Synthetic Stadium, Testville"
    assert m["venue_name_at_the_time"] == "Synthetic Stadium"
    assert m["city"] == "Test City"
    d = t["deliveries"]
    assert "Team A" not in set(d["batting_team"]) | set(d["bowling_team"])


def test_easy_columns(tmp_path):
    d = cleaned(tmp_path)["deliveries"]
    t20 = d[d["match_id"] == "synthetic_t20"]
    assert set(t20["phase"]) == {"powerplay"}
    assert t20["over_number"].min() == 1
    odi = d[d["match_id"] == "synthetic_no_result_dls"]
    assert set(odi["phase"]) == {"powerplay"}


def test_player_tables(tmp_path):
    t = cleaned(tmp_path)
    stats = player_tables(t["deliveries"], t["matches"])
    bat = stats["batting_by_season"].set_index("player")
    assert bat.loc["A Bat1", "runs"] == 4
    assert bat.loc["A Bat1", "balls"] == 2  # the wide does not count as faced
    assert bat.loc["A Bat1", "dismissals"] == 1
    assert bat.loc["A Bat1", "team"] == "Team Alpha"
    assert bat.loc["A Bat3", "dismissals"] == 0  # retired hurt is not out
    assert bat.loc["B Bat1", "sixes"] == 3
    assert bat.loc["B Bat1", "strike_rate"] == 475.0

    bowl = stats["bowling_by_season"].set_index("player")
    assert bowl.loc["B Bowl1", "balls"] == 4
    assert bowl.loc["B Bowl1", "runs_conceded"] == 12  # wide + no-ball count, nothing else extra
    assert bowl.loc["B Bowl1", "wickets"] == 1
    assert bowl.loc["B Bowl1", "overs"] == "0.4"
    assert bowl.loc["B Bat1", "runs_conceded"] == 4  # leg byes not charged to the bowler
    assert bowl.loc["B Bowl1", "powerplay_runs"] == 12

    career = stats["batting_career"]
    assert "season" not in career.columns


def test_repo_lookups_are_valid():
    team_map, venues = load_lookups(REPO_LOOKUPS)
    assert team_map["Delhi Daredevils"] == "Delhi Capitals"
    assert team_map["Kings XI Punjab"] == "Punjab Kings"
    assert not venues["name_in_data"].duplicated().any()
    assert venues["clean_city"].notna().all()
    # A clean name must never itself be renamed again (no chains).
    assert not set(team_map.values()) & {k for k, v in team_map.items() if k != v}
    loops = set(venues["clean_name"]) & set(
        venues.loc[venues["name_in_data"] != venues["clean_name"], "name_in_data"]
    )
    assert not loops


def test_empty_lookups_change_nothing():
    m, d, p = build_tables(iter_match_files(FIXTURES))
    team_map, venues = load_lookups(None)
    t = clean_tables({"matches": m, "deliveries": d, "players": p}, team_map, venues)
    assert list(t["matches"]["team1"]) == list(m["team1"])
    pd.testing.assert_series_equal(t["matches"]["venue"], m["venue"])
