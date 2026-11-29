"""Analytics on top of the vulnerability score.

1. robustness()   Monte Carlo over weightings: how stable is each country's rank?
2. peers()        nearest neighbours on the four components, plus which peers improved fastest
3. ai_lens()      education vulnerability against IMF AI preparedness: who faces a double deficit?
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from scoring import COMPONENTS, DEFAULT_WEIGHTS, MIN_COMPONENTS

KEYS = list(COMPONENTS)


# --------------------------------------------------------------------------- robustness
def robustness(scored: pd.DataFrame, weights: dict | None = None, n_draws: int = 2000,
               concentration: float = 8.0, top_n: int = 10, seed: int = 7) -> pd.DataFrame:
    """Re-rank every scored country under `n_draws` random weightings.

    Weights are drawn from a Dirichlet distribution centred on the chosen weights (default 30/30/20/20),
    alpha = concentration * weight: plausible alternative weightings that still sum to 1.
    Returns, per country: median rank, 10th-90th percentile rank band, share of draws in the top N.
    """
    d = scored[scored["score"].notna()].copy()
    if d.empty:
        return pd.DataFrame(columns=["iso3", "rank_median", "rank_p10", "rank_p90", "top_share"])
    comp = d[KEYS].to_numpy(dtype=float)                          # (N, 4) component scores, NaN = missing
    mask = ~np.isnan(comp)
    comp = np.nan_to_num(comp)
    rng = np.random.default_rng(seed)
    centre = {**DEFAULT_WEIGHTS, **(weights or {})}
    alpha = concentration * np.maximum(np.array([centre[k] for k in KEYS]), 0.02)
    W = rng.dirichlet(alpha, size=n_draws)                        # (S, 4)
    weighted = comp @ W.T                                         # (N, S)
    wsum = mask.astype(float) @ W.T
    scores = weighted / np.where(wsum > 0, wsum, np.nan)
    ranks = (-scores).argsort(axis=0).argsort(axis=0) + 1         # 1 = most vulnerable, per draw
    return pd.DataFrame({
        "iso3": d["iso3"].to_numpy(),
        "rank_median": np.median(ranks, axis=1),
        "rank_p10": np.percentile(ranks, 10, axis=1),
        "rank_p90": np.percentile(ranks, 90, axis=1),
        "top_share": (ranks <= top_n).mean(axis=1),
    })


# --------------------------------------------------------------------------- peers
def _change(ts: pd.DataFrame, iso3: str, indicator: str, since: int = 2010) -> tuple[float, int, int] | None:
    s = ts[(ts["iso3"] == iso3) & (ts["indicator"] == indicator) & (ts["year"] >= since)].sort_values("year")
    if len(s) < 2 or s["year"].iloc[-1] - s["year"].iloc[0] < 3:
        return None
    return float(s["value"].iloc[-1] - s["value"].iloc[0]), int(s["year"].iloc[0]), int(s["year"].iloc[-1])


def peers(scored: pd.DataFrame, ts: pd.DataFrame, iso3: str, k: int = 5) -> pd.DataFrame:
    """The k countries with the most similar component profile (Euclidean distance on 0-100 components,
    over components both countries have; at least MIN_COMPONENTS in common), with their progress on
    secondary net enrolment since 2010. Positive deviants (similar start, faster progress) are the ones
    worth learning from."""
    me = scored.loc[scored["iso3"] == iso3, KEYS]
    if me.empty:
        return pd.DataFrame()
    me = me.iloc[0].to_numpy(dtype=float)
    others = scored[(scored["iso3"] != iso3) & scored["score"].notna()].copy()
    comp = others[KEYS].to_numpy(dtype=float)
    both = ~np.isnan(comp) & ~np.isnan(me)
    n_common = both.sum(axis=1)
    diff = np.where(both, comp - me, 0.0)
    dist = np.sqrt((diff ** 2).sum(axis=1) / np.maximum(n_common, 1))   # RMS distance, comparable across coverage
    others["distance"] = np.where(n_common >= MIN_COMPONENTS, dist, np.nan)
    out = others.dropna(subset=["distance"]).nsmallest(k, "distance")
    progress = [_change(ts, i, "ner_secondary") for i in out["iso3"]]
    out["ner_change_pp"] = [p[0] if p else np.nan for p in progress]
    out["ner_change_span"] = [f"{p[1]}-{p[2]}" if p else None for p in progress]
    return out[["iso3", "country", "region", "score", "tier", "distance", "ner_change_pp", "ner_change_span"]]


# --------------------------------------------------------------------------- AI-era lens
QUADRANTS = {
    "Double deficit": "High education vulnerability and low AI preparedness. Foundational learning and digital "
                      "access both need investment before AI-era jobs arrive.",
    "Education first": "AI preparedness is ahead of the education pipeline. The binding constraint is getting "
                       "children into school and learning.",
    "Digital first": "Schooling is relatively strong but digital infrastructure and AI skills lag. Invest in "
                     "connectivity and digital skills in schools.",
    "Positioned": "Lower education vulnerability and higher AI preparedness. Focus on reskilling and keeping "
                  "curricula current.",
}
VULNERABLE_AT = 40.0   # High or Critical tier


def ai_lens(scored: pd.DataFrame) -> tuple[pd.DataFrame, float]:
    """Classify countries with both a vulnerability score and an AIPI value into four quadrants.
    The AIPI cut-off is the median of those countries, so the split is relative, not a fixed bar."""
    d = scored.dropna(subset=["score", "aipi"]).copy()
    if d.empty:
        return d, float("nan")
    cut = float(d["aipi"].median())
    vulnerable = d["score"] >= VULNERABLE_AT
    low_ai = d["aipi"] < cut
    d["quadrant"] = np.select(
        [vulnerable & low_ai, vulnerable & ~low_ai, ~vulnerable & low_ai],
        ["Double deficit", "Education first", "Digital first"], default="Positioned")
    return d, cut


# --------------------------------------------------------------------------- SDG 12 lens
SDG12_COLUMNS = ["waste_years", "waste_share_pct", "pupils_total", "pupil_years_lost_m",
                 "budget_pressure", "sdg12_score"]


def _norm(s: pd.Series) -> pd.Series:
    lo, hi = s.quantile(0.05), s.quantile(0.95)
    if pd.isna(lo) or hi == lo:
        return s * np.nan
    return ((s.clip(lo, hi) - lo) / (hi - lo) * 100).round(1)


def sdg12(df: pd.DataFrame) -> pd.DataFrame:
    """Where reusable materials and sustainability content in core curricula would reach furthest.

    waste_years        expected years of school minus learning-adjusted years: school time that does not
                       turn into learning (World Bank Human Capital Index, both 2020)
    waste_share_pct    that gap as a share of expected school time
    pupil_years_lost_m enrolled pupils (primary + secondary) x waste share, in millions: pupil-years delivered
                       each year that do not produce learning, and the books, classrooms and teacher time
                       spent on them
    budget_pressure    0 at 6% of GDP or more on education (top of the Education 2030 benchmark), 100 at 2% or less
    sdg12_score        mean of three 0-100 parts: waste share, scale (log of enrolled pupils) and budget
                       pressure; needs waste share and scale, budget pressure is used when reported
    """
    d = df.copy()
    eyrs, lays = d.get("expected_years_school"), d.get("lays")
    d["waste_years"] = (eyrs - lays).clip(lower=0).round(2)
    d["waste_share_pct"] = (d["waste_years"] / eyrs * 100).round(1)
    d["pupils_total"] = d.get("pupils_primary") + d.get("pupils_secondary")
    d["pupil_years_lost_m"] = (d["pupils_total"] * d["waste_share_pct"] / 100 / 1e6).round(2)
    d["budget_pressure"] = ((6 - d.get("edu_spend_gdp_pct")) / 4 * 100).clip(0, 100).round(1)
    parts = pd.DataFrame({
        "waste": _norm(d["waste_share_pct"]),
        "scale": _norm(np.log10(d["pupils_total"].where(d["pupils_total"] > 0))),
        "budget": d["budget_pressure"],
    })
    ok = parts["waste"].notna() & parts["scale"].notna()
    d["sdg12_score"] = parts.mean(axis=1, skipna=True).where(ok).round(1)
    d["sdg12_rank"] = d["sdg12_score"].rank(ascending=False, method="min")
    return d
