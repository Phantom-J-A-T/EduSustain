"""The six Edustain pages."""
from __future__ import annotations

import pandas as pd
import streamlit as st

import components as ch
import data
import ui
from analysis import QUADRANTS, VULNERABLE_AT, peers
from brief import ai_narrative, build_facts, render_brief
from optimization import allocate
from recommendations import recommend
from scoring import COMPONENTS, DEFAULT_WEIGHTS, MIN_COMPONENTS, top_driver

TREND_INDICATORS = {
    "oos_rate_pct": "Out-of-school rate, primary and secondary age (%)",
    "ner_secondary": "Secondary net enrolment (%)",
    "gap_ner_secondary_pp": "Gender gap in secondary net enrolment (girls minus boys, points)",
    "lays": "Learning-adjusted years of school",
    "lowsec_completion_pct": "Lower-secondary completion (%), World Bank",
    "edu_spend_gdp_pct": "Education spending (% of GDP), World Bank",
    "youth_neet_pct": "Youth not in education, employment or training (%), World Bank",
    "internet_users_pct": "Individuals using the internet (%), World Bank",
}
SRC_CORE = "Source: 10alytics Education Track data (UNESCO UIS, World Bank HCI via Our World in Data); Edustain score."


def _bundle():
    base, ts = data.load()
    wk = data.weights_key()
    s = data.scored(wk)
    names = dict(zip(s["iso3"], s["country"]))
    return base, ts, wk, s, names


def _fmt(v, unit="%", digits=1) -> str:
    return "" if pd.isna(v) else f"{v:,.{digits}f}{unit}"


def _year(row, col) -> str:
    y = row.get(f"{col}_year")
    return "" if pd.isna(y) else str(int(y))


def _weights_banner() -> None:
    if not data.weights_valid():
        st.error("All four weights are set to 0, so no country can be scored. Set at least one weight above 0 "
                 "on the Rankings page.")
        st.stop()
    if not data.is_default_weights():
        w = data.weights_key()
        st.info("Custom weights in use: " + ", ".join(f"{COMPONENTS[k]['label']} {v:.0%}"
                                                       for k, v in zip(COMPONENTS, w)) + ".")


# =========================================================================== Overview
def overview() -> None:
    base, ts, wk, s, names = _bundle()
    _weights_banner()
    scored_ = s.dropna(subset=["score"])
    crit = scored_[scored_["tier"] == "Critical"]
    oos_crit = crit["oos_count"].sum()
    q, _ = data.lens(wk)
    n_dd = int((q["quadrant"] == "Double deficit").sum())

    left, right = st.columns([1.05, 1], gap="large")
    with left:
        st.title(f"{len(crit)} countries are in critical educational need")
        st.html(f'<p class="eds-lede">Together they have <b>{oos_crit / 1e6:.1f} million</b> children and youth '
                f'out of school. Edustain ranks {len(scored_)} countries so planners can see where to act first, and why.</p>')
        b1, b2, _ = st.columns([1, 1, 0.6])
        if b1.button("Open the ranking", type="primary", icon=":material/format_list_numbered:", width="stretch"):
            st.switch_page(PAGES["rankings"])
        if b2.button("Read a country brief", icon=":material/description:", width="stretch"):
            st.switch_page(PAGES["country"])
        lays_crit = crit["lays"].median()
        lays_all = scored_["lays"].median()
        st.html(ui.figures([
            (f"{len(scored_)} of {len(s)}", "countries have enough data to score"),
            (f"{lays_crit:.1f} yrs", f"of effective learning in a Critical-tier country, against {lays_all:.1f} across all scored"),
            (f"{n_dd}", "countries face a double deficit: vulnerable schools and low AI preparedness"),
        ]))
    with right:
        top = scored_.nlargest(6, "score")
        st.html(ui.ladder(top, "Highest priority, vulnerability score out of 100"))

    region_counts = crit["region"].value_counts()
    lead_region, lead_n = (region_counts.index[0], int(region_counts.iloc[0])) if len(region_counts) else ("", 0)
    st.subheader(f"{lead_region} holds {lead_n} of the {len(crit)} Critical-tier countries" if lead_n
                 else "Where vulnerability is concentrated")
    st.plotly_chart(ch.score_map(s), config=ch.CONFIG, width="stretch")
    ui.source("Darker means more vulnerable. Grey: fewer than 3 of 4 score components reported since 2012. " + SRC_CORE)

    a, b = st.columns([1.3, 1], gap="large")
    with a:
        st.subheader("Average score by region")
        st.plotly_chart(ch.region_bars(s), config=ch.CONFIG, width="stretch")
        ui.source(SRC_CORE)
    with b:
        st.subheader("How to read the score")
        st.html(
            "<p style='line-height:1.6;color:#2A3445'>Each country gets a score from 0 to 100, built from four parts: "
            f"{ui.component_word('E', 'exclusion')} (children out of school), "
            f"{ui.component_word('L', 'learning')} (learning-adjusted years of school), "
            f"{ui.component_word('G', 'gender gap')} (girls vs boys in secondary school) and "
            f"{ui.component_word('A', 'access')} (secondary enrolment). Higher means more need.</p>"
            "<p style='line-height:1.6;color:#2A3445'>Tiers: Critical 60 and above, High 40 to 60, Moderate 20 to 40, "
            "Low under 20. Every figure shows the year it was reported, and gaps are flagged, never filled in.</p>")


# =========================================================================== Rankings
def _weights_editor() -> None:
    w = data.weights()
    labels = {"E": "Exclusion", "L": "Learning", "G": "Gender gap", "A": "Access"}

    def sync(k):
        w[k] = st.session_state[f"_w_{k}"] / 100

    with st.expander("Adjust weights", icon=":material/tune:"):
        st.caption("The default 30 / 30 / 20 / 20 is a design assumption. Change it to test how sensitive the ranking is; "
                   "every page updates.")
        cols = st.columns(4)
        for col, k in zip(cols, COMPONENTS):
            col.slider(labels[k], 0, 100, int(round(w[k] * 100)), 5, key=f"_w_{k}", on_change=sync, args=(k,))
        if st.button("Reset to 30 / 30 / 20 / 20", icon=":material/restart_alt:"):
            st.session_state.weights = dict(DEFAULT_WEIGHTS)
            for k in COMPONENTS:
                st.session_state.pop(f"_w_{k}", None)
            st.rerun()


def rankings() -> None:
    st.title("Priority ranking")
    _weights_editor()
    _weights_banner()
    base, ts, wk, s, names = _bundle()
    r = data.robust(wk)
    s = s.merge(r, on="iso3", how="left")

    f1, f2, f3 = st.columns([1.4, 1.4, 1])
    regions = sorted(s["region"].dropna().unique())
    incomes = [i for i in ["Low income", "Lower middle income", "Upper middle income", "High income"]
               if i in s["income_group"].unique()]
    sel_r = f1.multiselect("Region", regions, placeholder="All regions")
    sel_i = f2.multiselect("Income group", incomes, placeholder="All income groups")
    n = f3.selectbox("Show top", [10, 20, 30, 40], index=1)
    view = s.copy()
    if sel_r:
        view = view[view["region"].isin(sel_r)]
    if sel_i:
        view = view[view["income_group"].isin(sel_i)]
    scored_ = view.dropna(subset=["score"])
    if scored_.empty:
        st.info("No scored countries match these filters. Clear a filter to see results.")
        return

    leader = scored_.nlargest(1, "score").iloc[0]
    t1, t2 = st.tabs(["What drives each score", "How stable each rank is"])
    with t1:
        st.subheader(f"{leader['country']} ranks first, driven most by {top_driver(leader).lower()}")
        st.plotly_chart(ch.ranking_bars(scored_, n), config=ch.CONFIG, width="stretch")
        ui.source(SRC_CORE)
    with t2:
        stable = scored_[scored_["top_share"] >= 0.9]
        st.subheader(f"{len(stable)} countries stay in the top 10 under at least 90% of weightings")
        st.caption("Each weighting is drawn at random around the current weights (Dirichlet, 2,000 draws). "
                   "A short bar means the rank holds whatever reasonable weights you choose.")
        st.plotly_chart(ch.rank_range(scored_, n), config=ch.CONFIG, width="stretch")
        ui.source("Source: Edustain Monte Carlo sensitivity analysis on the score above.")

    st.subheader("All scored countries")
    table = scored_.sort_values("score", ascending=False).copy()
    table["driver"] = table.apply(top_driver, axis=1)
    table["range"] = table["rank_p10"].fillna(0).astype(int).astype(str) + " to " + table["rank_p90"].fillna(0).astype(int).astype(str)
    table["top_share"] = (table["top_share"] * 100).round(0)
    table["coverage_txt"] = table["coverage"].astype(int).astype(str) + " of 4" + table["quality_note"].notna().map({True: ", check data", False: ""})
    cols = {"rank": "Rank", "country": "Country", "region": "Region", "score": "Score", "tier": "Tier",
            "driver": "Main driver", "range": "Rank range", "top_share": "Top 10 share",
            "oos_rate_pct": "Out of school %", "lays": "Learning-adjusted yrs",
            "gender_gap_pp": "Gender gap (girls minus boys)", "ner_secondary": "Secondary enrolment %",
            "coverage_txt": "Components"}
    out = table[list(cols)].rename(columns=cols)
    st.dataframe(out, hide_index=True, width="stretch", height=480, column_config={
        "Rank": st.column_config.NumberColumn(format="%d", width="small"),
        "Score": st.column_config.ProgressColumn(min_value=0, max_value=100, format="%.1f"),
        "Top 10 share": st.column_config.NumberColumn(format="%d%%", help="Share of 2,000 alternative weightings "
                                                      "that place the country in the top 10"),
        "Out of school %": st.column_config.NumberColumn(format="%.1f"),
        "Learning-adjusted yrs": st.column_config.NumberColumn(format="%.1f"),
        "Gender gap (girls minus boys)": st.column_config.NumberColumn(
            format="%+.1f", help="Percentage points. Negative: girls behind. Positive: boys behind."),
        "Secondary enrolment %": st.column_config.NumberColumn(format="%.1f"),
    })
    st.download_button("Download ranking as CSV", out.to_csv(index=False), "edustain_ranking.csv", "text/csv",
                       icon=":material/download:")


# =========================================================================== Country
def country() -> None:
    _weights_banner()
    base, ts, wk, s, names = _bundle()
    r = data.robust(wk)
    q, cut = data.lens(wk)
    order = s.sort_values(["score", "country"], ascending=[False, True], na_position="last")
    options = order["iso3"].tolist()
    iso = data.selected_iso(options, options[0])
    pick = st.selectbox("Country", options, index=options.index(iso), format_func=names.get,
                        help="Ordered from most to least vulnerable. Unscored countries are at the end.")
    if pick != iso or st.query_params.get("country") != pick:
        data.set_country(pick)
    row = s[s["iso3"] == pick].iloc[0]
    rb = r[r["iso3"] == pick]
    quad = q.set_index("iso3")["quadrant"].get(pick) if not q.empty else None

    st.title(row["country"])
    st.html(f'<div class="eds-sub">{row["region"]}, {row["income_group"]}</div>')
    head, bars = st.columns([1, 1.25], gap="large")
    with head:
        if pd.notna(row["score"]):
            st.html(f'<div class="eds-score">{row["score"]:.1f}<small> / 100</small></div>')
            rank_txt = f'Rank <b>{int(row["rank"])}</b> of {int(s["score"].notna().sum())}'
            if not rb.empty:
                lo, hi = int(rb.iloc[0]["rank_p10"]), int(rb.iloc[0]["rank_p90"])
                rank_txt += f', holding between {lo} and {hi} across weightings' if lo != hi else ', under every weighting tested'
            st.html(f'<p style="margin:10px 0 6px">{ui.tier_pill(row["tier"])} &nbsp;{rank_txt}.</p>')
            drivers = sorted([(row[f"contrib_{k}"], k) for k in COMPONENTS if pd.notna(row[k])], reverse=True)[:2]
            st.html('<p style="color:#2A3445;line-height:1.55">Driven most by ' +
                    " and ".join(ui.component_word(k) for _, k in drivers) +
                    f'. {int(row["coverage"])} of 4 components have data since 2012.</p>')
            if row["coverage"] < 4:
                missing = [COMPONENTS[k]["label"].lower() for k in COMPONENTS if pd.isna(row[k])]
                st.info(f"Partial evidence: no recent data for {', '.join(missing)}. The other weights were "
                        "re-scaled, so treat this score with extra caution.")
        else:
            st.warning(f"Not scored: only {int(row['coverage'])} of 4 components have data since 2012 "
                       f"(at least {MIN_COMPONENTS} are needed). The evidence below is still shown.")
        if isinstance(row.get("quality_note"), str):
            st.warning(f"Check the data: {row['quality_note']}")
    with bars:
        if pd.notna(row["score"]):
            st.caption("Points each component adds to the score")
            st.plotly_chart(ch.contribution_bar(row), config=ch.CONFIG, width="stretch")

    # Evidence
    st.subheader("The evidence")
    c1, c2, c3 = st.columns(3, gap="medium")
    c1.html(ui.evidence_list("Score inputs, challenge dataset", [
        ("Out of school, primary and secondary age", _fmt(row["oos_rate_pct"]),
         f"{_year(row, 'oos_rate_pct')}  {'' if pd.isna(row['oos_count']) else f'{row.oos_count / 1e6:.2f} million' if row['oos_count'] >= 1e6 else f'{row.oos_count:,.0f}'}".strip()),
        ("Learning-adjusted years of school", _fmt(row["lays"], " yrs"), _year(row, "lays")),
        ("Secondary net enrolment", _fmt(row["ner_secondary"]), _year(row, "ner_secondary")),
        ("Gender gap, girls minus boys", _fmt(row["gender_gap_pp"], " pts", 1),
         f"{_year(row, 'gender_gap_pp')} {row.get('gender_gap_pp_basis') or ''}".strip()),
        ("Adults with no formal education", _fmt(row["adult_no_formal_edu_pct"], "%", 0), _year(row, "adult_no_formal_edu_pct")),
    ]))
    c2.html(ui.evidence_list("Latest signals, World Bank", [
        ("Lower-secondary completion", _fmt(row["lowsec_completion_pct"]), _year(row, "lowsec_completion_pct")),
        ("Learning poverty", _fmt(row["learning_poverty_pct"]), _year(row, "learning_poverty_pct")),
        ("Public education spending", _fmt(row["edu_spend_gdp_pct"], "% GDP"), _year(row, "edu_spend_gdp_pct")),
        ("Pupils per teacher, primary", _fmt(row["pupil_teacher_ratio_primary"], "", 0), _year(row, "pupil_teacher_ratio_primary")),
        ("GDP per capita", f"${row['gdp_per_capita_usd']:,.0f}" if pd.notna(row["gdp_per_capita_usd"]) else "",
         _year(row, "gdp_per_capita_usd")),
    ]))
    c3.html(ui.evidence_list("AI-era workforce readiness", [
        ("AI Preparedness Index, IMF (0 to 1)", _fmt(row["aipi"], "", 2), "2023"),
        ("Human capital and labour policy, IMF", _fmt(row["aipi_human"], "", 2), "2023, out of 0.25"),
        ("Digital infrastructure, IMF", _fmt(row["aipi_digital"], "", 2), "2023, out of 0.25"),
        ("Youth not in education, employment or training", _fmt(row["youth_neet_pct"]), _year(row, "youth_neet_pct")),
        ("Individuals using the internet", _fmt(row["internet_users_pct"]), _year(row, "internet_users_pct")),
    ]))
    if quad:
        st.html(f'<p style="margin-top:12px;color:#2A3445"><b>AI-era position: {quad}.</b> {QUADRANTS[quad]}</p>')

    g1, g2 = st.columns(2, gap="large")
    with g1:
        st.subheader("Girls and boys")
        gfig = ch.gender_bars(row)
        if gfig:
            st.plotly_chart(gfig, config=ch.CONFIG, width="stretch")
            ui.source("Latest year per measure. Net enrolment and tertiary: challenge dataset. Completion: World Bank.")
        else:
            st.info("No figures by sex are available for this country.")
    with g2:
        st.subheader("Over time")
        avail = [k for k in TREND_INDICATORS if not ts[(ts["iso3"] == pick) & (ts["indicator"] == k)].empty]
        if avail:
            ind = st.selectbox("Measure", avail, format_func=TREND_INDICATORS.get, label_visibility="collapsed")
            st.plotly_chart(ch.trend_lines(ts, [pick], ind, names), config=ch.CONFIG, width="stretch")
        else:
            st.info("No time series available for this country.")

    st.subheader("What to do first")
    recs = recommend(row)
    actions = [x for x in recs if x.category != "Data gap"]
    gaps = [x for x in recs if x.category == "Data gap"]
    rc = st.columns(2, gap="medium")
    for i, x in enumerate(actions):
        rc[i % 2].html(ui.rec_card(x.category, x.sdg, x.title, x.action, x.evidence))
    if gaps:
        st.warning("Data gaps: " + "; ".join(g.title.replace("No recent data: ", "") for g in gaps) +
                   ". Edustain reports a gap rather than assuming a problem.")

    pr = peers(s, ts, pick) if pd.notna(row["score"]) else pd.DataFrame()
    if not pr.empty:
        st.subheader("Countries with a similar profile")
        best = pr.dropna(subset=["ner_change_pp"]).nlargest(1, "ner_change_pp")
        if not best.empty and best.iloc[0]["ner_change_pp"] > 2:
            b = best.iloc[0]
            st.html(f'<p style="color:#2A3445">Learn from <b>{b["country"]}</b>: a similar starting profile, and secondary '
                    f'enrolment rose {b["ner_change_pp"]:.1f} points over {b["ner_change_span"]}.</p>')
        st.dataframe(pr.assign(similarity=(100 - pr["distance"]).round(0))[
            ["country", "region", "score", "tier", "similarity", "ner_change_pp", "ner_change_span"]].rename(columns={
                "country": "Country", "region": "Region", "score": "Score", "tier": "Tier", "similarity": "Similarity",
                "ner_change_pp": "Secondary enrolment change (pts)", "ner_change_span": "Period"}),
            hide_index=True, width="stretch", column_config={
                "Score": st.column_config.NumberColumn(format="%.1f"),
                "Similarity": st.column_config.NumberColumn(format="%d", help="100 minus the average gap across "
                                                            "components; nearest neighbours on the four components."),
                "Secondary enrolment change (pts)": st.column_config.NumberColumn(format="%+.1f")})

    with st.expander("Compare with other countries", icon=":material/compare_arrows:"):
        others = [i for i in options if i != pick and pd.notna(s.set_index("iso3").at[i, "score"])]
        default = pr["iso3"].head(2).tolist() if not pr.empty else []
        more = st.multiselect("Add up to 3 countries", others, default=default, max_selections=3, format_func=names.get)
        cmp_df = s.set_index("iso3").loc[[pick] + more].reset_index()
        if pd.notna(row["score"]):
            st.plotly_chart(ch.compare_bars(cmp_df), config=ch.CONFIG, width="stretch")
        ind2 = st.selectbox("Trend to compare", list(TREND_INDICATORS), format_func=TREND_INDICATORS.get, key="cmp_trend")
        tfig = ch.trend_lines(ts, [pick] + more, ind2, names)
        if tfig:
            st.plotly_chart(tfig, config=ch.CONFIG, width="stretch")

    st.subheader("Country brief")
    facts = build_facts(row, rb.iloc[0] if not rb.empty else None, pr, quad)
    narrative = st.session_state.get(f"narrative_{pick}")
    b1, b2 = st.columns([1, 1.4])
    with b1:
        if st.button("Write an AI summary", icon=":material/auto_awesome:",
                     help="Claude writes a 150-word summary using only the figures on this page."):
            with st.spinner("Writing the summary"):
                text, status = ai_narrative(facts)
            st.session_state[f"narrative_{pick}"] = text
            st.session_state[f"narrative_status_{pick}"] = status
            narrative = text
        status = st.session_state.get(f"narrative_status_{pick}")
        if status:
            st.caption(status)
    with b2:
        st.download_button("Download the brief (Markdown)", render_brief(facts, narrative),
                           f"edustain_brief_{pick}.md", "text/markdown", icon=":material/download:", type="primary")
    if narrative:
        st.markdown(narrative)


# =========================================================================== AI era
def ai_era() -> None:
    _weights_banner()
    base, ts, wk, s, names = _bundle()
    q, cut = data.lens(wk)
    if q.empty:
        st.info("No countries have both a vulnerability score and an AI Preparedness Index value.")
        return
    counts = q["quadrant"].value_counts()
    n_dd = int(counts.get("Double deficit", 0))
    st.title(f"{n_dd} countries face a double deficit in the AI era")
    st.html('<p class="eds-lede">AI is changing what work needs from school leavers. Countries whose schools are '
            'already struggling and whose economies are least prepared for AI risk falling further behind. '
            'This lens puts both on one chart.</p>')
    st.plotly_chart(ch.quadrant_scatter(q, cut, VULNERABLE_AT), config=ch.CONFIG, width="stretch")
    ui.source(f"Vertical line: score {VULNERABLE_AT:.0f} (High and Critical tiers). Horizontal line: median AI "
              f"Preparedness Index of these {len(q)} countries ({cut:.2f}). Sources: Edustain score; IMF AI Preparedness "
              "Index, April 2024 (Cazzaniga et al., SDN/2024/001).")
    order = [("Education first", "top-right"), ("Positioned", "top-left"), ("Double deficit", "bottom-right"),
             ("Digital first", "bottom-left")]
    cells = {name: f'<div class="{"on" if name == "Double deficit" else ""}"><b>{name}: {int(counts.get(name, 0))}'
                   f'</b>{QUADRANTS[name]}</div>' for name, _ in order}
    st.html('<div class="eds-quad">' + cells["Positioned"] + cells["Education first"] + cells["Digital first"]
            + cells["Double deficit"] + "</div>")

    st.subheader("Double-deficit countries")
    dd = q[q["quadrant"] == "Double deficit"].sort_values("score", ascending=False)
    st.dataframe(dd[["country", "region", "score", "aipi", "aipi_human", "aipi_digital", "youth_neet_pct",
                     "internet_users_pct"]].rename(columns={
        "country": "Country", "region": "Region", "score": "Vulnerability", "aipi": "AI preparedness",
        "aipi_human": "Human capital (IMF)", "aipi_digital": "Digital infra (IMF)",
        "youth_neet_pct": "Youth NEET %", "internet_users_pct": "Internet users %"}),
        hide_index=True, width="stretch", column_config={
            "Vulnerability": st.column_config.NumberColumn(format="%.1f"),
            "AI preparedness": st.column_config.NumberColumn(format="%.2f"),
            "Human capital (IMF)": st.column_config.NumberColumn(format="%.2f", help="IMF sub-index, out of 0.25"),
            "Digital infra (IMF)": st.column_config.NumberColumn(format="%.2f", help="IMF sub-index, out of 0.25"),
            "Youth NEET %": st.column_config.NumberColumn(format="%.1f",
                                                         help="Share of youth not in education, employment or training"),
            "Internet users %": st.column_config.NumberColumn(format="%.1f")})
    ui.source("NEET and internet use: World Bank (ILO, ITU), latest year since 2012.")


# =========================================================================== Resources
def resources() -> None:
    _weights_banner()
    base, ts, wk, s, names = _bundle()
    st.title("Spending, learning and where money goes")
    d = s.dropna(subset=["edu_spend_gdp_pct", "lays"])
    r = d["edu_spend_gdp_pct"].corr(d["lays"]) if len(d) > 5 else float("nan")
    st.subheader(f"Spending explains little of the gap in learning (r = {r:.2f}, {len(d)} countries)")
    hl = st.multiselect("Highlight countries", d["iso3"].tolist(), format_func=names.get,
                        default=[i for i in ["NGA", "GHA", "TCD"] if i in d["iso3"].values])
    st.plotly_chart(ch.spend_vs_learning(d, hl), config=ch.CONFIG, width="stretch")
    ui.source("Spending: World Bank SE.XPD.TOTL.GD.ZS, latest year. Learning-adjusted years: challenge dataset, 2020. "
              "Correlation is not causation, and reporting years differ.")
    low = d[(d["edu_spend_gdp_pct"] < 4) & (d["lays"] < 6)].sort_values("lays")
    st.html(f'<p style="color:#2A3445"><b>{len(low)} countries</b> spend under 4% of GDP and deliver under 6 '
            'learning-adjusted years. They are candidates for financing advocacy and for making each unit go further: '
            'multi-year textbook reuse, pooled procurement and open educational resources (SDG 12).</p>')
    low_t = low[["country", "region", "edu_spend_gdp_pct", "lays", "score"]].round(1)
    low_t["score"] = low_t["score"].map(lambda v: "Not scored" if pd.isna(v) else f"{v:.1f}")
    st.dataframe(low_t.rename(columns={
        "country": "Country", "region": "Region", "edu_spend_gdp_pct": "Spending % of GDP",
        "lays": "Learning-adjusted yrs", "score": "Score"}), hide_index=True, width="stretch")

    st.subheader("Split a budget across the highest-priority countries")
    st.caption("An illustration of need-weighted allocation with a cap per country, not a costed plan.")
    a1, a2, a3, a4 = st.columns(4)
    budget = a1.number_input("Budget, USD millions", 1.0, 100000.0, 100.0, 10.0)
    top_n = a2.slider("Countries funded", 3, 30, 10)
    method = a3.radio("Weight each country by", ["need_x_scale", "score"],
                      format_func={"need_x_scale": "Score x children out of school", "score": "Score only"}.get)
    cap = a4.slider("Most any one country gets", 10, 100, 25, 5, format="%d%%") / 100
    alloc = allocate(s, budget, top_n, method, cap)
    if alloc.empty:
        st.info("No eligible countries. Try the score-only method or fund more countries.")
        return
    st.plotly_chart(ch.allocation_bars(alloc), config=ch.CONFIG, width="stretch")
    if method == "need_x_scale":
        ui.source("Countries without an out-of-school count are left out under this method.")


# =========================================================================== Method
def method() -> None:
    w = data.weights_key()
    st.title("How Edustain works")
    st.markdown(f"""
Edustain is built for **education planners in ministries, development partners and NGOs**, who need to decide where
limited money and staff go first. It replaces weeks of spreadsheet work with a ranking that explains itself and
holds up when the weights change.

### The vulnerability score

**Score = {w[0]:.2f} x Exclusion + {w[1]:.2f} x Learning + {w[2]:.2f} x Gender gap + {w[3]:.2f} x Access** (current weights)

| Component | What it measures | Source |
|---|---|---|
| Exclusion | Children and youth of primary and secondary age out of school, as a share of the school-age population | Challenge dataset (UNESCO UIS counts) divided by World Bank school-age population |
| Learning | Learning-adjusted years of school, reversed so fewer years means more need | Challenge dataset (World Bank Human Capital Index) |
| Gender gap | Difference between girls' and boys' secondary net enrolment, either direction | Challenge dataset |
| Access | 100 minus secondary net enrolment | Challenge dataset |

- **Rates, not counts**, so large and small countries compare fairly.
- Each component is clipped to its 5th to 95th percentile and scaled 0 to 100.
- Latest value reported since 2012, always shown with its year. **Nothing is imputed.**
- A country needs at least {MIN_COMPONENTS} of the 4 components. Missing ones are dropped and the remaining weights
  re-scaled; coverage is shown on every country.
- Reports that contradict each other are flagged as "check data" rather than silently trusted.

### Beyond the score

- **Rank stability.** 2,000 random weightings around the current weights. A country's rank range and the share of
  weightings that keep it in the top 10 show how much the ranking depends on our assumptions.
- **Similar countries.** Nearest neighbours on the four components. Neighbours that raised secondary enrolment
  fastest are the ones worth learning from.
- **AI-era lens.** The score against the IMF AI Preparedness Index splits countries into four groups, so education
  plans can account for how ready each economy is for AI.
- **Country brief.** A one-page Markdown brief with every figure, year and source. An optional AI summary, written by
  Claude using only those figures, can be added when an Anthropic API key is set.

### Sources

| Data | Publisher | Code | Years |
|---|---|---|---|
| Out-of-school children by sex | UNESCO UIS via Our World in Data (challenge dataset) | `out_of_school_children.csv` | to 2019 |
| Learning-adjusted years of school | World Bank HCI via Our World in Data (challenge dataset) | `learning_adjusted_years.csv` | 2020 |
| Net enrolment by sex, tertiary enrolment | Our World in Data (challenge dataset) | `gender_edu_gap.csv` | to 2019 |
| Adults with no formal education | Wittgenstein Centre / OECD via Our World in Data (challenge dataset) | `basic_edu_share.csv` | 2020 |
| School-age population | World Bank / UIS | `SP.PRM.TOTL.IN`, `SP.SEC.TOTL.IN` | to 2024 |
| Lower-secondary completion, learning poverty | World Bank / UIS | `SE.SEC.CMPT.LO.ZS`, `SE.LPV.PRIM` | to 2024 |
| Education spending, pupils per teacher, GDP per capita | World Bank WDI | `SE.XPD.TOTL.GD.ZS`, `SE.PRM.ENRL.TC.ZS`, `NY.GDP.PCAP.CD` | to 2024 |
| Youth NEET, internet use | World Bank (ILO, ITU) | `SL.UEM.NEET.ZS`, `IT.NET.USER.ZS` | to 2024 |
| AI Preparedness Index and sub-indices | IMF DataMapper (SDN/2024/001) | `AI_PI`, `DI`, `HCLMP`, `IEI`, `RE` | 2023 |

Links: [World Bank WDI](https://data.worldbank.org/), [IMF AI Preparedness Index](https://www.imf.org/external/datamapper/AI_PI@AIPI),
[Our World in Data, education](https://ourworldindata.org/global-education).

### Limitations

- The weights are design assumptions, not estimated coefficients. Use the rank-stability view to judge how much that matters.
- The challenge dataset ends in 2019 to 2020, before most post-COVID recovery. World Bank "latest signals" sit beside it,
  never mixed into the score.
- National averages hide differences between regions, income groups and schools.
- Sustainability and climate education (SDG 4.7, 12.8) is not measured comparably, so it is reported as a data gap.
- This is decision support, not a guaranteed outcome. The budget split is an illustration.
""")


PAGES: dict = {}
