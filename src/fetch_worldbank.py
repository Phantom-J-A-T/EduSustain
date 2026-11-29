"""Download SUPPLEMENTARY World Bank indicators: school-age populations (denominators) and context measures.

The core dataset is the hackathon-provided files in data/raw/provided/. This script only adds what those
files lack.

Run once before the demo so the dashboard works offline:
    python src/fetch_worldbank.py

Writes:
    data/raw/worldbank/indicators_long.csv   one row per country-indicator-year (observed values only)
    data/raw/worldbank/countries.csv       country metadata (region, income group); aggregates removed
"""
from __future__ import annotations

import csv
import json
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "worldbank"

API = "https://api.worldbank.org/v2"
YEARS = "2000:2024"

# code -> short column name used everywhere else in the project
INDICATORS = {
    # Denominators: turn the provided out-of-school COUNTS into RATES
    "SP.PRM.TOTL.IN": "pop_primary_age",            # School-age population, primary (number)
    "SP.SEC.TOTL.IN": "pop_secondary_age",          # School-age population, secondary (number)
    # Context only (not in the vulnerability score)
    "SE.XPD.TOTL.GD.ZS": "edu_spend_gdp_pct",       # Government expenditure on education (% of GDP)
    "SE.PRM.ENRL.TC.ZS": "pupil_teacher_ratio_primary",
    "NY.GDP.PCAP.CD": "gdp_per_capita_usd",
    # Latest-signal cross-checks (more recent than the provided files; shown beside them, never mixed in)
    "SE.LPV.PRIM": "learning_poverty_pct",          # Learning poverty (World Bank / UIS)
    "SE.SEC.CMPT.LO.ZS": "lowsec_completion_pct",   # Lower-secondary completion rate (UIS)
    "SE.SEC.CMPT.LO.FE.ZS": "lowsec_completion_female_pct",
    "SE.SEC.CMPT.LO.MA.ZS": "lowsec_completion_male_pct",
    # AI-era workforce lens
    "SL.UEM.NEET.ZS": "youth_neet_pct",             # Youth not in education, employment or training (ILO)
    "IT.NET.USER.ZS": "internet_users_pct",         # Individuals using the Internet (ITU)
    # SDG 12 lens: how much of the school time a system delivers turns into learning, and at what scale
    "HD.HCI.EYRS": "expected_years_school",         # Expected years of school (World Bank Human Capital Index)
    "SE.PRM.ENRL": "pupils_primary",                # Primary education, pupils (UIS)
    "SE.SEC.ENRL": "pupils_secondary",              # Secondary education, pupils (UIS)
}


def get_json(url: str, retries: int = 3):
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(url, timeout=60) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception:  # network hiccup: back off and retry
            if attempt == retries - 1:
                raise
            time.sleep(2 * (attempt + 1))


def fetch_countries() -> list[dict]:
    data = get_json(f"{API}/country?format=json&per_page=400")
    rows = []
    for c in data[1]:
        if c["region"]["id"] == "NA":  # aggregates such as "World", "Sub-Saharan Africa"
            continue
        rows.append({
            "iso3": c["id"],
            "country": c["name"],
            "region": c["region"]["value"].strip(),
            "income_group": c["incomeLevel"]["value"].strip(),
        })
    return rows


def fetch_indicator(code: str) -> list[dict]:
    rows, page, pages = [], 1, 1
    while page <= pages:
        data = get_json(f"{API}/country/all/indicator/{code}?format=json&per_page=20000&date={YEARS}&page={page}")
        meta, records = data[0], data[1] or []
        pages = meta.get("pages", 1)
        for r in records:
            if r["value"] is None or not r["countryiso3code"]:
                continue
            rows.append({"iso3": r["countryiso3code"], "indicator": INDICATORS[code],
                         "year": int(r["date"]), "value": float(r["value"])})
        page += 1
    return rows


def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    countries = fetch_countries()
    with open(RAW / "countries.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["iso3", "country", "region", "income_group"])
        w.writeheader()
        w.writerows(countries)
    valid = {c["iso3"] for c in countries}
    print(f"countries: {len(countries)}")

    all_rows = []
    for code, name in INDICATORS.items():
        rows = [r for r in fetch_indicator(code) if r["iso3"] in valid]
        print(f"{code:<22} {name:<32} {len(rows):>6} obs, {len({r['iso3'] for r in rows}):>3} countries")
        all_rows.extend(rows)

    with open(RAW / "indicators_long.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["iso3", "indicator", "year", "value"])
        w.writeheader()
        w.writerows(all_rows)
    print(f"wrote {len(all_rows)} rows -> {RAW / 'indicators_long.csv'}")


if __name__ == "__main__":
    main()
