"""Extra data that Cricsheet does not have, from free sources that allow commercial use.

Three automatic tables, rebuilt by the GitHub build:

* ``player_profiles``: date of birth, country, batting hand, bowling style, role.
  Source: Wikidata (CC0) and English Wikipedia infoboxes (CC BY-SA 4.0), matched
  through the ESPNcricinfo IDs in the Cricsheet register (ODC-By).
* ``venue_places``: country and map position of every ground.
  Source: English Wikipedia (CC BY-SA 4.0) and Wikidata (CC0).
* ``match_weather``: afternoon and evening weather on match day, with a dew estimate.
  Source: NASA POWER (CC BY 4.0). Gridded data, about 50 km squares, not a ground station.

Hand-written files in ``lookups/manual/`` always win over the automatic values.
Every network call is best effort: if a source is down, that table is left out and
the rest of the build carries on.
"""

from __future__ import annotations

import json
import re
import time
import urllib.parse
import urllib.request
from io import BytesIO
from pathlib import Path
from typing import Callable, Iterable

import pandas as pd

USER_AGENT = "cricket-data-build/0.1 (open-data build script; python urllib)"
REGISTER_URL = "https://cricsheet.org/register/people.csv"
SPARQL_URL = "https://query.wikidata.org/sparql"
WIKI_API = "https://en.wikipedia.org/w/api.php"
POWER_URL = "https://power.larc.nasa.gov/api/temporal/hourly/point"
POWER_PARAMS = "T2M,RH2M,T2MDEW,WS2M,PRECTOTCORR"

# fetch(url, query_params, post_data) -> response bytes
Fetch = Callable[[str, "dict | None", "dict | None"], bytes]


# --------------------------------------------------------------------------- network
def http_fetch(url: str, params: dict | None = None, data: dict | None = None, retries: int = 6) -> bytes:
    """GET (or POST when ``data`` is given) with retries and a polite pause."""
    if params:
        url = f"{url}?{urllib.parse.urlencode(params)}"
    body = urllib.parse.urlencode(data).encode() if data else None
    last: Exception | None = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, data=body, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=120) as resp:
                return resp.read()
        except Exception as exc:  # noqa: BLE001 - network errors of every kind are retried
            last = exc
            wait = 5 * (attempt + 1) ** 2
            retry_after = getattr(getattr(exc, "headers", None), "get", lambda _k: None)("Retry-After")
            if retry_after and str(retry_after).isdigit():
                wait = max(wait, int(retry_after))
            time.sleep(min(wait, 120))
    raise RuntimeError(f"Could not fetch {url[:120]}: {last}")


def _chunks(items: list, size: int) -> Iterable[list]:
    for i in range(0, len(items), size):
        yield items[i : i + size]


def sparql(query: str, fetch: Fetch) -> list[dict]:
    raw = fetch(SPARQL_URL, None, {"query": query, "format": "json"})
    rows = json.loads(raw)["results"]["bindings"]
    return [{k: v["value"] for k, v in r.items()} for r in rows]


# --------------------------------------------------------------------------- wikitext
def strip_markup(text: str) -> str:
    text = re.sub(r"<ref[^>]*/>", "", text)
    text = re.sub(r"<ref.*?</ref>", "", text, flags=re.S)
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    text = re.sub(r"<br\s*/?>", "; ", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", text)  # [[a|b]] -> b
    for _ in range(3):  # {{nowrap|x}} -> x
        text = re.sub(r"\{\{(?:nowrap|small|nobr|abbr)\|([^{}|]*)(?:\|[^{}]*)?\}\}", r"\1", text, flags=re.I)
    text = re.sub(r"\{\{[^{}]*\}\}", "", text)
    text = text.replace("'''", "").replace("''", "")
    return re.sub(r"\s+", " ", text).strip(" ;,")


def infobox_fields(wikitext: str) -> dict[str, str]:
    """Return the raw fields of the first ``{{Infobox cricketer`` in ``wikitext``."""
    start = re.search(r"\{\{\s*Infobox[ _]cricketer", wikitext, flags=re.I)
    if not start:
        return {}
    box = wikitext[start.start() :]
    depth, j, current, parts = 0, 0, [], []
    while j < len(box):
        two = box[j : j + 2]
        if two in ("{{", "[["):
            depth += 1
            if depth > 1:
                current.append(two)
            j += 2
            continue
        if two in ("}}", "]]"):
            depth -= 1
            if depth == 0:
                break
            current.append(two)
            j += 2
            continue
        if box[j] == "|" and depth == 1:
            parts.append("".join(current))
            current = []
        else:
            current.append(box[j])
        j += 1
    parts.append("".join(current))
    fields: dict[str, str] = {}
    for part in parts[1:]:
        if "=" in part:
            key, value = part.split("=", 1)
            fields[key.strip().lower()] = value.strip()
    return fields


def parse_birth_date(raw: str) -> str | None:
    m = re.search(r"\{\{\s*birth[ _]date[^|]*\|\s*(\d{4})\s*\|\s*(\d{1,2})\s*\|\s*(\d{1,2})", raw, flags=re.I)
    if m:
        y, mo, d = (int(x) for x in m.groups())
        return f"{y:04d}-{mo:02d}-{d:02d}"
    return None


def batting_hand(text: str | None) -> str | None:
    if not text:
        return None
    t = text.lower()
    if "left" in t:
        return "left"
    if "right" in t:
        return "right"
    return None


def bowling_type(text: str | None) -> str | None:
    if not text:
        return None
    t = text.lower()
    if re.search(r"spin|off ?break|leg ?break|orthodox|wrist|googly|chinaman|slow left|off-?spin|leg-?spin", t):
        return "spin"
    if re.search(r"fast|medium|seam|swing|pace", t):
        return "pace"
    return None


def role_group(text: str | None) -> str | None:
    if not text:
        return None
    t = text.lower()
    if "keep" in t:
        return "wicket-keeper"
    if "all" in t and "round" in t:
        return "all-rounder"
    if "bowl" in t:
        return "bowler"
    if "bat" in t:
        return "batter"
    return None


def _clean_or_none(value: str | None) -> str | None:
    return strip_markup(value) or None if value else None


# --------------------------------------------------------------------------- players
def player_profiles(players: pd.DataFrame, fetch: Fetch, register: pd.DataFrame | None = None) -> pd.DataFrame:
    """One row per Cricsheet player with profile fields from Wikidata and Wikipedia."""
    players = players.drop_duplicates("player_id")[["player_id", "name"]].reset_index(drop=True)
    if register is None:
        register = pd.read_csv(BytesIO(fetch(REGISTER_URL, None, None)), dtype=str)
    reg = register.rename(columns={"identifier": "player_id"})
    keep = ["player_id"] + [c for c in ("key_cricinfo", "key_cricinfo_2") if c in reg.columns]
    out = players.merge(reg[keep].drop_duplicates("player_id"), on="player_id", how="left")
    out["cricinfo_id"] = out["key_cricinfo"] if "key_cricinfo" in out else None
    if "key_cricinfo_2" in out:
        out["cricinfo_id"] = out["cricinfo_id"].fillna(out["key_cricinfo_2"])
    out["cricinfo_id"] = out["cricinfo_id"].map(lambda x: str(x).split(".")[0] if pd.notna(x) else None)

    ids = sorted({x for x in out["cricinfo_id"] if isinstance(x, str) and x})
    wd: dict[str, dict] = {}
    for batch in _chunks(ids, 250):
        values = " ".join(f'"{i}"' for i in batch)
        q = f"""
        SELECT ?cid ?item ?dob ?countryLabel ?citizenLabel ?handLabel ?posLabel ?article WHERE {{
          VALUES ?cid {{ {values} }}
          ?item wdt:P2697 ?cid .
          OPTIONAL {{ ?item wdt:P569 ?dob }}
          OPTIONAL {{ ?item wdt:P1532 ?country }}
          OPTIONAL {{ ?item wdt:P27 ?citizen }}
          OPTIONAL {{ ?item wdt:P741 ?hand }}
          OPTIONAL {{ ?item wdt:P413 ?pos }}
          OPTIONAL {{ ?article schema:about ?item ; schema:isPartOf <https://en.wikipedia.org/> }}
          SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en". }}
        }}"""
        for r in sparql(q, fetch):
            d = wd.setdefault(r["cid"], {"wikidata_id": r["item"].rsplit("/", 1)[-1]})
            for key, val in (("wd_sport_countries", r.get("countryLabel")), ("wd_citizenships", r.get("citizenLabel"))):
                if val:
                    d.setdefault(key, set()).add(val)
            for key, val in (
                ("wd_dob", (r.get("dob") or "")[:10] or None),
                ("wd_hand", r.get("handLabel")),
                ("wd_role", r.get("posLabel")),
            ):
                if val and not d.get(key):
                    d[key] = val
            if r.get("article") and not d.get("wikipedia_title"):
                title = urllib.parse.unquote(r["article"].rsplit("/wiki/", 1)[-1]).replace("_", " ")
                d["wikipedia_title"] = title
        time.sleep(1)

    titles = sorted({d["wikipedia_title"] for d in wd.values() if d.get("wikipedia_title")})
    boxes: dict[str, dict] = {}
    for batch in _chunks(titles, 20):
        try:
            raw = fetch(
                WIKI_API,
                {
                    "action": "query", "prop": "revisions", "rvprop": "content", "rvslots": "main",
                    "titles": "|".join(batch), "redirects": 1, "format": "json", "formatversion": 2,
                    "maxlag": 5,
                },
                None,
            )
            data = json.loads(raw).get("query", {})
        except Exception as exc:  # noqa: BLE001 - keep what we have, skip this batch
            print(f"wikipedia batch skipped ({batch[0]}...): {exc}")
            time.sleep(10)
            continue
        renamed = {r["to"]: r["from"] for r in data.get("normalized", []) + data.get("redirects", [])}
        for page in data.get("pages", []):
            revs = page.get("revisions")
            if not revs:
                continue
            title = page["title"]
            while title in renamed:
                title = renamed.pop(title)
            boxes[title] = infobox_fields(revs[0]["slots"]["main"]["content"])
        time.sleep(1.5)

    rows = []
    for cid in out["cricinfo_id"]:
        d = wd.get(cid, {}) if isinstance(cid, str) else {}
        box = boxes.get(d.get("wikipedia_title", ""), {})
        bat = _clean_or_none(box.get("batting"))
        bowl = _clean_or_none(box.get("bowling"))
        role = _clean_or_none(box.get("role")) or d.get("wd_role")
        rows.append(
            {
                "wikidata_id": d.get("wikidata_id"),
                "wikipedia_title": d.get("wikipedia_title"),
                "date_of_birth": d.get("wd_dob") or parse_birth_date(box.get("birth_date", "")),
                # every country the player is listed as playing for; citizenship only if none
                "country": "; ".join(sorted(d.get("wd_sport_countries") or d.get("wd_citizenships") or []))
                or _clean_or_none(box.get("country")),
                "batting_hand": batting_hand(bat) or batting_hand(d.get("wd_hand")),
                "batting_style": bat,
                "bowling_style": bowl,
                "bowling_type": bowling_type(bowl),
                "role": role,
                "role_group": role_group(role),
            }
        )
    out = pd.concat([out[["player_id", "name", "cricinfo_id"]], pd.DataFrame(rows)], axis=1)
    out["source"] = out["wikidata_id"].map(lambda x: "wikidata/wikipedia" if x else None)
    return out


# --------------------------------------------------------------------------- venues
_STOP = {"stadium", "ground", "cricket", "the", "of", "and", "club", "international", "oval", "park", "sports"}


def _words(s: str) -> set[str]:
    return {w for w in re.findall(r"[a-z]+", s.lower()) if len(w) > 2 and w not in _STOP}


def venue_places(venues: pd.DataFrame, fetch: Fetch) -> pd.DataFrame:
    """``venues`` has columns venue, city. Returns country and latitude/longitude per venue."""
    rows = []
    for v in venues.drop_duplicates("venue").itertuples(index=False):
        name = str(v.venue)
        short = name.split(",")[0]
        city = "" if pd.isna(v.city) else str(v.city)
        query = f"{short} {city if city.lower() not in short.lower() else ''} cricket"
        row = {"venue": name, "city": city or None, "wikipedia_title": None, "wikidata_id": None,
               "latitude": None, "longitude": None, "country": None, "check": "not found"}
        try:
            data = json.loads(
                fetch(
                    WIKI_API,
                    {
                        "action": "query", "generator": "search", "gsrsearch": " ".join(query.split()),
                        "gsrlimit": 1, "prop": "coordinates|pageprops|description", "ppprop": "wikibase_item",
                        "format": "json", "formatversion": 2,
                    },
                    None,
                )
            )
            pages = data.get("query", {}).get("pages", [])
            if pages:
                p = pages[0]
                row["wikipedia_title"] = p["title"]
                row["wikidata_id"] = p.get("pageprops", {}).get("wikibase_item")
                if p.get("coordinates"):
                    row["latitude"] = p["coordinates"][0]["lat"]
                    row["longitude"] = p["coordinates"][0]["lon"]
                desc = (p.get("description") or "").lower()
                about_ground = any(w in desc for w in ("cricket", "stadium", "ground", "sports"))
                matched = (
                    bool(_words(short) & _words(p["title"]))
                    or not _words(short)
                    or bool(city and city.lower() in desc and about_ground)
                )
                row["check"] = "ok" if matched else "please check match"
                if matched and row["latitude"] is None:
                    row["check"] = "no map position"
        except Exception as exc:  # noqa: BLE001
            row["check"] = f"error: {exc}"[:120]
        rows.append(row)
        time.sleep(1)
    out = pd.DataFrame(rows)

    qids = sorted({q for q in out["wikidata_id"].dropna()})
    country: dict[str, str] = {}
    coords: dict[str, tuple[float, float]] = {}
    for batch in _chunks(qids, 200):
        values = " ".join(f"wd:{q}" for q in batch)
        q = (
            f"SELECT ?item ?countryLabel ?coord WHERE {{ VALUES ?item {{ {values} }} "
            "OPTIONAL { ?item wdt:P17 ?country } OPTIONAL { ?item wdt:P625 ?coord } "
            'SERVICE wikibase:label { bd:serviceParam wikibase:language "en". } }'
        )
        for r in sparql(q, fetch):
            qid = r["item"].rsplit("/", 1)[-1]
            if r.get("countryLabel") and not re.fullmatch(r"Q\d+", r["countryLabel"]):
                country.setdefault(qid, r["countryLabel"])
            m = re.match(r"Point\(([-\d.]+) ([-\d.]+)\)", r.get("coord", ""))
            if m:
                coords.setdefault(qid, (float(m.group(2)), float(m.group(1))))
    out["country"] = out["wikidata_id"].map(country)
    missing = out["latitude"].isna() & out["wikidata_id"].isin(coords.keys())
    out.loc[missing, "latitude"] = out.loc[missing, "wikidata_id"].map(lambda q: coords[q][0])
    out.loc[missing, "longitude"] = out.loc[missing, "wikidata_id"].map(lambda q: coords[q][1])
    out.loc[missing & (out["check"] == "no map position"), "check"] = "ok"
    # A wrong match must not give a wrong position: blank it until someone checks.
    bad = out["check"] == "please check match"
    out.loc[bad, ["latitude", "longitude", "country"]] = None
    out["source"] = "wikipedia/wikidata"
    return out


def apply_manual(auto: pd.DataFrame, manual_path: Path, key: str) -> pd.DataFrame:
    """Non-empty cells in the hand-written file replace the automatic ones."""
    if not manual_path.exists():
        return auto
    manual = pd.read_csv(manual_path, dtype=str, comment="#").dropna(subset=[key])
    if manual.empty:
        return auto
    out = auto.copy().astype(object)
    for col in manual.columns:
        if col not in out.columns:
            out[col] = None
    out = out.set_index(key)
    for record in manual.to_dict("records"):
        k = str(record.pop(key)).strip()
        if k not in out.index:
            out.loc[k] = None
        for col, val in record.items():
            if isinstance(val, str) and val.strip():
                out.loc[k, col] = val.strip()
        out.loc[k, "source"] = "manual"
        if "check" in out.columns:
            out.loc[k, "check"] = "ok"
    return out.reset_index()


# --------------------------------------------------------------------------- weather
def _window(values: dict, day: str, hours: Iterable[int]) -> list[float]:
    vals = [values.get(f"{day}{h:02d}") for h in hours]
    return [float(v) for v in vals if v is not None and float(v) > -900]


def _mean(xs: list[float]) -> float | None:
    return round(sum(xs) / len(xs), 1) if xs else None


def dew_risk(temp: float | None, dew_point: float | None, humidity: float | None) -> str | None:
    """Rough guide: dew forms when the air cools close to its dew point."""
    if temp is None or dew_point is None:
        return None
    spread = temp - dew_point
    if spread <= 3 or (humidity is not None and humidity >= 80):
        return "high"
    if spread <= 6 or (humidity is not None and humidity >= 65):
        return "medium"
    return "low"


def match_weather(matches: pd.DataFrame, places: pd.DataFrame, fetch: Fetch,
                  done: set[str] | None = None) -> pd.DataFrame:
    """Afternoon (2-6 PM) and evening (7-11 PM) local weather on the first day of each match."""
    done = done or set()
    m = matches.merge(places[["venue", "latitude", "longitude"]], on="venue", how="left")
    m = m[m["latitude"].notna() & ~m["match_id"].astype(str).isin(done)].copy()
    m["day"] = pd.to_datetime(m["date"]).dt.strftime("%Y%m%d")
    m = m[m["day"] >= "20010101"]  # NASA POWER hourly data starts in 2001
    m["year"] = m["day"].str[:4]
    rows = []
    for (venue, year), g in m.groupby(["venue", "year"]):
        lat, lon = float(g["latitude"].iat[0]), float(g["longitude"].iat[0])
        try:
            raw = fetch(
                POWER_URL,
                {
                    "parameters": POWER_PARAMS, "community": "RE", "latitude": round(lat, 4),
                    "longitude": round(lon, 4), "start": g["day"].min(), "end": g["day"].max(),
                    "format": "JSON", "time-standard": "LST",
                },
                None,
            )
            p = json.loads(raw)["properties"]["parameter"]
        except Exception as exc:  # noqa: BLE001
            print(f"weather skipped for {venue} {year}: {exc}")
            continue
        aft, eve = range(14, 19), range(19, 24)
        for r in g.itertuples(index=False):
            d = r.day
            et, edp, erh = (_mean(_window(p.get(k, {}), d, eve)) for k in ("T2M", "T2MDEW", "RH2M"))
            rain = _window(p.get("PRECTOTCORR", {}), d, range(24))
            rows.append(
                {
                    "match_id": str(r.match_id), "date": r.date, "venue": venue,
                    "afternoon_temp_c": _mean(_window(p.get("T2M", {}), d, aft)),
                    "afternoon_humidity_pct": _mean(_window(p.get("RH2M", {}), d, aft)),
                    "evening_temp_c": et, "evening_humidity_pct": erh, "evening_dew_point_c": edp,
                    "evening_wind_ms": _mean(_window(p.get("WS2M", {}), d, eve)),
                    "rain_mm_day": round(sum(rain), 1) if rain else None,
                    "dew_risk_evening": dew_risk(et, edp, erh),
                    "source": "NASA POWER",
                }
            )
        time.sleep(1)
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------- runner
SOURCES_MD = """# Extra data: sources and licences

| File | Source | Licence | Credit line |
|---|---|---|---|
| player_profiles | Wikidata; English Wikipedia infoboxes; Cricsheet register (ID matching) | CC0; CC BY-SA 4.0; ODC-By 1.0 | "Player details: Wikidata, Wikipedia (CC BY-SA 4.0), Cricsheet" |
| venue_places | English Wikipedia; Wikidata | CC BY-SA 4.0; CC0 | "Ground locations: Wikipedia (CC BY-SA 4.0)" |
| match_weather | NASA POWER (power.larc.nasa.gov) | CC BY 4.0 | "Weather: NASA Langley Research Center POWER Project" |
| ipl_auction, player_availability | Hand-written from Wikipedia "List of <year> Indian Premier League personnel changes" | CC BY-SA 4.0 | "Auction data: Wikipedia (CC BY-SA 4.0)" |
| pitch_notes | Hand-written, in our own words, from public match reports | Ours | none needed |

Notes:
- Weather is a model estimate for a grid square of roughly 50 km, not the ground itself. Match start
  times are not in Cricsheet, so both afternoon (2-6 PM) and evening (7-11 PM) local values are given.
  Multi-day matches use day 1. Only the datasets named in the build get weather (IPL, WPL, SMAT by default).
- `dew_risk_evening` is our rule of thumb: high when the evening air is within 3 C of its dew point or
  humidity is 80% or more; medium within 6 C or 65%.
- Wikipedia data is share-alike: if you publish these tables as a dataset, publish them under CC BY-SA too.
  Using them to make videos and graphics only needs the credit line.
- Hand-written files in `lookups/manual/` override the automatic values (`source` = manual).
- venue_places rows marked "please check match" found a Wikipedia page that may be the wrong ground,
  so their position is left blank. Add the right one to `lookups/manual/venue_places_manual.csv`.
"""


def build_extras(data_dir: Path, out_dir: Path, lookups: Path, weather_datasets: list[str],
                 previous_weather: Path | None = None, fetch: Fetch = http_fetch) -> dict[str, pd.DataFrame]:
    out_dir.mkdir(parents=True, exist_ok=True)
    manual = lookups / "manual"
    players, matches = [], []
    for folder in sorted(p for p in data_dir.iterdir() if p.is_dir() and p.resolve() != out_dir.resolve()):
        if (folder / "players.parquet").exists():
            players.append(pd.read_parquet(folder / "players.parquet"))
        if (folder / "matches.parquet").exists():
            mt = pd.read_parquet(folder / "matches.parquet")
            mt["dataset"] = folder.name
            matches.append(mt)
    tables: dict[str, pd.DataFrame] = {}

    if players:
        try:
            prof = player_profiles(pd.concat(players), fetch)
            tables["player_profiles"] = apply_manual(prof, manual / "players_manual.csv", "player_id")
        except Exception as exc:  # noqa: BLE001
            print(f"player_profiles skipped: {exc}")
    if matches:
        allm = pd.concat(matches, ignore_index=True)
        try:
            places = venue_places(allm[["venue", "city"]], fetch)
            places = apply_manual(places, manual / "venue_places_manual.csv", "venue")
            tables["venue_places"] = places
            wm = allm[allm["dataset"].isin(weather_datasets)]
            prev = pd.DataFrame()
            if previous_weather and previous_weather.exists():
                prev = pd.read_csv(previous_weather, dtype={"match_id": str})
            done = set(prev["match_id"].astype(str)) if "match_id" in prev else set()
            new = match_weather(wm, places, fetch, done=done)
            tables["match_weather"] = pd.concat([prev, new], ignore_index=True) if not prev.empty else new
        except Exception as exc:  # noqa: BLE001
            print(f"venue_places / match_weather skipped: {exc}")

    for name in ("ipl_auction", "player_availability", "pitch_notes"):
        path = manual / f"{name}.csv"
        if path.exists():
            tables[name] = pd.read_csv(path, dtype=str, comment="#")

    for name, df in tables.items():
        df.to_csv(out_dir / f"{name}.csv", index=False)
        print(f"{name}: {len(df):,} rows")
    (out_dir / "SOURCES.md").write_text(SOURCES_MD, encoding="utf-8")
    return tables
