"use client";

import { useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import { DownloadSimple } from "@phosphor-icons/react";
import { LONG_LABEL, fmt, topDriver } from "@/lib/engine";
import { useEngine } from "@/lib/store";
import { Card, CardTitle, Source, TierPill } from "@/components/ui";
import { ComponentLegend, RankRange } from "@/components/charts/charts";
import { RankList } from "@/components/charts/ranklist";
import { openWeights } from "@/components/motion";

const INCOMES = ["Low income", "Lower middle income", "Upper middle income", "High income"];

function Chip({ on, children, onClick }: { on: boolean; children: React.ReactNode; onClick: () => void }) {
  return (
    <button type="button" onClick={onClick} aria-pressed={on}
      className={`press rounded-full px-3.5 py-1.5 text-[13px] ${on ? "bg-forest text-white" : "bg-surface text-ink shadow-[var(--shadow-float)] hover:bg-white"}`}>
      {children}
    </button>
  );
}

export function RankingsView() {
  const { scored, robust } = useEngine();
  const router = useRouter();
  const [region, setRegion] = useState<string>("");
  const [income, setIncome] = useState<string>("");
  const [view, setView] = useState<"drivers" | "stability">("drivers");
  const [n, setN] = useState(20);
  const regions = useMemo(() => [...new Set(scored.map((c) => c.region))].sort(), [scored]);
  const rows = scored.filter((c) => c.score !== null && (!region || c.region === region) && (!income || c.income === income))
    .sort((a, b) => (b.score as number) - (a.score as number));
  const top = rows.slice(0, n);
  const stable = rows.filter((c) => (robust.get(c.iso3)?.topShare ?? 0) >= 0.9).length;
  const lead = rows[0];
  const pick = (iso: string) => router.push(`/app/country/${iso}`);

  const csv = () => {
    const head = ["rank", "iso3", "country", "region", "income", "score", "tier", "main_driver", "rank_p10", "rank_p90", "top10_share"];
    const body = rows.map((c) => { const r = robust.get(c.iso3); const d = topDriver(c);
      return [c.rank, c.iso3, `"${c.name}"`, `"${c.region}"`, c.income, c.score, c.tier, d ? LONG_LABEL[d] : "", r ? Math.round(r.rankP10) : "", r ? Math.round(r.rankP90) : "", r ? r.topShare.toFixed(2) : ""].join(","); });
    const url = URL.createObjectURL(new Blob([[head.join(","), ...body].join("\n")], { type: "text/csv" }));
    Object.assign(document.createElement("a"), { href: url, download: "edustain_ranking.csv" }).click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      <header className="enter">
        <h1 className="display text-[38px] md:text-[48px]">Priority ranking</h1>
        <p className="mt-3 max-w-[62ch] text-[15.5px] leading-relaxed text-muted">What drives each country&apos;s score, and how much the rank depends on the weights we chose. <button type="button" data-weights-toggle onClick={openWeights} className="font-medium text-forest underline decoration-forest/30 underline-offset-4 hover:decoration-forest">Change the weights</button> and watch the list reorder.</p>
      </header>

      <div className="flex flex-wrap items-center gap-2">
        <select value={region} onChange={(e) => setRegion(e.target.value)} aria-label="Region"
          className="rounded-full border-0 bg-surface px-4 py-2 text-[13px] shadow-[var(--shadow-float)]">
          <option value="">All regions</option>{regions.map((r) => <option key={r}>{r}</option>)}
        </select>
        <select value={income} onChange={(e) => setIncome(e.target.value)} aria-label="Income group"
          className="rounded-full border-0 bg-surface px-4 py-2 text-[13px] shadow-[var(--shadow-float)]">
          <option value="">All income groups</option>{INCOMES.map((r) => <option key={r}>{r}</option>)}
        </select>
        <span className="mx-1 h-6 w-px bg-rule" />
        {[10, 20, 40].map((k) => <Chip key={k} on={n === k} onClick={() => setN(k)}>Top {k}</Chip>)}
      </div>

      {!rows.length ? <Card><p className="text-[14px] text-muted">No scored countries match these filters. Clear a filter to see results.</p></Card> : (
        <Card>
          <div className="mb-5 inline-flex rounded-full bg-canvas p-1">
            {(["drivers", "stability"] as const).map((v) => (
              <button key={v} type="button" onClick={() => setView(v)} aria-pressed={view === v}
                className={`rounded-full px-4 py-1.5 text-[13px] font-medium transition-colors ${view === v ? "bg-surface text-ink shadow-sm" : "text-muted hover:text-ink"}`}>
                {v === "drivers" ? "What drives each score" : "How stable each rank is"}
              </button>
            ))}
          </div>
          {view === "drivers" ? (
            <>
              <CardTitle title={`${lead.name} ranks first, driven most by ${LONG_LABEL[topDriver(lead) ?? "E"].toLowerCase()}`}>
                <ComponentLegend />
              </CardTitle>
              <RankList rows={top} onPick={pick} />
              <Source>Bars show the points each component adds to the score. Source: 10alytics Education Track data; Edustain score.</Source>
            </>
          ) : (
            <>
              <CardTitle title={`${stable} countries stay in the top 10 under at least 90% of weightings`}
                note="Each country is re-ranked under 2,000 weightings drawn at random around the current weights. The dot is the median rank; the band runs from the 10th to the 90th percentile. A short band means the rank holds whatever reasonable weights you choose." />
              <RankRange rows={top} robust={robust} />
              <Source>Source: Edustain Monte Carlo sensitivity analysis (Dirichlet-sampled weights).</Source>
            </>
          )}
        </Card>
      )}

      {!!rows.length && (
        <Card className="overflow-hidden p-0 md:p-0">
          <div className="flex items-center justify-between p-6 pb-3">
            <h2 className="text-[19px] font-semibold tracking-[-0.025em]">All {rows.length} scored countries</h2>
            <button type="button" onClick={csv} className="inline-flex items-center gap-2 rounded-full bg-forest px-4 py-2 text-[13px] font-medium text-white hover:bg-forest-2">
              <DownloadSimple size={16} /> Download CSV
            </button>
          </div>
          <div className="max-h-[560px] overflow-auto">
            <table className="w-full min-w-[760px] text-left text-[13.5px]">
              <thead className="sticky top-0 bg-surface text-[12px] text-muted">
                <tr className="border-b border-rule">
                  {["Rank", "Country", "Score", "Tier", "Main driver", "Rank range", "Top 10 share", "Components"].map((h) => <th key={h} className="px-4 py-2.5 font-medium first:pl-6">{h}</th>)}
                </tr>
              </thead>
              <tbody>
                {rows.map((c) => { const r = robust.get(c.iso3); const d = topDriver(c);
                  return (
                    <tr key={c.iso3} onClick={() => pick(c.iso3)} className="cursor-pointer border-b border-rule/60 hover:bg-canvas/60">
                      <td className="num px-4 py-2.5 pl-6 text-muted">{c.rank}</td>
                      <td className="px-4 py-2.5 font-medium">{c.name}<div className="text-[12px] font-normal text-faint">{c.region}</div></td>
                      <td className="num px-4 py-2.5">{fmt(c.score)}</td>
                      <td className="px-4 py-2.5"><TierPill tier={c.tier} /></td>
                      <td className="px-4 py-2.5 text-muted">{d ? LONG_LABEL[d] : ""}</td>
                      <td className="num px-4 py-2.5 text-muted">{r ? `${Math.round(r.rankP10)} to ${Math.round(r.rankP90)}` : ""}</td>
                      <td className="num px-4 py-2.5">{r ? `${Math.round(r.topShare * 100)}%` : ""}</td>
                      <td className="px-4 py-2.5 text-muted">{c.coverage} of 4{c.quality ? ", check data" : ""}</td>
                    </tr>
                  ); })}
              </tbody>
            </table>
          </div>
        </Card>
      )}
    </div>
  );
}
