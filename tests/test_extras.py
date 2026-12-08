import json
from pathlib import Path

import pandas as pd

from cricket_engine import extras

WIKITEXT = """{{Short description|Indian cricketer}}
{{Infobox cricketer
| name = Test Player
| birth_date = {{birth date and age|1988|11|5|df=yes}}
| batting = Right-handed<ref>x</ref>
| bowling = [[Off spin|Right-arm off break]]
| role = [[Batting (cricket)|Top-order batter]]
| country = India
}}
'''Test Player''' is a cricketer."""


def fake_fetch(url, params=None, data=None):
    if url == extras.SPARQL_URL:
        q = data["query"]
        if "P2697" in q:
            rows = [
                {"cid": {"value": "111"}, "item": {"value": "http://www.wikidata.org/entity/Q1"},
                 "dob": {"value": "1988-11-05T00:00:00Z"}, "countryLabel": {"value": "India"},
                 "article": {"value": "https://en.wikipedia.org/wiki/Test_Player"}},
            ]
        else:
            rows = [{"item": {"value": "http://www.wikidata.org/entity/Q9"}, "countryLabel": {"value": "India"},
                     "coord": {"value": "Point(72.83 18.94)"}}]
        return json.dumps({"results": {"bindings": rows}}).encode()
    if url == extras.WIKI_API and params.get("prop") == "revisions":
        page = {"title": "Test Player", "revisions": [{"slots": {"main": {"content": WIKITEXT}}}]}
        return json.dumps({"query": {"pages": [page]}}).encode()
    if url == extras.WIKI_API:
        if "Wankhede" in params["gsrsearch"]:  # no coordinates on Wikipedia: Wikidata fills them
            page = {"title": "Wankhede Stadium", "pageprops": {"wikibase_item": "Q9"}}
        elif "Barsapara" in params["gsrsearch"]:  # renamed ground, matched through its description
            page = {"title": "Assam Cricket Association Stadium", "pageprops": {"wikibase_item": "Q9"},
                    "description": "Cricket stadium in Guwahati, India"}
        else:
            page = {"title": "Some Other Place", "coordinates": [{"lat": 1, "lon": 1}],
                    "pageprops": {"wikibase_item": "Q9"}}
        return json.dumps({"query": {"pages": [page]}}).encode()
    if url == extras.POWER_URL:
        temp = {f"20240401{h:02d}": 20.0 for h in range(24)}
        dew = {f"20240401{h:02d}": 18.5 for h in range(24)}
        rh = {f"20240401{h:02d}": 70.0 for h in range(24)}
        rain = {f"20240401{h:02d}": 0.5 if h == 3 else -999.0 for h in range(24)}
        return json.dumps({"properties": {"parameter": {
            "T2M": temp, "T2MDEW": dew, "RH2M": rh, "WS2M": temp, "PRECTOTCORR": rain}}}).encode()
    raise AssertionError(url)


def test_infobox_parsing():
    box = extras.infobox_fields(WIKITEXT)
    assert extras.strip_markup(box["batting"]) == "Right-handed"
    assert extras.strip_markup(box["bowling"]) == "Right-arm off break"
    assert extras.strip_markup(box["role"]) == "Top-order batter"
    assert extras.parse_birth_date(box["birth_date"]) == "1988-11-05"


def test_classifiers():
    assert extras.bowling_type("Left-arm orthodox") == "spin"
    assert extras.bowling_type("Right-arm fast-medium") == "pace"
    assert extras.role_group("Wicket-keeper batter") == "wicket-keeper"
    assert extras.role_group("All-rounder") == "all-rounder"
    assert extras.batting_hand("Left-handed") == "left"


def test_player_profiles():
    players = pd.DataFrame({"player_id": ["a1", "b2"], "name": ["T Player", "Nobody"]})
    register = pd.DataFrame({"identifier": ["a1", "b2"], "key_cricinfo": ["111", None]})
    out = extras.player_profiles(players, fake_fetch, register=register).set_index("player_id")
    row = out.loc["a1"]
    assert row["date_of_birth"] == "1988-11-05"
    assert row["batting_hand"] == "right"
    assert row["bowling_type"] == "spin"
    assert row["role_group"] == "batter"
    assert row["country"] == "India"
    assert pd.isna(out.loc["b2", "wikidata_id"])


def test_venues_weather_and_manual(tmp_path: Path):
    venues = pd.DataFrame({
        "venue": ["Wankhede Stadium, Mumbai", "Tiny Ground", "Barsapara Cricket Stadium, Guwahati"],
        "city": ["Mumbai", "Nowhere", "Guwahati"],
    })
    places = extras.venue_places(venues, fake_fetch)
    p = places.set_index("venue")
    assert p.loc["Wankhede Stadium, Mumbai", "country"] == "India"
    assert p.loc["Wankhede Stadium, Mumbai", "latitude"] == 18.94
    assert p.loc["Wankhede Stadium, Mumbai", "check"] == "ok"
    assert p.loc["Barsapara Cricket Stadium, Guwahati", "check"] == "ok"
    assert p.loc["Tiny Ground", "check"] == "please check match"
    assert pd.isna(p.loc["Tiny Ground", "latitude"])

    manual = tmp_path / "venue_places_manual.csv"
    manual.write_text("# note\nvenue,country,latitude,longitude\nTiny Ground,Nepal,27.7,85.3\n")
    fixed = extras.apply_manual(places, manual, "venue").set_index("venue")
    assert fixed.loc["Tiny Ground", "country"] == "Nepal"
    assert fixed.loc["Tiny Ground", "source"] == "manual"

    matches = pd.DataFrame({"match_id": ["m1"], "date": ["2024-04-01"], "venue": ["Wankhede Stadium, Mumbai"]})
    w = extras.match_weather(matches, places, fake_fetch)
    r = w.iloc[0]
    assert r["evening_temp_c"] == 20.0
    assert r["evening_dew_point_c"] == 18.5
    assert r["dew_risk_evening"] == "high"
    assert r["rain_mm_day"] == 0.5
    assert extras.match_weather(matches, places, fake_fetch, done={"m1"}).empty


def test_manual_files_load():
    root = Path(__file__).resolve().parents[1] / "lookups" / "manual"
    auction = pd.read_csv(root / "ipl_auction.csv", dtype=str, comment="#")
    assert len(auction[auction["season"] == "2026"]) == 77
    assert auction["sold_price_lakh"].astype(int).max() == 2520
