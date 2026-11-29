"""Export the Python engine's output for the web app (web/).

The web app recomputes the weighted score live (so planners can change weights in the browser), but every
input is produced here: normalised components, raw indicators with years, recommendations, peers and the
reference scores at default weights (used by the web parity test).

Run:  python src/export_web.py   -> web/src/data/edustain.json, web/public/data/ts/{ISO3}.json
"""
from __future__ import annotations

import json
import math
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from analysis import SDG12_COLUMNS, peers, sdg12
from preprocessing import build_country_table, build_timeseries
from recommendations import recommend
from scoring import COMPONENTS, DEFAULT_WEIGHTS, MIN_COMPONENTS, compute_scores

ROOT = Path(__file__).resolve().parents[1]
OUT_JSON = ROOT / "web" / "src" / "data" / "edustain.json"
OUT_TS = ROOT / "web" / "public" / "data" / "ts"
OUT_PUBLIC = ROOT / "web" / "public" / "data" / "edustain.json"

INDICATORS = [
    "oos_rate_pct", "oos_count", "lays", "ner_secondary", "ner_secondary_female", "ner_secondary_male",
    "ner_primary", "ner_primary_female", "ner_primary_male", "gender_gap_pp", "ger_tertiary_female",
    "ger_tertiary_male", "adult_no_formal_edu_pct", "learning_poverty_pct", "lowsec_completion_pct",
    "lowsec_completion_female_pct", "lowsec_completion_male_pct", "edu_spend_gdp_pct",
    "pupil_teacher_ratio_primary", "gdp_per_capita_usd", "youth_neet_pct", "internet_users_pct",
    "aipi", "aipi_digital", "aipi_human", "aipi_innovation", "aipi_regulation",
    "expected_years_school", "pupils_primary", "pupils_secondary",
]
TS_INDICATORS = ["oos_rate_pct", "oos_count", "ner_secondary", "ner_secondary_female", "ner_secondary_male",
                 "gap_ner_secondary_pp", "lays", "lowsec_completion_pct", "edu_spend_gdp_pct", "youth_neet_pct",
                 "internet_users_pct"]


def clean(v):
    if v is None:
        return None
    if isinstance(v, (np.floating, float)):
        return None if math.isnan(v) else round(float(v), 4)
    if isinstance(v, (np.integer,)):
        return int(v)
    return v


def main() -> None:
    ts = build_timeseries()
    base = build_country_table(ts)
    scored = sdg12(compute_scores(base))

    countries = []
    for _, row in scored.iterrows():
        ind = {}
        for col in INDICATORS:
            v = clean(row.get(col))
            if v is not None:
                y = row.get(f"{col}_year")
                ind[col] = {"v": v, "y": None if pd.isna(y) else int(y)}
        if "gender_gap_pp" in ind:
            ind["gender_gap_pp"]["basis"] = row.get("gender_gap_pp_basis")
        pr = peers(scored, ts, row["iso3"]) if pd.notna(row["score"]) else pd.DataFrame()
        countries.append({
            "iso3": row["iso3"], "name": row["country"], "region": row["region"], "income": row["income_group"],
            "components": {k: clean(row[k]) for k in COMPONENTS},
            "coverage": int(row["coverage"]),
            "refScore": clean(row["score"]),
            "quality": row["quality_note"] if isinstance(row.get("quality_note"), str) else None,
            "ind": ind,
            "recs": [{"category": r.category, "title": r.title, "action": r.action, "evidence": r.evidence,
                      "sdg": r.sdg, "priority": r.priority} for r in recommend(row)],
            "sdg12": {c: clean(row[c]) for c in SDG12_COLUMNS + ["sdg12_rank"]},
            "peers": [{"iso3": p.iso3, "distance": clean(p.distance), "nerChange": clean(p.ner_change_pp),
                       "span": p.ner_change_span if isinstance(p.ner_change_span, str) else None} for p in pr.itertuples()],
        })

    # Normalisation bounds (5th / 95th percentile of each raw component) so the web app's what-if tool
    # rescales a changed indicator exactly the way scoring.py does.
    bounds = {k: [round(float(scored[f"raw_{k}"].quantile(0.05)), 6), round(float(scored[f"raw_{k}"].quantile(0.95)), 6)]
              for k in COMPONENTS}
    meta = {
        "bounds": bounds,
        "generated": date.today().isoformat(),
        "defaultWeights": DEFAULT_WEIGHTS,
        "minComponents": MIN_COMPONENTS,
        "components": {k: {"label": v["label"], "desc": v["desc"]} for k, v in COMPONENTS.items()},
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps({"meta": meta, "countries": countries}, ensure_ascii=False, separators=(",", ":"), allow_nan=False),
                        encoding="utf-8")
    OUT_PUBLIC.parent.mkdir(parents=True, exist_ok=True)
    OUT_PUBLIC.write_text(OUT_JSON.read_text(encoding="utf-8"), encoding="utf-8")

    OUT_TS.mkdir(parents=True, exist_ok=True)
    sub = ts[ts["indicator"].isin(TS_INDICATORS)]
    for iso, g in sub.groupby("iso3"):
        series = {k: [[int(y), round(float(v), 3)] for y, v in zip(s["year"], s["value"])]
                  for k, s in g.sort_values("year").groupby("indicator")}
        (OUT_TS / f"{iso}.json").write_text(json.dumps(series, separators=(",", ":"), allow_nan=False), encoding="utf-8")
    print(f"exported {len(countries)} countries -> {OUT_JSON} ({OUT_JSON.stat().st_size / 1024:.0f} KB), "
          f"{sub['iso3'].nunique()} time-series files")


if __name__ == "__main__":
    main()
