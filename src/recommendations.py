"""Explainable, rule-based intervention recommendations.

Every recommendation cites the observed indicator value and year that triggered it.
Missing indicators produce a *data gap* notice, never an assumed problem.
"""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

# Thresholds are transparent design choices; benchmarks noted where an international one exists.
OOS_RATE_HIGH = 20.0       # % of primary + secondary school-age children & youth out of school (global avg ~16%)
LAYS_LOW = 6.0             # learning-adjusted years; < 6 means less than a full primary cycle of effective learning
GENDER_GAP_HIGH = 5.0      # percentage points, net enrolment
NER_SECONDARY_LOW = 60.0   # % secondary net enrolment
ADULT_NO_EDU_HIGH = 30.0   # % of adults with no formal education
PTR_HIGH = 40.0            # pupils per teacher, primary (40:1 is a commonly cited ceiling)
SPEND_LOW = 4.0            # % of GDP; Education 2030 Framework for Action benchmark is 4–6%


@dataclass
class Recommendation:
    category: str          # Access, Learning, Gender, Retention, Teachers, Financing, Community, Sustainability, Data gap
    title: str
    action: str
    evidence: str
    sdg: str
    priority: int          # 1 = highest


def _fmt(row: pd.Series, col: str, unit: str = "%", digits: int = 1) -> str:
    year = row.get(f"{col}_year")
    year_txt = f" ({int(year)})" if pd.notna(year) else ""
    return f"{row[col]:.{digits}f}{unit}{year_txt}"


def _has(row: pd.Series, col: str) -> bool:
    return col in row and pd.notna(row[col])


def recommend(row: pd.Series) -> list[Recommendation]:
    recs: list[Recommendation] = []

    # --- Access ---------------------------------------------------------------
    if _has(row, "oos_rate_pct"):
        if row["oos_rate_pct"] >= OOS_RATE_HIGH:
            n = row.get("oos_count")
            count = ""
            if pd.notna(n):
                count = f"; about {n / 1e6:.1f} million children and youth" if n >= 1e6 else f"; about {n:,.0f} children and youth"
            recs.append(Recommendation(
                "Access", "Targeted school access interventions",
                "Prioritise school places, safe transport and conditional cash transfers in the districts with the "
                "most out-of-school children; pair with community enrolment drives.",
                f"Out-of-school rate {_fmt(row, 'oos_rate_pct')}{count}.", "SDG 4.1, 10", 1))
    else:
        recs.append(_gap("out-of-school children"))

    # --- Learning -------------------------------------------------------------
    if _has(row, "lays"):
        if row["lays"] < LAYS_LOW:
            recs.append(Recommendation(
                "Learning", "Foundational literacy and numeracy programme",
                "Fund structured pedagogy (teacher guides + decodable readers), teaching at the right level, and "
                "early-grade reading assessments to track progress.",
                f"Learning-adjusted years of school {_fmt(row, 'lays', unit=' yrs')}: children gain less than "
                f"{LAYS_LOW:.0f} years of effective learning.", "SDG 4.1.1", 1))
    else:
        recs.append(_gap("learning-adjusted years of school"))

    # --- Gender ---------------------------------------------------------------
    if _has(row, "gender_gap_pp"):
        gap = row["gender_gap_pp"]
        if abs(gap) >= GENDER_GAP_HIGH:
            behind = "girls" if gap < 0 else "boys"
            level = row.get("gender_gap_pp_basis", "secondary")
            f, m = row.get(f"ner_{level}_female"), row.get(f"ner_{level}_male")
            action = ("Scholarships and stipends for girls, safe sanitation facilities, and action on early marriage "
                      "and school-related gender-based violence." if behind == "girls" else
                      "Re-engagement and second-chance programmes for boys, addressing child labour and early "
                      "drop-out into informal work.")
            detail = f"female {f:.1f}% vs male {m:.1f}%, " if pd.notna(f) and pd.notna(m) else ""
            recs.append(Recommendation(
                "Gender", f"Gender-inclusive enrolment initiative ({behind} behind)", action,
                f"Net enrolment, {level}: {detail}gap {abs(gap):.1f} pp ({int(row['gender_gap_pp_year'])}).",
                "SDG 4.5, 5", 2))
    else:
        recs.append(_gap("sex-disaggregated enrolment"))

    # --- Retention / secondary access -----------------------------------------
    if _has(row, "ner_secondary"):
        if row["ner_secondary"] < NER_SECONDARY_LOW:
            recs.append(Recommendation(
                "Retention", "Primary-to-secondary transition support",
                "Expand secondary capacity near feeder primaries, early-warning systems for drop-out risk, "
                "and remove exam/fee barriers at transition.",
                f"Secondary net enrolment {_fmt(row, 'ner_secondary')}.", "SDG 4.1.2", 1))
    else:
        recs.append(_gap("secondary net enrolment"))

    # --- Adult education stock (provided basic_edu_share) ---------------------
    if _has(row, "adult_no_formal_edu_pct") and row["adult_no_formal_edu_pct"] >= ADULT_NO_EDU_HIGH:
        recs.append(Recommendation(
            "Community", "Adult & family literacy alongside schooling",
            "A large share of parents never attended school. Pair child-focused programmes with adult literacy "
            "classes and parent engagement, which raise enrolment and home learning support.",
            f"Adults with no formal education {_fmt(row, 'adult_no_formal_edu_pct', digits=0)}.", "SDG 4.6", 3))

    # --- Teachers & materials (SDG 12) — World Bank context -------------------
    if _has(row, "pupil_teacher_ratio_primary") and row["pupil_teacher_ratio_primary"] > PTR_HIGH:
        recs.append(Recommendation(
            "Teachers", "Teacher deployment and reusable learning materials",
            "Recruit and redeploy teachers to over-crowded schools. Because each teacher serves large classes, "
            "durable textbook pools (school-owned, re-issued yearly) and open educational resources stretch the "
            "materials budget further than single-use workbooks.",
            f"Pupil-teacher ratio {_fmt(row, 'pupil_teacher_ratio_primary', unit=':1', digits=0)} (World Bank).",
            "SDG 4.c, 12.5", 2))

    # --- Financing & resource efficiency (SDG 12) — World Bank context ---------
    if _has(row, "edu_spend_gdp_pct") and row["edu_spend_gdp_pct"] < SPEND_LOW:
        recs.append(Recommendation(
            "Financing", "Resource-efficient spending plan",
            "Public education spending is below the 4% of GDP benchmark. Protect the budget, and make each unit "
            "go further: multi-year textbook reuse and rental schemes, pooled procurement, and digital OER "
            "instead of annual reprints.",
            f"Education spending {_fmt(row, 'edu_spend_gdp_pct', unit='% of GDP')} (World Bank).", "SDG 4, 12.7", 2))

    # --- SDG 12 lens: school time that does not turn into learning -----------
    waste = row.get("waste_share_pct")
    if waste is not None and pd.notna(waste) and waste >= 40:
        lost = row.get("pupil_years_lost_m")
        scale = f"; about {lost:.1f} million pupil-years a year" if lost is not None and pd.notna(lost) and lost >= 0.1 else ""
        recs.append(Recommendation(
            "Sustainability", "Make each school year count, with reusable sustainability-themed readers",
            "Fund durable, school-owned reading and numeracy materials that are reused for several years, and write "
            "climate, resource and waste topics into those readers so foundational learning and sustainability "
            "literacy come from one set of materials.",
            f"{waste:.0f}% of expected school time does not turn into learning (World Bank HCI, 2020){scale}.",
            "SDG 4.1, 12.5, 12.8", 2))

    # --- Sustainability education: always a data gap in this dataset ---------
    recs.append(Recommendation(
        "Sustainability", "Assess sustainability & climate education coverage",
        "No internationally comparable country-level measure of sustainability or climate education is included in "
        "this dataset (SDG 4.7.1 / 12.8.1 reporting is sparse). Conduct a curriculum review before allocating "
        "resources; Edustain does not assume a gap where none is measured.",
        "Data gap: not measured.", "SDG 4.7, 12.8, 13.3", 3))

    return sorted(recs, key=lambda r: r.priority)


def _gap(what: str) -> Recommendation:
    return Recommendation(
        "Data gap", f"No recent data: {what}",
        "Commission or locate recent data before acting on this dimension.",
        "No observed value since 2012.", "SDG 17.18", 4)
