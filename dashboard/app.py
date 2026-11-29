"""Edustain — Educational Intelligence & Resource Prioritisation dashboard.

Run:  streamlit run dashboard/app.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "dashboard"))

import components as ui  # noqa: E402
from optimization import allocate  # noqa: E402
from preprocessing import build_country_table, build_timeseries  # noqa: E402
from recommendations import recommend  # noqa: E402
from scoring import COMPONENTS, DEFAULT_WEIGHTS, MIN_COMPONENTS, TIER_COLORS, compute_scores, top_driver  # noqa: E402

st.set_page_config(page_title="Edustain", page_icon="📘", layout="wide")

st.markdown("""
<style>
.block-container {padding-top: 1.6rem; max-width: 1400px;}
.tier-pill {display:inline-block; padding:2px 10px; border-radius:999px; font-size:0.85rem; font-weight:600;
            border:1px solid; background:white;}
.rec-card {border:1px solid #e6e5e1; border-radius:10px; padding:12px 14px; margin-bottom:10px; background:white;}
.rec-cat {font-size:0.75rem; text-transform:uppercase; letter-spacing:0.05em; color:#52514e;}
.rec-title {font-weight:600; font-size:1rem; margin:2px 0 4px 0; color:#0b0b0b;}
.rec-evidence {font-size:0.85rem; color:#52514e; margin-top:6px;}
.small-muted {font-size:0.85rem; color:#52514e;}
</style>
""", unsafe_allow_html=True)

TREND_INDICATORS = {
    "oos_rate_pct": "Out-of-school rate, primary + secondary age (%)",
    "oos_count": "Out-of-school children & youth (number)",
    "ner_secondary": "Secondary net enrolment (%)",
    "ner_primary": "Primary net enrolment (%)",
    "gap_ner_secondary_pp": "Gender gap, secondary net enrolment (F − M, pp)",
    "lays": "Learning-adjusted years of school",
    "adult_no_formal_edu_pct": "Adults with no formal education (%)",
    "edu_spend_gdp_pct": "Education spending (% of GDP) [World Bank]",
    "pupil_teacher_ratio_primary": "Pupil-teacher ratio, primary [World Bank]",
}


@st.cache_data
def load():
    return build_country_table(), build_timeseries()


def tier_pill(tier: str) -> str:
    c = TIER_COLORS.get(tier, "#9aa0a6")
    return f'<span class="tier-pill" style="color:{c}; border-color:{c}">● {tier}</span>'


def fmt(v, unit="%", digits=1):
    return "—" if pd.isna(v) else f"{v:.{digits}f}{unit}"


def yr(row, col):
    y = row.get(f"{col}_year")
    return f"{int(y)}" if pd.notna(y) else "no data"


base, ts = load()

# ---------------------------------------------------------------- Sidebar
with st.sidebar:
    st.title("📘 Edustain")
    st.caption("Educational intelligence & resource prioritisation")
    st.subheader("Score weights")
    st.caption("Default 30 / 30 / 20 / 20. Weights are design assumptions — adjust to test sensitivity.")
    raw_w = {
        "E": st.slider("Exclusion (out of school)", 0, 100, int(DEFAULT_WEIGHTS["E"] * 100), 5),
        "L": st.slider("Learning deficit", 0, 100, int(DEFAULT_WEIGHTS["L"] * 100), 5),
        "G": st.slider("Gender disparity", 0, 100, int(DEFAULT_WEIGHTS["G"] * 100), 5),
        "A": st.slider("Access & retention", 0, 100, int(DEFAULT_WEIGHTS["A"] * 100), 5),
    }
    total = sum(raw_w.values()) or 1
    weights = {k: v / total for k, v in raw_w.items()}
    st.caption("Normalised: " + " · ".join(f"{k} {v:.0%}" for k, v in weights.items()))

    st.subheader("Filters")
    regions = sorted(base["region"].dropna().unique())
    incomes = [i for i in ["Low income", "Lower middle income", "Upper middle income", "High income"]
               if i in base["income_group"].unique()]
    sel_regions = st.multiselect("Region", regions, placeholder="All regions")
    sel_incomes = st.multiselect("Income group", incomes, placeholder="All income groups")
    st.divider()
    st.caption("Data: 10alytics Education Track datasets (Our World in Data / UNESCO / World Bank HCI), "
               "plus World Bank school-age population and context indicators. Latest value since 2012.")

scored = compute_scores(base, weights)          # normalised on ALL countries, so filters never move scores
view = scored.copy()
if sel_regions:
    view = view[view["region"].isin(sel_regions)]
if sel_incomes:
    view = view[view["income_group"].isin(sel_incomes)]
names = dict(zip(scored["iso3"], scored["country"]))

st.title("Edustain")
st.markdown("**Which countries need educational intervention most, why, and what should decision-makers do?** "
            "A transparent vulnerability score built from the 10alytics Education Track datasets.")

tabs = st.tabs(["🌍 Overview", "📊 Priority ranking", "🔎 Country profile", "⚖️ Compare",
                "💰 Spending vs outcomes", "🎯 Resource allocation", "📐 Methodology"])

# ---------------------------------------------------------------- Overview
with tabs[0]:
    s = view.dropna(subset=["score"])
    crit = s[s["tier"] == "Critical"]
    hi = s[s["tier"].isin(["Critical", "High"])]
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Countries scored", f"{len(s)}", help=f"Of {len(view)} in view. Needs ≥{MIN_COMPONENTS} of 4 components.")
    c2.metric("Critical-tier countries", f"{len(crit)}")
    c3.metric("Out-of-school children, Critical + High",
              f"{hi['oos_count'].sum() / 1e6:.1f}M",
              help="Sum of the latest reported out-of-school counts, primary + secondary age (years differ by country).")
    c4.metric("Median learning-adjusted years", fmt(s["lays"].median(), " yrs"),
              help="Years of school adjusted for how much children actually learn (World Bank HCI); scored countries.")
    c5.metric("Sustainability education", "Data gap",
              help="No comparable country-level SDG 4.7 / 12.8 indicator in this dataset — reported as a data gap.")

    st.plotly_chart(ui.score_map(view), width="stretch", config={"scrollZoom": False})
    st.caption("Darker = higher vulnerability. Grey land = not in view or insufficient data to score.")
    a, b = st.columns([3, 2])
    a.plotly_chart(ui.region_bars(view), width="stretch")
    b.plotly_chart(ui.tier_counts(view), width="stretch")

# ---------------------------------------------------------------- Ranking
with tabs[1]:
    n = st.slider("Countries shown in chart", 10, 40, 20, 5)
    st.plotly_chart(ui.ranking_bars(view, n), width="stretch")
    table = view.dropna(subset=["score"]).sort_values("score", ascending=False).copy()
    table["Main driver"] = table.apply(top_driver, axis=1)
    table["Data coverage"] = table["coverage"].astype(int).astype(str) + "/4" + table["quality_note"].notna().map({True: " ⚠", False: ""})
    cols = {"rank": "Rank", "country": "Country", "region": "Region", "income_group": "Income", "score": "Score",
            "tier": "Tier", "Main driver": "Main driver", "oos_rate_pct": "Out of school %",
            "lays": "LAYS (yrs)", "gender_gap_pp": "Gender gap (F−M, pp)",
            "ner_secondary": "Secondary NER %", "Data coverage": "Data coverage"}
    st.dataframe(
        table[list(cols)].rename(columns=cols), hide_index=True, width="stretch", height=520,
        column_config={
            "Rank": st.column_config.NumberColumn(format="%d"),
            "Score": st.column_config.ProgressColumn(min_value=0, max_value=100, format="%.1f"),
            "Out of school %": st.column_config.NumberColumn(format="%.1f"),
            "LAYS (yrs)": st.column_config.NumberColumn(format="%.1f"),
            "Gender gap (F−M, pp)": st.column_config.NumberColumn(format="%+.1f",
                                                                  help="Negative = girls behind; positive = boys behind"),
            "Secondary NER %": st.column_config.NumberColumn(format="%.1f"),
        })
    st.download_button("Download ranking (CSV)", table[list(cols)].rename(columns=cols).to_csv(index=False),
                       "edustain_ranking.csv", "text/csv")

# ---------------------------------------------------------------- Country profile
with tabs[2]:
    options = scored.sort_values(["score", "country"], ascending=[False, True], na_position="last")
    choice = st.selectbox("Select a country", options["country"].tolist(), index=0)
    row = scored[scored["country"] == choice].iloc[0]

    h1, h2 = st.columns([2, 3])
    with h1:
        st.markdown(f"### {row['country']}")
        st.markdown(f"<span class='small-muted'>{row['region']} · {row['income_group']}</span>", unsafe_allow_html=True)
        if pd.notna(row["score"]):
            st.markdown(f"<div style='font-size:3rem; font-weight:700; color:#0b0b0b; line-height:1.1'>"
                        f"{row['score']:.1f}<span style='font-size:1.2rem; color:#52514e'> / 100</span></div>",
                        unsafe_allow_html=True)
            st.markdown(f"{tier_pill(row['tier'])} &nbsp; Rank **#{int(row['rank'])}** of "
                        f"{int(scored['score'].notna().sum())} &nbsp;·&nbsp; {int(row['coverage'])}/4 components observed",
                        unsafe_allow_html=True)
            if row["coverage"] < 4:
                missing = [COMPONENTS[k]["label"] for k in COMPONENTS if pd.isna(row[k])]
                st.info(f"Partial evidence: no recent data for {', '.join(missing)}. "
                        "Remaining weights were re-scaled; treat this score with extra caution.")
        else:
            st.warning(f"Insufficient data to score: only {int(row['coverage'])}/4 components have values since 2012.")
        if isinstance(row.get("quality_note"), str):
            st.error(f"⚠ Data-quality flag: {row['quality_note']}")
    with h2:
        if pd.notna(row["score"]):
            st.plotly_chart(ui.contribution_bar(row), width="stretch")

    st.markdown("#### Observed indicators")
    k = st.columns(6)
    k[0].metric("Out of school", fmt(row["oos_rate_pct"]),
                help=f"Primary + secondary age, % of school-age population. Year: {yr(row, 'oos_rate_pct')}")
    k[1].metric("Learning-adjusted yrs", fmt(row["lays"], " yrs"), help=f"Year: {yr(row, 'lays')}")
    k[2].metric("Secondary net enrolment", fmt(row["ner_secondary"]), help=f"Year: {yr(row, 'ner_secondary')}")
    k[3].metric("Adults, no formal edu", fmt(row["adult_no_formal_edu_pct"], "%", 0),
                help=f"Share of adult population. Year: {yr(row, 'adult_no_formal_edu_pct')}")
    k[4].metric("Edu spending", fmt(row["edu_spend_gdp_pct"], "% GDP"),
                help=f"World Bank (context, not scored). Year: {yr(row, 'edu_spend_gdp_pct')}")
    k[5].metric("Pupils per teacher", fmt(row["pupil_teacher_ratio_primary"], "", 0),
                help=f"Primary. World Bank (context, not scored). Year: {yr(row, 'pupil_teacher_ratio_primary')}")
    st.caption("Hover the ⓘ on each tile for the reporting year. Values are the latest observed since 2012 — no imputation.")

    g1, g2 = st.columns(2)
    with g1:
        gfig = ui.gender_bars(row)
        if gfig:
            st.plotly_chart(gfig, width="stretch")
        else:
            st.info("No sex-disaggregated data available.")
    with g2:
        ind = st.selectbox("Trend indicator", list(TREND_INDICATORS), format_func=TREND_INDICATORS.get, key="trend1")
        st.plotly_chart(ui.trend_lines(ts, [row["iso3"]], ind, TREND_INDICATORS[ind], names), width="stretch")

    st.markdown("#### Recommended interventions")
    st.caption("Rule-based and explainable: each recommendation cites the observed value that triggered it.")
    recs = recommend(row)
    action_recs = [r for r in recs if r.category != "Data gap"]
    gap_recs = [r for r in recs if r.category == "Data gap"]
    cols2 = st.columns(2)
    for i, r in enumerate(action_recs):
        with cols2[i % 2]:
            st.markdown(f"<div class='rec-card'><div class='rec-cat'>{r.category} · {r.sdg}</div>"
                        f"<div class='rec-title'>{r.title}</div><div>{r.action}</div>"
                        f"<div class='rec-evidence'>Evidence: {r.evidence}</div></div>", unsafe_allow_html=True)
    if gap_recs:
        st.warning("**Data gaps:** " + "; ".join(r.title.replace("No recent data: ", "") for r in gap_recs) +
                   ". Edustain reports these rather than assuming a problem.")

# ---------------------------------------------------------------- Compare
with tabs[3]:
    defaults = scored.dropna(subset=["score"]).nlargest(3, "score")["country"].tolist()
    picks = st.multiselect("Compare up to 4 countries", scored["country"].sort_values().tolist(),
                           default=defaults, max_selections=4)
    if picks:
        cmp_df = scored[scored["country"].isin(picks)].set_index("country").loc[picks].reset_index()
        st.plotly_chart(ui.compare_bars(cmp_df), width="stretch")
        show = {"score": "Score", "tier": "Tier", "oos_rate_pct": "Out of school %",
                "lays": "Learning-adjusted yrs", "ner_secondary_female": "Secondary NER F %",
                "ner_secondary_male": "Secondary NER M %", "ner_secondary": "Secondary NER %",
                "adult_no_formal_edu_pct": "Adults no formal edu %",
                "edu_spend_gdp_pct": "Spending % GDP", "pupil_teacher_ratio_primary": "Pupils per teacher"}
        cmp_tbl = cmp_df.set_index("country")[list(show)].rename(columns=show).T
        cmp_tbl = cmp_tbl.map(lambda v: "—" if pd.isna(v) else (f"{v:.1f}" if isinstance(v, (int, float)) else v))
        st.dataframe(cmp_tbl, width="stretch")
        ind2 = st.selectbox("Trend indicator", list(TREND_INDICATORS), format_func=TREND_INDICATORS.get, key="trend2")
        iso_picks = cmp_df["iso3"].tolist()
        st.plotly_chart(ui.trend_lines(ts, iso_picks, ind2, TREND_INDICATORS[ind2], names), width="stretch")
    else:
        st.info("Pick at least one country.")

# ---------------------------------------------------------------- Spending vs outcomes
with tabs[4]:
    st.markdown("**Does spending translate into learning?** Each dot is a country with both indicators observed. "
                "Spending is World Bank context data; learning-adjusted years come from the provided dataset.")
    d = view.dropna(subset=["edu_spend_gdp_pct", "lays"])
    hl = st.multiselect("Highlight countries", d["country"].sort_values().tolist(),
                        default=[c for c in ["Nigeria", "Ghana", "Chad"] if c in d["country"].values])
    st.plotly_chart(ui.spend_vs_learning(d, d[d["country"].isin(hl)]["iso3"].tolist()), width="stretch")
    if len(d) > 5:
        r = d["edu_spend_gdp_pct"].corr(d["lays"])
        st.markdown(f"Correlation across {len(d)} countries: **r = {r:.2f}**. Spending as a share of GDP explains "
                    f"only part of the variation in learning: *how* money is spent (teachers, materials, "
                    f"targeting) matters as much as *how much*. Correlation is not causation, and years differ by country.")
    low = d[(d["edu_spend_gdp_pct"] < 4) & (d["lays"] < 6)]
    st.markdown(f"**{len(low)} countries** spend under 4% of GDP *and* deliver under 6 learning-adjusted years: "
                "candidates for both financing advocacy and resource-efficiency measures (reusable textbook pools, OER).")
    st.dataframe(low[["country", "region", "edu_spend_gdp_pct", "lays", "score"]]
                 .sort_values("lays")
                 .rename(columns={"country": "Country", "region": "Region", "edu_spend_gdp_pct": "Spending % GDP",
                                  "lays": "Learning-adjusted yrs", "score": "Score"}).round(1),
                 hide_index=True, width="stretch")

# ---------------------------------------------------------------- Allocation
with tabs[5]:
    st.markdown("**Illustrative budget allocation.** Split a hypothetical budget across the highest-priority countries, "
                "with a cap so no single country absorbs everything. A decision-support sketch, not a costed plan.")
    a1, a2, a3, a4 = st.columns(4)
    budget = a1.number_input("Budget (USD millions)", 1.0, 100000.0, 100.0, 10.0)
    top_n = a2.slider("Countries funded", 3, 30, 10)
    method = a3.radio("Allocate by", ["need_x_scale", "score"],
                      format_func={"need_x_scale": "Score × out-of-school children", "score": "Score only"}.get)
    cap = a4.slider("Max share per country", 10, 100, 25, 5) / 100
    alloc = allocate(view, budget, top_n, method, cap)
    if alloc.empty:
        st.info("No eligible countries in the current filter.")
    else:
        if method == "need_x_scale":
            st.caption("Weight = vulnerability score × number of children & youth out of school (latest year). "
                       "Countries without a count are excluded.")
        st.plotly_chart(ui.allocation_bars(alloc), width="stretch")
        st.dataframe(alloc[["country", "score", "tier", "oos_count", "allocation_musd", "share_pct", "capped"]]
                     .rename(columns={"country": "Country", "score": "Score", "tier": "Tier",
                                      "oos_count": "Out-of-school children", "allocation_musd": "USD M",
                                      "share_pct": "Share %", "capped": "Hit cap"}),
                     hide_index=True, width="stretch",
                     column_config={"Out-of-school children": st.column_config.NumberColumn(format="localized")})

# ---------------------------------------------------------------- Methodology
with tabs[6]:
    st.markdown(f"""
### Educational Vulnerability Score

**V = {weights['E']:.2f}·E + {weights['L']:.2f}·L + {weights['G']:.2f}·G + {weights['A']:.2f}·A** (current sidebar weights)

| Component | Indicator | Source | Direction |
|---|---|---|---|
| **E** Educational exclusion | Out-of-school children & youth (male + female, primary + secondary age) ÷ school-age population | `out_of_school_children.csv` + World Bank `SP.PRM.TOTL.IN`, `SP.SEC.TOTL.IN` | higher = worse |
| **L** Learning deficit | Learning-Adjusted Years of School (inverted) | `learning_adjusted_years.csv` | fewer years = worse |
| **G** Gender disparity | Absolute female − male net enrolment rate, secondary (primary if secondary missing) | `gender_edu_gap.csv` | larger gap = worse |
| **A** Access deficit | 100 − secondary net enrolment rate (mean of female & male) | `gender_edu_gap.csv` | higher = worse |

- **Rates, not counts.** The provided out-of-school file holds counts; we divide by the official school-age population
  for the same year, so large and small countries are comparable.
- **Normalisation.** Each component is clipped to its 5th–95th percentile across countries, then scaled 0–100.
- **Recency.** Latest observed value since 2012; the year is shown on every tile. No values are imputed.
- **Missing data.** A country needs ≥ {MIN_COMPONENTS} of 4 components. Missing components are dropped and weights
  re-scaled (never filled with a default); coverage is displayed.
- **Tiers.** Critical ≥ 60 · High 40–60 · Moderate 20–40 · Low < 20.
- **Gender.** The gap is direction-neutral (girls or boys behind); the underlying female and male rates are always shown.
- **Context, not scored:** adults with no formal education (`basic_edu_share.csv`), and World Bank education spending,
  pupil-teacher ratio and GDP per capita. These feed recommendations and the spending analysis only.

### Data sources
| File | Content | Years |
|---|---|---|
| `out_of_school_children.csv` | Out-of-school children, adolescents & youth by sex (UNESCO UIS via OWID) | 1970–2019 |
| `learning_adjusted_years.csv` | Learning-Adjusted Years of School (World Bank HCI via OWID) | 2010–2020 |
| `gender_edu_gap.csv` | Net enrolment (primary, secondary) and tertiary gross enrolment by sex (OWID) | to 2021 |
| `basic_edu_share.csv` | Adult population with no / some formal education (Wittgenstein / OECD via OWID) | to 2020 |
| World Bank API | School-age population; education spending; pupil-teacher ratio; GDP per capita | 2000–2023 |

### Limitations
- Weights are design assumptions, not estimated coefficients; use the sidebar to test sensitivity.
- The provided data ends 2019–2020, before most post-COVID recovery is visible.
- Country averages hide sub-national, socioeconomic and school-level inequality.
- Sustainability / climate education (SDG 4.7, 12.8) is not measured comparably, so it is flagged as a data gap, never scored.
- Outputs are decision support, not guaranteed outcomes. The allocation tab is illustrative only.
""")
