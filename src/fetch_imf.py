"""Download the IMF AI Preparedness Index (AIPI) from the IMF DataMapper API.

Source: IMF, "Gen-AI: Artificial Intelligence and the Future of Work", Staff Discussion Note SDN/2024/001
(Cazzaniga et al., January 2024). Index published April 2024; one observation per country (2023).
API: https://www.imf.org/external/datamapper/api/v1/{indicator}

Run:  python src/fetch_imf.py   -> data/raw/imf/aipi_long.csv
"""
from __future__ import annotations

import csv
import json
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "imf"
API = "https://www.imf.org/external/datamapper/api/v1"

# IMF code -> project column name. Scale 0-1, higher = better prepared.
INDICATORS = {
    "AI_PI": "aipi",          # AI Preparedness Index (overall)
    "DI": "aipi_digital",     # Digital infrastructure
    "HCLMP": "aipi_human",    # Human capital and labour-market policies
    "IEI": "aipi_innovation", # Innovation and economic integration
    "RE": "aipi_regulation",  # Regulation and ethics (the API mislabels this one; see SDN/2024/001)
}


def get_json(url: str, retries: int = 3):
    import requests  # the IMF endpoint rejects urllib's default client; requests works as-is

    for attempt in range(retries):
        try:
            resp = requests.get(url, timeout=60)
            resp.raise_for_status()
            return resp.json()
        except Exception:
            if attempt == retries - 1:
                raise
            time.sleep(2 * (attempt + 1))


def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    rows = []
    for code, name in INDICATORS.items():
        values = get_json(f"{API}/{code}")["values"][code]
        for iso3, by_year in values.items():
            for year, value in by_year.items():
                if value is not None:
                    rows.append({"iso3": iso3, "indicator": name, "year": int(year), "value": float(value)})
        print(f"{code:<6} {name:<16} {len(values):>4} countries")
    with open(RAW / "aipi_long.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["iso3", "indicator", "year", "value"])
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {len(rows)} rows -> {RAW / 'aipi_long.csv'}")


if __name__ == "__main__":
    main()
