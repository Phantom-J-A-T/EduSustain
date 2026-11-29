"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { allocate, fmt } from "@/lib/engine";
import { useEngine } from "@/lib/store";
import { Card, CardTitle, Source } from "@/components/ui";
import { AllocationBars, SpendScatter } from "@/components/charts/charts";

function pearson(xs: number[], ys: number[]) {
  const n = xs.length, mx = xs.reduce((a, b) => a + b, 0) / n, my = ys.reduce((a, b) => a + b, 0) / n;
  let sxy = 0, sxx = 0, syy = 0;
  xs.forEach((x, i) => { sxy += (x - mx) * (ys[i] - my); sxx += (x - mx) ** 2; syy += (ys[i] - my) ** 2; });
  return sxy / Math.sqrt(sxx * syy);
}

export function ResourcesView() {
  const { scored } = useEngine();
  const router = useRouter();
  const [budget, setBudget] = useState(100);
  const [topN, setTopN] = useState(10);
  const [method, setMethod] = useState<"need_x_scale" | "score">("need_x_scale");
  const [cap, setCap] = useState(25);
  const d = scored.filter((c) => c.ind.edu_spend_gdp_pct && c.ind.lays);
  const r = pearson(d.map((c) => c.ind.edu_spend_gdp_pct.v), d.map((c) => c.ind.lays.v));
  const low = d.filter((c) => c.ind.edu_spend_gdp_pct.v < 4 && c.ind.lays.v < 6).sort((a, b) => a.ind.lays.v - b.ind.lays.v);
  const alloc = allocate(scored, budget, topN, method, cap / 100);

  return (
    <div className="space-y-6">
      <header className="enter max-w-[780px]">
        <h1 className="display text-[38px] md:text-[52px]">Spending explains little of the learning gap</h1>
        <p className="mt-4 max-w-[62ch] text-[16px] leading-relaxed text-muted">Across {d.length} countries the correlation between education spending and learning-adjusted years is only r = {r.toFixed(2)}. How money is spent matters as much as how much.</p>
      </header>
      <Card>
        <CardTitle title={`${low.length} countries spend under 4% of GDP and deliver under 6 learning-adjusted years`}
          note="The shaded corner. They are candidates for financing advocacy and for making each unit go further: multi-year textbook reuse, pooled procurement and open educational resources (SDG 12)." />
        <SpendScatter rows={d} highlight={low.slice(0, 1).map((c) => c.iso3)} onPick={(iso) => router.push(`/app/country/${iso}`)} />
        <Source>Spending: World Bank SE.XPD.TOTL.GD.ZS, latest year. Learning-adjusted years: challenge dataset, 2020. Correlation is not causation, and reporting years differ.</Source>
        <div className="mt-5 flex flex-wrap gap-2">
          {low.map((c) => (
            <button key={c.iso3} type="button" onClick={() => router.push(`/app/country/${c.iso3}`)}
              className="rounded-full bg-canvas px-3 py-1.5 text-[12.5px] hover:bg-coral-tint">{c.name} <span className="num text-muted">{c.ind.lays.v.toFixed(1)} yrs</span></button>
          ))}
        </div>
      </Card>

      <Card>
        <CardTitle title="Split a budget across the highest-priority countries" note="An illustration of need-weighted allocation with a cap per country. Not a costed plan." />
        <div className="mb-6 grid gap-4 md:grid-cols-4">
          <label className="text-[13px] text-muted">Budget, USD millions
            <input type="number" min={1} max={100000} value={budget} onChange={(e) => setBudget(Math.max(1, Number(e.target.value) || 1))}
              className="num mt-1.5 w-full rounded-full border border-rule bg-surface px-4 py-2 text-[14px] text-ink" /></label>
          <label className="text-[13px] text-muted">Countries funded: <span className="num text-ink">{topN}</span>
            <input type="range" className="weight mt-3 w-full" min={3} max={30} value={topN} onChange={(e) => setTopN(Number(e.target.value))} /></label>
          <label className="text-[13px] text-muted">Most any one country gets: <span className="num text-ink">{cap}%</span>
            <input type="range" className="weight mt-3 w-full" min={10} max={100} step={5} value={cap} onChange={(e) => setCap(Number(e.target.value))} /></label>
          <div className="text-[13px] text-muted">Weight each country by
            <div className="mt-1.5 inline-flex rounded-full bg-canvas p-1">
              {([["need_x_scale", "Score x children out of school"], ["score", "Score only"]] as const).map(([v, l]) => (
                <button key={v} type="button" aria-pressed={method === v} onClick={() => setMethod(v)}
                  className={`rounded-full px-3 py-1.5 text-[12.5px] ${method === v ? "bg-surface font-medium text-ink shadow-sm" : "text-muted"}`}>{l}</button>
              ))}
            </div>
          </div>
        </div>
        {alloc.length ? <AllocationBars rows={alloc} /> : <p className="text-[14px] text-muted">No eligible countries. Try the score-only method or fund more countries.</p>}
        <Source>{method === "need_x_scale" ? "Countries without an out-of-school count are left out under this method. " : ""}Total allocated: ${fmt(alloc.reduce((s, a) => s + a.amount, 0), "M", 1)}.</Source>
      </Card>
    </div>
  );
}
