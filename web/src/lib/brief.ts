/** Country brief: facts (every number with year and source) and a Markdown document built from them.
 *  Mirrors src/brief.py. The AI summary, when used, is grounded only in buildFacts() output. */
import { KEYS, LONG_LABEL, people, type Robust, type Scored, type Quadrant } from "./engine";

const SRC = {
  provided: "10alytics Education Track (OWID / UNESCO UIS / World Bank HCI)",
  worldbank: "World Bank WDI",
  imf: "IMF AI Preparedness Index (2024)",
  derived: "Edustain calculation",
};

const FIELDS: [string, string, string, keyof typeof SRC][] = [
  ["oos_rate_pct", "Out-of-school rate, primary and secondary age", "%", "derived"],
  ["oos_count", "Children and youth out of school", "people", "provided"],
  ["lays", "Learning-adjusted years of school", "years", "provided"],
  ["ner_secondary", "Secondary net enrolment", "%", "provided"],
  ["ner_secondary_female", "Secondary net enrolment, girls", "%", "provided"],
  ["ner_secondary_male", "Secondary net enrolment, boys", "%", "provided"],
  ["adult_no_formal_edu_pct", "Adults with no formal education", "%", "provided"],
  ["learning_poverty_pct", "Learning poverty (latest signal)", "%", "worldbank"],
  ["lowsec_completion_pct", "Lower-secondary completion (latest signal)", "%", "worldbank"],
  ["edu_spend_gdp_pct", "Public education spending", "% of GDP", "worldbank"],
  ["pupil_teacher_ratio_primary", "Pupils per teacher, primary", "", "worldbank"],
  ["youth_neet_pct", "Youth not in education, employment or training", "%", "worldbank"],
  ["internet_users_pct", "Individuals using the internet", "%", "worldbank"],
  ["aipi", "AI Preparedness Index (0 to 1)", "", "imf"],
];

export interface Facts {
  country: string; region: string; income_group: string; score: number | null; tier: string; rank: number | null;
  components_observed: number; components: Record<string, number | null>;
  indicators: { name: string; value: number; unit: string; year: number | null; source: string }[];
  rank_range_p10_p90?: [number, number]; share_of_weightings_in_top10?: number; ai_quadrant?: Quadrant | null;
  similar_countries?: { country: string; secondary_enrolment_change_pp: number | null; period: string | null }[];
  recommendations: { area: string; action: string; evidence: string }[]; data_gaps: string[];
}

export function buildFacts(c: Scored, robust: Robust | undefined, quadrant: Quadrant | null,
                           names: Map<string, string>): Facts {
  return {
    country: c.name, region: c.region, income_group: c.income, score: c.score, tier: c.tier, rank: c.rank,
    components_observed: c.coverage,
    components: Object.fromEntries(KEYS.map((k) => [LONG_LABEL[k], c.components[k]])),
    indicators: FIELDS.filter(([k]) => c.ind[k]).map(([k, name, unit, src]) => ({
      name, value: Math.round(c.ind[k].v * 100) / 100, unit, year: c.ind[k].y, source: SRC[src] })),
    ...(robust ? { rank_range_p10_p90: [Math.round(robust.rankP10), Math.round(robust.rankP90)] as [number, number],
      share_of_weightings_in_top10: Math.round(robust.topShare * 100) / 100 } : {}),
    ai_quadrant: quadrant,
    similar_countries: c.peers.map((p) => ({ country: names.get(p.iso3) ?? p.iso3,
      secondary_enrolment_change_pp: p.nerChange, period: p.span })),
    recommendations: c.recs.filter((r) => r.category !== "Data gap").map((r) => ({ area: r.category, action: r.title, evidence: r.evidence })),
    data_gaps: c.recs.filter((r) => r.category === "Data gap").map((r) => r.title.replace("No recent data: ", "")),
  };
}

function val(i: Facts["indicators"][number]): string {
  if (i.unit === "people") return people(i.value);
  if (i.unit === "%") return `${i.value.toFixed(1)}%`;
  if (i.unit === "years") return `${i.value.toFixed(1)} years`;
  if (i.unit === "% of GDP") return `${i.value.toFixed(1)}% of GDP`;
  return i.value < 1.5 ? i.value.toFixed(2) : i.value.toFixed(0);
}

export function briefMarkdown(f: Facts, summary?: string | null): string {
  const today = new Date().toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" });
  const L: string[] = [`# ${f.country}: education priority brief`, "", `${f.region}, ${f.income_group}. Prepared with Edustain on ${today}.`, ""];
  if (f.score !== null) {
    L.push(`**Vulnerability score ${f.score.toFixed(1)} / 100, ${f.tier} tier, rank ${f.rank}.** Based on ${f.components_observed} of 4 components.`);
    if (f.rank_range_p10_p90) {
      const [lo, hi] = f.rank_range_p10_p90;
      L.push(`Across 2,000 alternative weightings the rank ${lo === hi ? `stays at ${lo}` : `stays between ${lo} and ${hi}`}, and the country is in the top 10 in ${Math.round((f.share_of_weightings_in_top10 ?? 0) * 100)}% of them.`);
    }
  } else L.push("**Not scored.** Fewer than 3 of the 4 score components have data since 2012.");
  if (f.ai_quadrant) L.push("", `AI-era position: **${f.ai_quadrant}**.`);
  if (summary) L.push("", "## Summary", "", summary.trim());
  L.push("", "## Key indicators", "", "| Indicator | Value | Year | Source |", "|---|---|---|---|");
  f.indicators.forEach((i) => L.push(`| ${i.name} | ${val(i)} | ${i.year ?? ""} | ${i.source} |`));
  L.push("", "## Recommended actions", "");
  f.recommendations.forEach((r, n) => L.push(`${n + 1}. **${r.action}** (${r.area}). Evidence: ${r.evidence}`));
  if (f.similar_countries?.length) {
    L.push("", "## Countries with a similar profile", "", "| Country | Secondary enrolment change | Period |", "|---|---|---|");
    f.similar_countries.forEach((p) => L.push(`| ${p.country} | ${p.secondary_enrolment_change_pp === null ? "" : `${p.secondary_enrolment_change_pp > 0 ? "+" : ""}${p.secondary_enrolment_change_pp.toFixed(1)} pts`} | ${p.period ?? ""} |`));
  }
  if (f.data_gaps.length) L.push("", "## Data gaps", "", `No recent data for: ${f.data_gaps.join("; ")}.`);
  L.push("", "---", "Scores are decision support, not guaranteed outcomes. Weights are design assumptions; national averages hide sub-national inequality.");
  return L.join("\n");
}
