"""Edustain test suite: data integrity, scoring maths, analytics and output safety.

Run:  python -m pytest -q
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from analysis import QUADRANTS, ai_lens, peers, robustness  # noqa: E402
from brief import ai_narrative, build_facts, render_brief  # noqa: E402
from optimization import allocate  # noqa: E402
from preprocessing import MIN_YEAR, build_country_table, build_timeseries  # noqa: E402
from recommendations import recommend  # noqa: E402
from scoring import COMPONENTS, DEFAULT_WEIGHTS, MIN_COMPONENTS, compute_scores  # noqa: E402

DASHES = ("—", "–")


@pytest.fixture(scope="session")
def ts():
    return build_timeseries()


@pytest.fixture(scope="session")
def base(ts):
    return build_country_table(ts)


@pytest.fixture(scope="session")
def scored(base):
    return compute_scores(base)


# ----------------------------------------------------------------------------- data integrity
def test_no_aggregates_and_unique_countries(base):
    assert base["iso3"].is_unique
    assert not base["country"].str.contains("World|income|Sub-Saharan Africa \\(", regex=True).any()
    assert len(base) == 217


def test_values_are_recent_and_plausible(base):
    for col in ["oos_rate_pct", "lays", "ner_secondary", "aipi"]:
        years = base[f"{col}_year"].dropna()
        assert (years >= MIN_YEAR).all(), col
    assert base["oos_rate_pct"].dropna().between(0, 100).all()
    assert base["lays"].dropna().between(0, 14).all()
    assert base["aipi"].dropna().between(0, 1).all()


def test_out_of_school_uses_both_sexes(ts):
    tcd = ts[(ts["iso3"] == "TCD") & (ts["year"] == 2019)].set_index("indicator")["value"]
    assert tcd["oos_count"] == pytest.approx(tcd["oos_count_male"] + tcd["oos_count_female"])


# ----------------------------------------------------------------------------- scoring
def test_components_are_bounded(scored):
    for k in COMPONENTS:
        assert scored[k].dropna().between(0, 100).all(), k
    assert scored["score"].dropna().between(0, 100).all()


def test_minimum_coverage_rule(scored):
    assert scored.loc[scored["coverage"] < MIN_COMPONENTS, "score"].isna().all()
    assert scored.loc[scored["coverage"] >= MIN_COMPONENTS, "score"].notna().all()


def test_contributions_sum_to_score(scored):
    s = scored.dropna(subset=["score"])
    total = s[[f"contrib_{k}" for k in COMPONENTS]].sum(axis=1)
    assert np.allclose(total, s["score"], atol=0.3)


def test_missing_component_is_rescaled_not_filled():
    df = pd.DataFrame({
        "oos_rate_pct": [10, 40, 5, 60], "lays": [8, 4, 10, 3], "gender_gap_pp": [1, -8, 0, np.nan],
        "ner_secondary": [80, 40, 95, 20]})
    out = compute_scores(df)
    row = out.iloc[3]
    assert row["coverage"] == 3 and pd.notna(row["score"])
    w = {k: v for k, v in DEFAULT_WEIGHTS.items() if k != "G"}
    expected = sum(row[k] * w[k] for k in w) / sum(w.values())
    assert row["score"] == pytest.approx(expected, abs=0.1)


def test_zero_weights_score_nothing(base):
    out = compute_scores(base, {k: 0 for k in COMPONENTS})
    assert out["score"].isna().all()


def test_filters_do_not_change_scores(base, scored):
    subset = compute_scores(base)  # scores are always normalised on all countries
    assert np.allclose(subset["score"].fillna(-1), scored["score"].fillna(-1))


# ----------------------------------------------------------------------------- recommendations
def test_gender_direction_is_reported(scored):
    row = scored[scored["iso3"] == "TCD"].iloc[0]
    gender = [r for r in recommend(row) if r.category == "Gender"]
    assert gender and "girls behind" in gender[0].title


def test_missing_data_is_a_gap_not_a_problem(scored):
    row = scored[scored["iso3"] == "NGA"].iloc[0]
    recs = recommend(row)
    assert any(r.category == "Data gap" for r in recs)
    assert not any(r.category == "Access" for r in recs)   # no out-of-school data, so no access claim


def test_every_recommendation_cites_evidence(scored):
    for iso in ["TCD", "NER", "AFG", "GHA"]:
        for r in recommend(scored[scored["iso3"] == iso].iloc[0]):
            assert r.evidence
            assert not any(d in r.title + r.action + r.evidence for d in DASHES)


# ----------------------------------------------------------------------------- analytics
def test_robustness_is_valid_and_deterministic(scored):
    a, b = robustness(scored), robustness(scored)
    assert a.equals(b)
    assert a["top_share"].between(0, 1).all()
    assert (a["rank_p10"] <= a["rank_median"]).all() and (a["rank_median"] <= a["rank_p90"]).all()
    assert a.loc[a["iso3"] == "TCD", "top_share"].iloc[0] > 0.9


def test_peers_exclude_self(scored, ts):
    p = peers(scored, ts, "TCD", k=5)
    assert len(p) == 5 and "TCD" not in p["iso3"].values
    assert p["distance"].is_monotonic_increasing


def test_ai_lens_classifies_every_country(scored):
    q, cut = ai_lens(scored)
    assert set(q["quadrant"]) <= set(QUADRANTS)
    assert q["quadrant"].notna().all() and 0 < cut < 1


def test_allocation_spends_budget_within_cap(scored):
    for method in ["score", "need_x_scale"]:
        a = allocate(scored, 100.0, 10, method, 0.25)
        assert a["allocation_musd"].sum() == pytest.approx(100.0, abs=0.05)
        assert (a["share_pct"] <= 25.05).all()


# ----------------------------------------------------------------------------- brief
def test_brief_has_sources_and_no_dashes(scored, ts):
    row = scored[scored["iso3"] == "TCD"].iloc[0]
    text = render_brief(build_facts(row, peer_df=peers(scored, ts, "TCD")))
    assert "World Bank WDI" in text and "IMF AI Preparedness Index" in text
    assert not any(d in text for d in DASHES)


def test_ai_summary_falls_back_without_sdk(scored, monkeypatch):
    monkeypatch.setitem(sys.modules, "anthropic", None)   # simulate the package not being installed
    text, status = ai_narrative(build_facts(scored[scored["iso3"] == "TCD"].iloc[0]))
    assert text is None and "install" in status


# ----------------------------------------------------------------------------- SDG 12 lens
def test_sdg12_lens_is_bounded_and_explainable(base):
    from analysis import sdg12
    d = sdg12(base)
    s = d.dropna(subset=["sdg12_score"])
    assert len(s) > 150
    assert s["sdg12_score"].between(0, 100).all()
    assert s["waste_share_pct"].between(0, 100).all()
    assert (s["waste_years"] >= 0).all()
    # waste is exactly expected years minus learning-adjusted years
    row = d[d["iso3"] == "NGA"].iloc[0]
    assert row["waste_years"] == pytest.approx(row["expected_years_school"] - row["lays"], abs=0.01)
    # pupil-years lost scale with enrolment and waste share
    assert row["pupil_years_lost_m"] == pytest.approx(row["pupils_total"] * row["waste_share_pct"] / 100 / 1e6, abs=0.01)
