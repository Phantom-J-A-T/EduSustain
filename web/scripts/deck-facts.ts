/** Prints every figure the pitch deck cites, computed from the engine at default weights.
 *  Run:  npx tsx scripts/deck-facts.ts */
import { DEFAULT_WEIGHTS, NO_CHANGE, aiLens, robustness, scenarioOutcome, scoreAll } from "../src/lib/engine";

const scored = scoreAll(DEFAULT_WEIGHTS);
const s = scored.filter((c) => c.score !== null).sort((a, b) => (b.score as number) - (a.score as number));
const crit = s.filter((c) => c.tier === "Critical");
const med = (xs: number[]) => { const a = [...xs].sort((x, y) => x - y); return a.length % 2 ? a[(a.length - 1) / 2] : (a[a.length / 2 - 1] + a[a.length / 2]) / 2; };
const robust = robustness(scored, DEFAULT_WEIGHTS);
const lens = aiLens(scored);
const byRegion = new Map<string, number>();
crit.forEach((c) => byRegion.set(c.region, (byRegion.get(c.region) ?? 0) + 1));
const tiers = ["Critical", "High", "Moderate", "Low"].map((t) => [t, s.filter((c) => c.tier === t).length]);
const d = scored.filter((c) => c.ind.edu_spend_gdp_pct && c.ind.lays);
const xs = d.map((c) => c.ind.edu_spend_gdp_pct.v), ys = d.map((c) => c.ind.lays.v);
const mx = xs.reduce((a, b) => a + b) / xs.length, my = ys.reduce((a, b) => a + b) / ys.length;
const r = xs.reduce((t, x, i) => t + (x - mx) * (ys[i] - my), 0) / Math.sqrt(xs.reduce((t, x) => t + (x - mx) ** 2, 0) * ys.reduce((t, y) => t + (y - my) ** 2, 0));
const low = d.filter((c) => c.ind.edu_spend_gdp_pct.v < 4 && c.ind.lays.v < 6);
const chad = s[0];
const whatif = scenarioOutcome(scored, chad, { ...NO_CHANGE, oos: 25, ner: 40 }, DEFAULT_WEIGHTS);
const half = scenarioOutcome(scored, chad, { ...NO_CHANGE, gapClose: 0.5 }, DEFAULT_WEIGHTS);
const stable90 = s.filter((c) => (robust.get(c.iso3)?.topShare ?? 0) >= 0.9).map((c) => c.name);
const oosAll = s.reduce((t, c) => t + (c.ind.oos_count?.v ?? 0), 0);
const oosCritHigh = s.filter((c) => c.tier === "Critical" || c.tier === "High").reduce((t, c) => t + (c.ind.oos_count?.v ?? 0), 0);
const top10 = s.slice(0, 10).map((c) => `${c.name} ${c.score}`);
const learnFrom = chad.peers.filter((p) => (p.nerChange ?? 0) > 2).sort((a, b) => (b.nerChange ?? 0) - (a.nerChange ?? 0))[0];
const ssaShareOos = crit.filter((c) => c.region === "Sub-Saharan Africa").reduce((t, c) => t + (c.ind.oos_count?.v ?? 0), 0);
console.log(JSON.stringify({
  countries: scored.length, scored: s.length, tiers, critical: crit.length,
  oosCriticalM: +(crit.reduce((t, c) => t + (c.ind.oos_count?.v ?? 0), 0) / 1e6).toFixed(1),
  oosCritHighM: +(oosCritHigh / 1e6).toFixed(1), oosAllScoredM: +(oosAll / 1e6).toFixed(1), oosCritSSA_M: +(ssaShareOos / 1e6).toFixed(1),
  laysCrit: +med(crit.filter((c) => c.ind.lays).map((c) => c.ind.lays.v)).toFixed(1),
  laysAll: +med(s.filter((c) => c.ind.lays).map((c) => c.ind.lays.v)).toFixed(1),
  laysLowTier: +med(s.filter((c) => c.tier === "Low" && c.ind.lays).map((c) => c.ind.lays.v)).toFixed(1),
  critByRegion: Object.fromEntries(byRegion), top10, stable90,
  chad: { score: chad.score, robust: robust.get("TCD"), oos: chad.ind.oos_rate_pct, lays: chad.ind.lays, ner: chad.ind.ner_secondary, gf: chad.ind.ner_secondary_female, gm: chad.ind.ner_secondary_male, aipi: chad.ind.aipi },
  chadWhatIf_oos25_ner40: { score: whatif.score, rank: whatif.rank, tier: whatif.tier },
  chadHalfGap: { score: half.score, rank: half.rank }, learnFrom,
  spendLays: { n: d.length, r: +r.toFixed(2) }, lowSpendLowLearning: low.length,
  doubleDeficit: lens.rows.filter((x) => x.quadrant === "Double deficit").length, lensN: lens.rows.length, aipiCut: +lens.cut.toFixed(2),
  quadrants: ["Double deficit", "Education first", "Digital first", "Positioned"].map((q) => [q, lens.rows.filter((x) => x.quadrant === q).length]),
}, null, 1));
