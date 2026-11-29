"use client";

import { useRouter } from "next/navigation";
import { QUADRANT_TEXT, VULNERABLE_AT, fmt, type Quadrant } from "@/lib/engine";
import { useEngine } from "@/lib/store";
import { Card, CardTitle, Source } from "@/components/ui";
import { QuadrantChart } from "@/components/charts/charts";

const TINT: Record<Quadrant, string> = { "Double deficit": "#fde4da", "Education first": "#f5eac4", "Digital first": "#e5e1fa", Positioned: "#d9eee3" };

export function AiView() {
  const { lens } = useEngine();
  const router = useRouter();
  const count = (q: Quadrant) => lens.rows.filter((r) => r.quadrant === q).length;
  const dd = lens.rows.filter((r) => r.quadrant === "Double deficit").sort((a, b) => (b.score ?? 0) - (a.score ?? 0));
  return (
    <div className="space-y-6">
      <header className="enter max-w-[780px]">
        <h1 className="display text-[38px] md:text-[52px]">{count("Double deficit")} countries face a double deficit in the AI era</h1>
        <p className="mt-4 max-w-[62ch] text-[16px] leading-relaxed text-muted">AI is changing what work asks of school leavers. Where schools already struggle and the economy is least prepared for AI, young people risk falling further behind. This lens puts both on one chart.</p>
      </header>
      <Card>
        <CardTitle title="Education vulnerability against AI preparedness" note="The shaded corner is the double deficit: score of 40 or more (High and Critical tiers) and AI preparedness below the median." />
        <QuadrantChart rows={lens.rows} cut={lens.cut} onPick={(iso) => router.push(`/app/country/${iso}`)} />
        <Source>Vertical line: score {VULNERABLE_AT}. Horizontal line: median AI Preparedness Index of these {lens.rows.length} countries ({lens.cut.toFixed(2)}). Sources: Edustain score; IMF AI Preparedness Index, April 2024 (Cazzaniga et al., SDN/2024/001).</Source>
      </Card>
      <div className="grid gap-4 sm:grid-cols-2">
        {(["Positioned", "Education first", "Digital first", "Double deficit"] as Quadrant[]).map((q) => (
          <div key={q} className="tile p-6" style={{ background: TINT[q] }}>
            <div className="flex items-baseline justify-between"><h3 className="text-[16px] font-semibold">{q}</h3><span className="num text-[28px]">{count(q)}</span></div>
            <p className="mt-2 text-[13.5px] leading-relaxed text-ink/75">{QUADRANT_TEXT[q]}</p>
          </div>
        ))}
      </div>
      <Card className="overflow-hidden p-0 md:p-0">
        <div className="p-6 pb-3"><h2 className="text-[19px] font-semibold tracking-[-0.025em]">Double-deficit countries</h2></div>
        <div className="max-h-[520px] overflow-auto">
          <table className="w-full min-w-[720px] text-left text-[13.5px]">
            <thead className="sticky top-0 bg-surface text-[12px] text-muted"><tr className="border-b border-rule">
              {["Country", "Vulnerability", "AI preparedness", "Human capital (IMF, of 0.25)", "Youth NEET", "Internet users"].map((h) => <th key={h} className="px-4 py-2.5 font-medium first:pl-6">{h}</th>)}
            </tr></thead>
            <tbody>{dd.map((c) => (
              <tr key={c.iso3} onClick={() => router.push(`/app/country/${c.iso3}`)} className="cursor-pointer border-b border-rule/60 hover:bg-canvas/60">
                <td className="px-4 py-2.5 pl-6 font-medium">{c.name}<div className="text-[12px] font-normal text-faint">{c.region}</div></td>
                <td className="num px-4 py-2.5">{fmt(c.score)}</td><td className="num px-4 py-2.5">{fmt(c.ind.aipi?.v, "", 2)}</td>
                <td className="num px-4 py-2.5">{fmt(c.ind.aipi_human?.v, "", 2)}</td><td className="num px-4 py-2.5">{fmt(c.ind.youth_neet_pct?.v, "%")}</td>
                <td className="num px-4 py-2.5">{fmt(c.ind.internet_users_pct?.v, "%")}</td>
              </tr>))}</tbody>
          </table>
        </div>
        <p className="px-6 pb-5 pt-3 text-[12px] text-faint">NEET and internet use: World Bank (ILO, ITU), latest year since 2012.</p>
      </Card>
    </div>
  );
}
