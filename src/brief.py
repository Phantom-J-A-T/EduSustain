"""Country brief: a one-page, evidence-cited summary a planner can download or paste into a memo.

Two layers:
  1. build_facts()  -> every number in the brief, with its year and source (deterministic, always available)
  2. render_brief() -> Markdown brief from those facts (deterministic template, always available)
  3. ai_narrative() -> optional executive summary written by Claude, grounded ONLY in the facts JSON.
                       Used when the `anthropic` package is installed and credentials resolve
                       (ANTHROPIC_API_KEY or an `ant auth login` profile). Otherwise the template stands alone.
"""
from __future__ import annotations

import json
import math
from datetime import date

import pandas as pd

from recommendations import recommend
from scoring import COMPONENTS

MODEL = "claude-opus-5-5"

SOURCES = {
    "provided": "10alytics Education Track (OWID / UNESCO UIS / World Bank HCI)",
    "worldbank": "World Bank WDI",
    "imf": "IMF AI Preparedness Index (2024)",
    "derived": "Edustain calculation",
}

FACT_FIELDS = [
    # (column, label, unit, source key)
    ("oos_rate_pct", "Out-of-school rate, primary + secondary age", "%", "derived"),
    ("oos_count", "Children and youth out of school", "people", "provided"),
    ("lays", "Learning-adjusted years of school", "years", "provided"),
    ("ner_secondary", "Secondary net enrolment", "%", "provided"),
    ("ner_secondary_female", "Secondary net enrolment, girls", "%", "provided"),
    ("ner_secondary_male", "Secondary net enrolment, boys", "%", "provided"),
    ("adult_no_formal_edu_pct", "Adults with no formal education", "%", "provided"),
    ("learning_poverty_pct", "Learning poverty (latest signal)", "%", "worldbank"),
    ("lowsec_completion_pct", "Lower-secondary completion (latest signal)", "%", "worldbank"),
    ("edu_spend_gdp_pct", "Public education spending", "% of GDP", "worldbank"),
    ("pupil_teacher_ratio_primary", "Pupils per teacher, primary", "", "worldbank"),
    ("youth_neet_pct", "Youth not in education, employment or training", "%", "worldbank"),
    ("internet_users_pct", "Individuals using the internet", "%", "worldbank"),
    ("aipi", "AI Preparedness Index (0-1)", "", "imf"),
]


def _num(v):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return None
    return round(float(v), 2)


def build_facts(row: pd.Series, robust: pd.Series | None = None, peer_df: pd.DataFrame | None = None,
                quadrant: str | None = None) -> dict:
    facts = {
        "country": row["country"], "region": row["region"], "income_group": row["income_group"],
        "score": _num(row.get("score")), "tier": row.get("tier"),
        "rank": None if pd.isna(row.get("rank")) else int(row["rank"]),
        "components_observed": int(row.get("coverage", 0)),
        "components": {COMPONENTS[k]["label"]: _num(row.get(k)) for k in COMPONENTS},
        "indicators": [],
        "ai_quadrant": quadrant,
    }
    for col, label, unit, src in FACT_FIELDS:
        v = _num(row.get(col))
        if v is None:
            continue
        year = row.get(f"{col}_year")
        facts["indicators"].append({"name": label, "value": v, "unit": unit,
                                    "year": None if pd.isna(year) else int(year), "source": SOURCES[src]})
    if robust is not None and not robust.empty:
        facts["rank_range_p10_p90"] = [int(robust["rank_p10"]), int(robust["rank_p90"])]
        facts["share_of_weightings_in_top10"] = round(float(robust["top_share"]), 2)
    if peer_df is not None and not peer_df.empty:
        facts["similar_countries"] = [
            {"country": r.country, "score": _num(r.score),
             "secondary_enrolment_change_pp": _num(r.ner_change_pp), "period": r.ner_change_span}
            for r in peer_df.itertuples()]
    facts["recommendations"] = [{"area": r.category, "action": r.title, "evidence": r.evidence}
                                for r in recommend(row) if r.category != "Data gap"]
    facts["data_gaps"] = [r.title.replace("No recent data: ", "") for r in recommend(row) if r.category == "Data gap"]
    return facts


def _fmt_value(ind: dict) -> str:
    v, unit = ind["value"], ind["unit"]
    if unit == "people":
        return f"{v / 1e6:.1f} million" if v >= 1e6 else f"{v:,.0f}"
    if unit in ("%",):
        return f"{v:.1f}%"
    if unit == "years":
        return f"{v:.1f} years"
    if unit == "% of GDP":
        return f"{v:.1f}% of GDP"
    return f"{v:.2f}" if v < 1.5 else f"{v:.0f}"


def render_brief(facts: dict, narrative: str | None = None) -> str:
    lines = [f"# {facts['country']}: education priority brief", "",
             f"{facts['region']}, {facts['income_group']}. Prepared with Edustain on {date.today():%d %B %Y}.", ""]
    if facts["score"] is not None:
        lines += [f"**Vulnerability score {facts['score']:.1f} / 100, {facts['tier']} tier, rank {facts['rank']}.** "
                  f"Based on {facts['components_observed']} of 4 components."]
        if "rank_range_p10_p90" in facts:
            lo, hi = facts["rank_range_p10_p90"]
            span = f"stays at {lo}" if lo == hi else f"stays between {lo} and {hi} (10th to 90th percentile)"
            lines += [f"Across 2,000 alternative weightings the rank {span}, and the country is in the top 10 "
                      f"in {facts['share_of_weightings_in_top10']:.0%} of them."]
    else:
        lines += ["**Not scored.** Fewer than 3 of the 4 score components have data since 2012."]
    if facts.get("ai_quadrant"):
        lines += ["", f"AI-era position: **{facts['ai_quadrant']}**."]
    if narrative:
        lines += ["", "## Summary", "", narrative.strip()]
    lines += ["", "## Key indicators", "", "| Indicator | Value | Year | Source |", "|---|---|---|---|"]
    for ind in facts["indicators"]:
        lines.append(f"| {ind['name']} | {_fmt_value(ind)} | {ind['year'] or ''} | {ind['source']} |")
    lines += ["", "## Recommended actions", ""]
    for i, r in enumerate(facts["recommendations"], 1):
        lines.append(f"{i}. **{r['action']}** ({r['area']}). Evidence: {r['evidence']}")
    if facts.get("similar_countries"):
        lines += ["", "## Countries with a similar profile", "",
                  "| Country | Score | Secondary enrolment change | Period |", "|---|---|---|---|"]
        for p in facts["similar_countries"]:
            ch = "" if p["secondary_enrolment_change_pp"] is None else f"{p['secondary_enrolment_change_pp']:+.1f} pp"
            lines.append(f"| {p['country']} | {p['score']:.1f} | {ch} | {p['period'] or ''} |")
    if facts["data_gaps"]:
        lines += ["", "## Data gaps", "", "No recent data for: " + "; ".join(facts["data_gaps"]) + "."]
    lines += ["", "---", "Scores are decision support, not guaranteed outcomes. Weights are design assumptions; "
              "country averages hide sub-national inequality."]
    return "\n".join(lines)


SYSTEM_PROMPT = """You write short executive summaries for education ministry planners and development partners.
You are given a JSON object of facts about one country. Use only the numbers in that JSON, and give the year
whenever you cite a figure. Do not add statistics, comparisons or causes that the JSON does not contain.
If a dimension is listed under data_gaps, say the data is missing rather than guessing.
Write 3 short paragraphs in plain English (about 150 words in total): where the country stands and why,
what to do first, and what the AI-era readiness position means for the workforce pipeline. No headings,
no bullet points, no em dashes."""


def ai_narrative(facts: dict) -> tuple[str | None, str]:
    """Return (narrative, status). Never raises: any failure falls back to the template brief."""
    try:
        import anthropic
    except ImportError:
        return None, "AI summary off: install the `anthropic` package to enable it."
    try:
        client = anthropic.Anthropic()
        response = client.beta.messages.create(
            model=MODEL,
            max_tokens=16000,
            output_config={"effort": "low"},
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": json.dumps(facts, ensure_ascii=False)}],
        )
    except anthropic.AuthenticationError:
        return None, "AI summary off: no valid Anthropic credentials (set ANTHROPIC_API_KEY)."
    except anthropic.RateLimitError:
        return None, "AI summary unavailable: rate limited. Try again shortly."
    except anthropic.APIStatusError as e:
        return None, f"AI summary unavailable: API error {e.status_code}."
    except anthropic.APIConnectionError:
        return None, "AI summary unavailable: no connection to the Anthropic API."
    except Exception as e:  # missing credentials raise at construction time in some SDK versions
        return None, f"AI summary off: {type(e).__name__}."
    if response.stop_reason == "refusal":
        return None, "AI summary declined by the model; the template brief is shown."
    text = "".join(b.text for b in response.content if b.type == "text").replace("—", ", ").strip()
    return (text or None), f"AI summary written by {response.model}, grounded only in the figures below."
