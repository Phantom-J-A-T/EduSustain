"use client";

import { useRouter } from "next/navigation";
import { COUNTRIES, people, type Country } from "@/lib/engine";
import { Card, CardTitle, Source } from "@/components/ui";

const withLens = COUNTRIES.filter((c) => c.sdg12?.sdg12_score !== null && c.sdg12?.sdg12_score !== undefined);
const TOTAL_LOST = withLens.reduce((t, c) => t + (c.sdg12.pupil_years_lost_m ?? 0), 0);
const median = (xs: number[]) => { const a = [...xs].sort((x, y) => x - y); return a.length % 2 ? a[(a.length - 1) / 2] : (a[a.length / 2 - 1] + a[a.length / 2]) / 2; };

function actions(c: Country): string[] {
  const out: string[] = [];
  if ((c.sdg12.budget_pressure ?? 0) >= 50) out.push("Reuse textbooks for several years");
  if ((c.sdg12.waste_share_pct ?? 0) >= 40) out.push("Sustainability-themed readers");
  if ((c.sdg12.pupils_total ?? 0) >= 10e6) out.push("Open educational resources");
  return out;
}

export function Sdg12View() {
  const router = useRouter();
  const ranked = [...withLens].sort((a, b) => (b.sdg12.sdg12_score ?? 0) - (a.sdg12.sdg12_score ?? 0));
  const top = ranked.slice(0, 12);
  const byLoss = [...withLens].sort((a, b) => (b.sdg12.pupil_years_lost_m ?? 0) - (a.sdg12.pupil_years_lost_m ?? 0)).slice(0, 8);
  const maxLoss = byLoss[0]?.sdg12.pupil_years_lost_m ?? 1;
  const medShare = median(withLens.map((c) => c.sdg12.waste_share_pct ?? 0));
  const lead = ranked[0];
  const go = (iso: string) => router.push(`/app/country/${iso}`);

  return (
    <div className="space-y-6">
      <header className="enter max-w-[820px]">
        <h1 className="display text-[38px] md:text-[52px]">{Math.round(TOTAL_LOST)} million pupil-years a year do not turn into learning</h1>
        <p className="mt-4 max-w-[64ch] text-[16px] leading-relaxed text-muted">
          Across {withLens.length} countries, the typical school system loses {Math.round(medShare)}% of its school time: children sit in class, books are printed and teachers are paid, but the learning does not follow. This lens shows where reusable materials and sustainability content in core reading materials would reach the most learners for the least new material (SDG 12).
        </p>
      </header>

      <div className="grid gap-4 sm:grid-cols-3">
        <div className="tile enter bg-peach p-5" style={{ "--i": 1 } as React.CSSProperties}>
          <div className="num text-[30px] leading-none">{Math.round(TOTAL_LOST)}M</div>
          <p className="mt-2 text-[13px] text-ink/70">pupil-years a year spent without learning, {withLens.length} countries</p>
        </div>
        <div className="tile enter bg-mint p-5" style={{ "--i": 2 } as React.CSSProperties}>
          <div className="num text-[30px] leading-none">{Math.round(medShare)}%</div>
          <p className="mt-2 text-[13px] text-ink/70">of expected school time lost in the median country</p>
        </div>
        <button type="button" onClick={() => go(lead.iso3)} className="tile lift enter bg-lilac p-5 text-left" style={{ "--i": 3 } as React.CSSProperties}>
          <div className="text-[30px] font-semibold leading-none tracking-[-0.03em]">{lead.name}</div>
          <p className="mt-2 text-[13px] text-ink/70">ranks first: {lead.sdg12.waste_share_pct?.toFixed(0)}% of school time lost across {people(lead.sdg12.pupils_total)} pupils</p>
        </button>
      </div>

      <Card className="enter overflow-hidden p-0 md:p-0">
        <div className="p-6 pb-3 md:p-7 md:pb-3">
          <CardTitle title="Where reusable materials and sustainability content would reach furthest"
            note="Score out of 100: the average of school time lost, the number of pupils reached, and pressure on the education budget. Select a country for its full profile." />
        </div>
        <div className="overflow-auto">
          <table className="w-full min-w-[820px] text-left text-[13.5px]">
            <thead className="text-[12px] text-muted"><tr className="border-b border-rule">
              {["#", "Country", "SDG 12 score", "School time lost", "Pupils", "Budget pressure", "Where to start"].map((h) => <th key={h} className="px-4 py-2.5 font-medium first:pl-6">{h}</th>)}
            </tr></thead>
            <tbody>
              {top.map((c, i) => (
                <tr key={c.iso3} onClick={() => go(c.iso3)} className="cursor-pointer border-b border-rule/60 hover:bg-canvas/60">
                  <td className="num px-4 py-2.5 pl-6 text-faint">{i + 1}</td>
                  <td className="px-4 py-2.5 font-medium">{c.name}<div className="text-[12px] font-normal text-faint">{c.region}</div></td>
                  <td className="px-4 py-2.5">
                    <div className="flex items-center gap-2">
                      <span className="h-2.5 w-24 overflow-hidden rounded-[4px] bg-canvas"><span className="bar-fill block h-full w-full rounded-[4px] bg-forest" style={{ transform: `scaleX(${(c.sdg12.sdg12_score ?? 0) / 100})` }} /></span>
                      <span className="num">{c.sdg12.sdg12_score?.toFixed(1)}</span>
                    </div>
                  </td>
                  <td className="num px-4 py-2.5 whitespace-nowrap">{c.sdg12.waste_share_pct?.toFixed(0)}%<span className="ml-1 text-[11.5px] text-faint">{c.sdg12.waste_years?.toFixed(1)} yrs</span></td>
                  <td className="num px-4 py-2.5 whitespace-nowrap">{c.sdg12.pupils_total ? `${(c.sdg12.pupils_total / 1e6).toFixed(1)}M` : "n/a"}</td>
                  <td className="num px-4 py-2.5">{c.sdg12.budget_pressure === null ? <span className="text-faint">no data</span> : c.sdg12.budget_pressure.toFixed(0)}</td>
                  <td className="px-4 py-2.5"><div className="flex flex-wrap gap-1.5">{actions(c).map((a) => <span key={a} className="rounded-full bg-forest-tint px-2.5 py-0.5 text-[12px] text-forest">{a}</span>)}</div></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      <div className="grid gap-6 lg:grid-cols-12">
        <Card className="enter lg:col-span-7">
          <CardTitle title="Where the most school time is lost, in absolute terms" note="Millions of pupil-years each year that do not turn into learning. Big systems dominate: this is where one materials decision touches the most children." />
          <div className="space-y-2.5">
            {byLoss.map((c) => (
              <button key={c.iso3} type="button" onClick={() => go(c.iso3)} className="press grid w-full grid-cols-[minmax(96px,150px)_1fr_64px] items-center gap-3 rounded-xl px-1 py-1 text-left hover:bg-canvas/70">
                <span className="truncate text-[13.5px]">{c.name}</span>
                <span className="h-3.5 overflow-hidden rounded-[4px] bg-canvas"><span className="bar-fill block h-full w-full rounded-[4px] bg-coral" style={{ transform: `scaleX(${(c.sdg12.pupil_years_lost_m ?? 0) / maxLoss})` }} /></span>
                <span className="num text-right text-[13px]">{c.sdg12.pupil_years_lost_m?.toFixed(1)}M</span>
              </button>
            ))}
          </div>
        </Card>
        <Card className="enter lg:col-span-5">
          <CardTitle title="How to read it" />
          <dl className="space-y-4 text-[13.5px] leading-relaxed">
            <div><dt className="font-medium">School time lost</dt><dd className="text-ink/75">Expected years of school minus learning-adjusted years (World Bank Human Capital Index, 2020). If a child is expected to spend 10 years in school but learns what a high-performing system teaches in 5, half the time is lost.</dd></div>
            <div><dt className="font-medium">Pupil-years lost</dt><dd className="text-ink/75">Enrolled primary and secondary pupils times that share. Each is a year of books, classroom space and teacher time that did not produce learning.</dd></div>
            <div><dt className="font-medium">What the tags mean</dt><dd className="text-ink/75"><b>Reuse textbooks</b> where spending is 4% of GDP or less; <b>sustainability-themed readers</b> where 40% or more of school time is lost, so one set of durable materials carries both literacy and climate and resource content; <b>open educational resources</b> where 10 million or more pupils make one digital investment go furthest.</dd></div>
          </dl>
        </Card>
      </div>
      <Source>Sources: World Bank Human Capital Index (HD.HCI.EYRS) and the 10alytics challenge dataset (learning-adjusted years, 2020); UNESCO UIS pupil counts via World Bank (SE.PRM.ENRL, SE.SEC.ENRL); World Bank education spending (SE.XPD.TOTL.GD.ZS). Climate vulnerability is not included yet; the ND-GAIN index is the planned next input.</Source>
    </div>
  );
}
