import zipfile
from pathlib import Path

import pandas as pd

from cricket_engine.cli import main
from cricket_engine.ingest import build_tables, iter_match_files

FIXTURES = Path(__file__).parent / "fixtures"


def tables():
    return build_tables(iter_match_files(FIXTURES))


def test_keeps_every_match_and_result():
    matches, _, _ = tables()
    assert set(matches["result"]) == {"win", "no result"}
    assert len(matches) == 2


def test_match_row_fields():
    matches, _, _ = tables()
    m = matches.set_index("match_id").loc["synthetic_t20"]
    assert m["winner"] == "Team B"
    assert m["batting_first"] == "Team A"
    assert m["win_by_wickets"] == 9
    assert m["innings1_runs"] == 18
    assert m["innings2_runs"] == 19
    assert m["season"] == "2024"
    assert m["year"] == 2024
    assert m["date"] == "2024-04-01"


def test_split_season_and_no_result():
    matches, deliveries, _ = tables()
    m = matches.set_index("match_id").loc["synthetic_no_result_dls"]
    assert m["season"] == "2007/08"
    assert m["year"] == 2007
    assert pd.isna(m["winner"])
    d = deliveries[deliveries["match_id"] == "synthetic_no_result_dls"]
    assert d["batting_team_won"].isna().all()


def test_scoreboard_before_each_ball():
    _, deliveries, _ = tables()
    inn1 = deliveries[(deliveries["match_id"] == "synthetic_t20") & (deliveries["innings"] == 1)]
    # Wide and no-ball are not legal balls.
    assert inn1["is_legal"].sum() == 6
    # Last ball: 14 runs, 1 wicket (retired hurt does not count), 5 legal balls before it.
    last = inn1.iloc[-1]
    assert (last["runs_before"], last["wickets_before"], last["legal_balls_before"]) == (14, 1, 5)
    assert inn1["wickets_on_ball"].sum() == 1
    assert inn1.iloc[2]["fielders"] == "B Bat2"
    assert inn1.iloc[4]["review_decision"] == "struck down"


def test_boundaries():
    _, deliveries, _ = tables()
    inn1 = deliveries[(deliveries["match_id"] == "synthetic_t20") & (deliveries["innings"] == 1)]
    assert inn1["is_four"].sum() == 1  # the all-run four is not a boundary
    assert inn1["is_six"].sum() == 1


def test_chase_target_and_revised_overs():
    _, deliveries, _ = tables()
    chase = deliveries[(deliveries["match_id"] == "synthetic_t20") & (deliveries["innings"] == 2)]
    assert (chase["target"] == 19).all()
    assert (chase["balls_available"] == 120).all()
    assert chase["batting_team_won"].all()
    dls = deliveries[(deliveries["match_id"] == "synthetic_no_result_dls") & (deliveries["innings"] == 2)]
    assert (dls["balls_available"] == 105).all()  # 17.3 overs


def test_players_table():
    _, _, players = tables()
    assert dict(zip(players["player_id"], players["name"]))["b1"] == "B Bat1"


def test_filters():
    matches, _, _ = build_tables(iter_match_files(FIXTURES), match_types={"T20"})
    assert list(matches["match_id"]) == ["synthetic_t20"]
    matches, _, _ = build_tables(iter_match_files(FIXTURES), gender="female")
    assert list(matches["match_id"]) == ["synthetic_no_result_dls"]


def test_cli_build_from_zip(tmp_path):
    src = tmp_path / "sample_json.zip"
    with zipfile.ZipFile(src, "w") as zf:
        for path in FIXTURES.glob("*.json"):
            zf.write(path, path.name)
    out = tmp_path / "out"
    main(["build", "--src", str(src), "--out", str(out), "--name", "sample"])

    for name in ("matches", "deliveries", "players"):
        assert (out / f"{name}.parquet").exists()
        assert (out / f"{name}.csv.gz").exists()
    assert len(pd.read_csv(out / "matches.csv.gz")) == 2
    summary = (out / "SUMMARY.md").read_text()
    assert "Matches: 2" in summary
    assert "Cricsheet" in summary
