/**
 * Edustain engine, browser side. Mirrors src/scoring.py, src/analysis.py and src/optimization.py so planners can
 * change weights live. Inputs (normalised components, indicators, recommendations, peers) come from the Python
 * engine via src/export_web.py; scripts/parity.ts checks this file against Python's reference scores.
 */
import raw from "@/data/edustain.json";

export type Key = "E" | "L" | "G" | "A";
export const KEYS: Key[] = ["E", "L", "G", "A"];
export type Weights = Record<Key, number>;

export interface Indicator { v: number; y: number | null; basis?: string | null }
export interface Rec { category: string; title: string; action: string; evidence: string; sdg: string; priority: number }
export interface Peer { iso3: string; distance: number | null; nerChange: number | null; span: string | null }
export interface Country {
  iso3: string; name: string; region: string; income: string;
  components: Record<Key, number | null>; coverage: number; refScore: number | null; quality: string | null;
  ind: Record<string, Indicator>; recs: Rec[]; peers: Peer[];
  sdg12: Sdg12;
}
export interface Sdg12 {
  waste_years: number | null; waste_share_pct: number | null; pupils_total: number | null;
  pupil_years_lost_m: number | null; budget_pressure: number | null; sdg12_score: number | null; sdg12_rank: number | null;
}
export interface Scored extends Country {
  score: number | null; tier: Tier; rank: number | null; contrib: Record<Key, number | null>;
}
export type Tier = "Critical" | "High" | "Moderate" | "Low" | "Insufficient data";

export const DATA = raw as unknown as { meta: { generated: string; defaultWeights: Weights; minComponents: number;
  components: Record<Key, { label: string; desc: string }> }; countries: Country[] };
export const META = DATA.meta;
export const COUNTRIES = DATA.countries;
export const DEFAULT_WEIGHTS: Weights = META.defaultWeights;
export const LABEL: Record<Key, string> = { E: "Exclusion", L: "Learning", G: "Gender gap", A: "Access" };
export const LONG_LABEL: Record<Key, string> = {
  E: "Educational exclusion", L: "Learning deficit", G: "Gender disparity", A: "Access deficit" };

export const TIERS: { min: number; name: Tier }[] = [
  { min: 60, name: "Critical" }, { min: 40, name: "High" }, { min: 20, name: "Moderate" }, { min: 0, name: "Low" }];

export function normalise(w: Weights): Weights {
  const t = KEYS.reduce((s, k) => s + Math.max(0, w[k]), 0);
  if (t <= 0) return { E: 0, L: 0, G: 0, A: 0 };
  return { E: w.E / t, L: w.L / t, G: w.G / t, A: w.A / t };
}

const round1 = (x: number) => Math.round(x * 10) / 10;

export function tierFor(score: number | null): Tier {
  if (score === null) return "Insufficient data";
  return (TIERS.find((t) => score >= t.min) ?? TIERS[3]).name;
}

export function scoreAll(weights: Weights, countries: Country[] = COUNTRIES): Scored[] {
  const w = normalise(weights);
  const out: Scored[] = countries.map((c) => {
    const observed = KEYS.filter((k) => c.components[k] !== null);
    const wsum = observed.reduce((s, k) => s + w[k], 0);
    const ok = c.coverage >= META.minComponents && wsum > 0;
    const score = ok ? round1(observed.reduce((s, k) => s + (c.components[k] as number) * w[k], 0) / wsum) : null;
    const contrib = Object.fromEntries(KEYS.map((k) => [k, ok && c.components[k] !== null
      ? round1(((c.components[k] as number) * w[k]) / wsum) : ok ? 0 : null])) as Record<Key, number | null>;
    return { ...c, score, tier: tierFor(score), rank: null, contrib };
  });
  const ranked = out.filter((c) => c.score !== null).sort((a, b) => (b.score as number) - (a.score as number));
  ranked.forEach((c) => { c.rank = 1 + ranked.findIndex((x) => x.score === c.score); });
  return out;
}

export function topDriver(c: Scored): Key | null {
  const ks = KEYS.filter((k) => c.contrib[k] !== null);
  if (!ks.length || c.score === null) return null;
  return ks.reduce((a, b) => ((c.contrib[b] as number) > (c.contrib[a] as number) ? b : a));
}

// ------------------------------------------------------------------ robustness (Monte Carlo over weightings)
function mulberry32(seed: number) {
  return () => {
    seed |= 0; seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
function normal(rng: () => number) {
  const u = Math.max(rng(), 1e-12), v = rng();
  return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v);
}
function gamma(shape: number, rng: () => number): number {
  if (shape < 1) return gamma(shape + 1, rng) * Math.pow(rng(), 1 / shape);
  const d = shape - 1 / 3, c = 1 / Math.sqrt(9 * d);
  for (;;) {
    let x: number, v: number;
    do { x = normal(rng); v = 1 + c * x; } while (v <= 0);
    v = v * v * v;
    const u = rng();
    if (u < 1 - 0.0331 * x ** 4 || Math.log(u) < 0.5 * x * x + d * (1 - v + Math.log(v))) return d * v;
  }
}

export interface Robust { rankMedian: number; rankP10: number; rankP90: number; topShare: number }

export function robustness(scored: Scored[], weights: Weights, draws = 2000, concentration = 8, topN = 10,
                           seed = 7): Map<string, Robust> {
  const s = scored.filter((c) => c.score !== null);
  const w = normalise(weights);
  const alpha = KEYS.map((k) => concentration * Math.max(w[k], 0.02));
  const rng = mulberry32(seed);
  const ranks: number[][] = s.map(() => []);
  const scores = new Float64Array(s.length);
  const order = s.map((_, i) => i);
  for (let d = 0; d < draws; d++) {
    const g = alpha.map((a) => gamma(a, rng));
    const tot = g.reduce((a, b) => a + b, 0);
    const wd = g.map((x) => x / tot);
    s.forEach((c, i) => {
      let num = 0, den = 0;
      KEYS.forEach((k, j) => { const v = c.components[k]; if (v !== null) { num += v * wd[j]; den += wd[j]; } });
      scores[i] = den > 0 ? num / den : -1;
    });
    order.sort((a, b) => scores[b] - scores[a]);
    order.forEach((idx, r) => ranks[idx].push(r + 1));
  }
  const q = (arr: number[], p: number) => {
    const a = [...arr].sort((x, y) => x - y), pos = (a.length - 1) * p, lo = Math.floor(pos);
    return a[lo] + (a[Math.min(lo + 1, a.length - 1)] - a[lo]) * (pos - lo);
  };
  const out = new Map<string, Robust>();
  s.forEach((c, i) => out.set(c.iso3, {
    rankMedian: q(ranks[i], 0.5), rankP10: q(ranks[i], 0.1), rankP90: q(ranks[i], 0.9),
    topShare: ranks[i].filter((r) => r <= topN).length / draws }));
  return out;
}

// ------------------------------------------------------------------ AI-era lens
export type Quadrant = "Double deficit" | "Education first" | "Digital first" | "Positioned";
export const VULNERABLE_AT = 40;
export const QUADRANT_TEXT: Record<Quadrant, string> = {
  "Double deficit": "High education vulnerability and low AI preparedness. Foundational learning and digital access both need investment before AI-era jobs arrive.",
  "Education first": "AI preparedness is ahead of the education pipeline. The binding constraint is getting children into school and learning.",
  "Digital first": "Schooling is relatively strong but digital infrastructure and AI skills lag. Invest in connectivity and digital skills in schools.",
  "Positioned": "Lower education vulnerability and higher AI preparedness. Focus on reskilling and keeping curricula current.",
};

export function aiLens(scored: Scored[]): { rows: (Scored & { quadrant: Quadrant })[]; cut: number } {
  const d = scored.filter((c) => c.score !== null && c.ind.aipi);
  if (!d.length) return { rows: [], cut: NaN };
  const v = d.map((c) => c.ind.aipi.v).sort((a, b) => a - b);
  const cut = v.length % 2 ? v[(v.length - 1) / 2] : (v[v.length / 2 - 1] + v[v.length / 2]) / 2;
  return {
    cut, rows: d.map((c) => {
      const vul = (c.score as number) >= VULNERABLE_AT, low = c.ind.aipi.v < cut;
      const quadrant: Quadrant = vul && low ? "Double deficit" : vul ? "Education first" : low ? "Digital first" : "Positioned";
      return { ...c, quadrant };
    }),
  };
}

// ------------------------------------------------------------------ budget allocation (capped proportional)
export interface Alloc { iso3: string; name: string; score: number; oos: number | null; amount: number; share: number; capped: boolean }

export function allocate(scored: Scored[], budget: number, topN: number, method: "need_x_scale" | "score",
                         capShare: number): Alloc[] {
  let d = scored.filter((c) => c.score !== null).sort((a, b) => (b.score as number) - (a.score as number)).slice(0, topN);
  if (method === "need_x_scale") d = d.filter((c) => c.ind.oos_count);
  const weight = d.map((c) => (method === "need_x_scale" ? (c.score as number) * c.ind.oos_count.v : (c.score as number)));
  const items = d.map((c, i) => ({ c, w: weight[i], amt: 0 })).filter((x) => x.w > 0);
  if (!items.length) return [];
  const cap = Math.max(capShare, 1 / items.length) * budget;
  let remaining = budget;
  let active = items.filter(() => true);
  while (remaining > 1e-9 && active.length) {
    const tw = active.reduce((s, x) => s + x.w, 0);
    let fits = true;
    let given = 0;
    active.forEach((x) => {
      const prop = (x.w / tw) * remaining, room = cap - x.amt, g = Math.min(prop, room);
      if (prop > room) fits = false;
      x.amt += g; given += g;
    });
    remaining -= given;
    active = active.filter((x) => cap - x.amt > 1e-9);
    if (fits) break;
  }
  return items.map((x) => ({ iso3: x.c.iso3, name: x.c.name, score: x.c.score as number,
    oos: x.c.ind.oos_count?.v ?? null, amount: Math.round(x.amt * 100) / 100,
    share: Math.round((x.amt / budget) * 1000) / 10, capped: x.amt >= cap - 1e-6 }))
    .sort((a, b) => b.amount - a.amount);
}

// ------------------------------------------------------------------ helpers
export const byIso = new Map(COUNTRIES.map((c) => [c.iso3, c]));

export function fmt(v: number | null | undefined, unit = "", digits = 1): string {
  if (v === null || v === undefined || Number.isNaN(v)) return "No data";
  return `${v.toLocaleString("en-US", { maximumFractionDigits: digits, minimumFractionDigits: digits })}${unit}`;
}
export function people(n: number | null | undefined): string {
  if (!n) return "No data";
  return n >= 1e6 ? `${(n / 1e6).toFixed(1)} million` : n.toLocaleString("en-US", { maximumFractionDigits: 0 });
}

// ------------------------------------------------------------------ what-if scenarios
/** Improvements a planner can test. oos: percentage points fewer out of school; lays: extra learning-adjusted
 *  years; gapClose: share of the gender gap closed (0 to 1); ner: percentage points more secondary enrolment. */
export interface Scenario { oos: number; lays: number; gapClose: number; ner: number }
export const NO_CHANGE: Scenario = { oos: 0, lays: 0, gapClose: 0, ner: 0 };

const BOUNDS = (META as unknown as { bounds: Record<Key, [number, number]> }).bounds;
const toComponent = (k: Key, raw: number) => {
  const [lo, hi] = BOUNDS[k];
  return round1(Math.min(1, Math.max(0, (Math.min(Math.max(raw, lo), hi) - lo) / (hi - lo))) * 100);
};

/** Recompute the four components after a scenario, exactly as src/scoring.py normalises them. */
export function scenarioComponents(c: Country, s: Scenario): Record<Key, number | null> {
  const i = c.ind;
  return {
    E: i.oos_rate_pct ? toComponent("E", Math.max(0, Math.min(i.oos_rate_pct.v, 100) - s.oos)) : c.components.E,
    L: i.lays ? toComponent("L", -Math.min(14, i.lays.v + s.lays)) : c.components.L,
    G: i.gender_gap_pp && c.components.G !== null ? toComponent("G", Math.abs(i.gender_gap_pp.v) * (1 - s.gapClose)) : c.components.G,
    A: i.ner_secondary ? toComponent("A", 100 - Math.min(i.ner_secondary.v + s.ner, 100)) : c.components.A,
  };
}

/** Score, tier and rank a country would have under a scenario, with every other country unchanged. */
export function scenarioOutcome(scored: Scored[], c: Country, s: Scenario, weights: Weights) {
  const comps = scenarioComponents(c, s);
  const [res] = scoreAll(weights, [{ ...c, components: comps }]);
  const others = scored.filter((x) => x.iso3 !== c.iso3 && x.score !== null);
  const rank = res.score === null ? null : 1 + others.filter((x) => (x.score as number) > (res.score as number)).length;
  return { score: res.score, tier: res.tier, rank, components: comps, contrib: res.contrib };
}
