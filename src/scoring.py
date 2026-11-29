"""Edustain Educational Vulnerability Score.

    V = wE*E + wL*L + wG*G + wA*A      (default weights 0.30 / 0.30 / 0.20 / 0.20)

Components (higher = more vulnerable), built from the hackathon-provided datasets:

    E  Educational exclusion  out-of-school children & youth (primary + secondary age) as a % of the
                              school-age population  -> a RATE, so large and small countries compare fairly
    L  Learning deficit       Learning-Adjusted Years of School (LAYS), inverted: fewer = worse
    G  Gender disparity       |female - male| net enrolment rate, secondary (primary if secondary missing), pp
    A  Access deficit         100 - secondary net enrolment rate (mean of female and male rates)

Each component is min-max normalised to 0-100 across countries after clipping to the 5th-95th percentile,
so one outlier cannot squash everyone else.

Missing data: a country is scored only if at least MIN_COMPONENTS of the 4 components are observed.
Missing components are dropped and the remaining weights re-scaled to sum to 1 (never filled with a
default value); `coverage` reports how many were observed.

The weights are design assumptions for decision support, not empirically estimated coefficients.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

DEFAULT_WEIGHTS = {"E": 0.30, "L": 0.30, "G": 0.20, "A": 0.20}
MIN_COMPONENTS = 3

COMPONENTS = {
    "E": {"label": "Educational exclusion", "raw": "raw_E", "source": "oos_rate_pct",
          "desc": "Out-of-school children & youth, % of school-age population"},
    "L": {"label": "Learning deficit", "raw": "raw_L", "source": "lays",
          "desc": "Learning-Adjusted Years of School (inverted)"},
    "G": {"label": "Gender disparity", "raw": "raw_G", "source": "gender_gap_pp",
          "desc": "|Female − male| net enrolment rate (pp)"},
    "A": {"label": "Access deficit", "raw": "raw_A", "source": "ner_secondary",
          "desc": "100 − secondary net enrolment rate (%)"},
}

TIERS = [(60, "Critical"), (40, "High"), (20, "Moderate"), (0, "Low")]
TIER_COLORS = {"Critical": "#d03b3b", "High": "#ec835a", "Moderate": "#fab219", "Low": "#0ca30c",
               "Insufficient data": "#9aa0a6"}


def normalise(s: pd.Series, lo_q: float = 0.05, hi_q: float = 0.95) -> pd.Series:
    lo, hi = s.quantile(lo_q), s.quantile(hi_q)
    if pd.isna(lo) or hi == lo:
        return s * np.nan
    return ((s.clip(lo, hi) - lo) / (hi - lo) * 100).round(1)


def tier_for(score: float) -> str:
    if pd.isna(score):
        return "Insufficient data"
    for threshold, name in TIERS:
        if score >= threshold:
            return name
    return "Low"


def compute_scores(df: pd.DataFrame, weights: dict | None = None) -> pd.DataFrame:
    w = {**DEFAULT_WEIGHTS, **(weights or {})}
    out = df.copy()

    out["raw_E"] = out["oos_rate_pct"].clip(upper=100)
    out["raw_L"] = -out["lays"]                       # negated so that higher = worse before normalising
    out["raw_G"] = out["gender_gap_pp"].abs()
    out["raw_A"] = 100 - out["ner_secondary"].clip(upper=100)

    for k, meta in COMPONENTS.items():
        out[k] = normalise(out[meta["raw"]])

    comp = out[list(COMPONENTS)]
    weight_vec = pd.Series(w)[list(COMPONENTS)]
    observed = comp.notna()
    weight_sum = observed.mul(weight_vec, axis=1).sum(axis=1)
    weighted = comp.fillna(0).mul(weight_vec, axis=1).sum(axis=1)

    out["coverage"] = observed.sum(axis=1)
    out["score"] = np.where((out["coverage"] >= MIN_COMPONENTS) & (weight_sum > 0),
                            (weighted / weight_sum.replace(0, np.nan)).round(1), np.nan)
    # Contribution of each component to the final score (points), for the explainability chart
    for k in COMPONENTS:
        out[f"contrib_{k}"] = (out[k].fillna(0) * w[k] / weight_sum.replace(0, np.nan)).where(out["score"].notna()).round(1)

    out["tier"] = out["score"].apply(tier_for)
    out["rank"] = out["score"].rank(ascending=False, method="min")
    return out


def top_driver(row: pd.Series) -> str | None:
    contribs = {k: row.get(f"contrib_{k}") for k in COMPONENTS}
    contribs = {k: v for k, v in contribs.items() if pd.notna(v)}
    if not contribs:
        return None
    return COMPONENTS[max(contribs, key=contribs.get)]["label"]
