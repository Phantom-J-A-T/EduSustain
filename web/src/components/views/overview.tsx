"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowRight, ArrowUpRight, ArrowsLeftRight, FileText, Lightning, Recycle, SlidersHorizontal } from "@phosphor-icons/react";
import { COUNTRIES, people } from "@/lib/engine";
import { openWeights } from "@/components/motion";
import { useEngine } from "@/lib/store";
import { Card, CardTitle, ComponentWord, Source, Stat } from "@/components/ui";
import { Ladder, WorldMap } from "@/components/charts/charts";

export function median(xs: number[]) {
  const a = [...xs].sort((x, y) => x - y);
  return a.length ? (a.length % 2 ? a[(a.length - 1) / 2] : (a[a.length / 2 - 1] + a[a.length / 2]) / 2) : NaN;
}

export function OverviewView() {
  const { scored, lens } = useEngine();
  const router = useRouter();
  const s = scored.filter((c) => c.score !== null);
  const crit = s.filter((c) => c.tier === "Critical");
  const oos = crit.reduce((t, c) => t + (c.ind.oos_count?.v ?? 0), 0);
  const laysCrit = median(crit.filter((c) => c.ind.lays).map((c) => c.ind.lays.v));
  const laysAll = median(s.filter((c) => c.ind.lays).map((c) => c.ind.lays.v));
  const dd = lens.rows.filter((r) => r.quadrant === "Double deficit").length;
  const top = [...s].sort((a, b) => (b.score as number) - (a.score as number)).slice(0, 7);
  const regions = new Map<string, number>();
  crit.forEach((c) => regions.set(c.region, (regions.get(c.region) ?? 0) + 1));
  const [leadRegion, leadN] = [...regions.entries()].sort((a, b) => b[1] - a[1])[0] ?? ["", 0];
  const lensRows = COUNTRIES.filter((c) => c.sdg12?.pupil_years_lost_m !== null && c.sdg12?.pupil_years_lost_m !== undefined);
  const lostTotal = lensRows.reduce((t, c) => t + (c.sdg12.pupil_years_lost_m ?? 0), 0);
  const sdgLead = lensRows.find((c) => c.sdg12.sdg12_rank === 1);
  const byRegion = [...new Set(s.map((c) => c.region))].map((r) => {
    const xs = s.filter((c) => c.region === r);
    return { r, n: xs.length, avg: xs.reduce((t, c) => t + (c.score as number), 0) / xs.length };
  }).sort((a, b) => b.avg - a.avg);

  return (
    <div className="space-y-6">
      <header className="enter max-w-[760px]">
        <h1 className="display text-[38px] md:text-[52px]">{crit.length} countries are in critical educational need</h1>
        <p className="mt-4 max-w-[60ch] text-[16px] leading-relaxed text-muted">
          Ranked from four measures: <ComponentWord k="E">children out of school</ComponentWord>, <ComponentWord k="L">how much they learn</ComponentWord>,{" "}
          <ComponentWord k="G">the gap between girls and boys</ComponentWord> and <ComponentWord k="A">access to secondary school</ComponentWord>.
        </p>
      </header>

      <nav aria-label="Things you can do" className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        {[
          { href: `/app/country/${top[0]?.iso3}#brief`, icon: FileText, title: `Download the ${top[0]?.name} brief`, text: "Every figure with its year and source" },
          { href: `/app/country/${top[0]?.iso3}#whatif`, icon: Lightning, title: "Test a what-if", text: "See how an improvement moves the rank" },
          { href: `/app/compare?c=${top.slice(0, 3).map((c) => c.iso3).join(",")}`, icon: ArrowsLeftRight, title: "Compare the top 3", text: "Scores, drivers and trends side by side" },
        ].map(({ href, icon: Icon, title, text }, i) => (
          <Link key={title} href={href} className="card lift enter flex items-start gap-3 p-4" style={{ "--i": i + 1 } as React.CSSProperties}>
            <span className="grid h-9 w-9 shrink-0 place-items-center rounded-full bg-forest-tint text-forest"><Icon size={18} /></span>
            <span><span className="block text-[14px] font-medium leading-snug">{title}</span><span className="block text-[12.5px] text-muted">{text}</span></span>
          </Link>
        ))}
        <button type="button" data-weights-toggle onClick={openWeights} className="card lift enter flex items-start gap-3 p-4 text-left" style={{ "--i": 4 } as React.CSSProperties}>
          <span className="grid h-9 w-9 shrink-0 place-items-center rounded-full bg-coral-tint text-coral-ink"><SlidersHorizontal size={18} /></span>
          <span><span className="block text-[14px] font-medium leading-snug">Change the weights</span><span className="block text-[12.5px] text-muted">Every page and rank updates live</span></span>
        </button>
      </nav>

      <div className="grid gap-6 lg:grid-cols-12">
        <Card className="enter lg:col-span-5" style={{ "--i": 2 } as React.CSSProperties}>
          <CardTitle title="Highest priority" note="Vulnerability score out of 100. Select a country to open its brief." />
          <Ladder rows={top} onPick={(iso) => router.push(`/app/country/${iso}`)} />
          <Link href="/app/rankings" className="mt-5 inline-flex items-center gap-1.5 text-[13.5px] font-medium text-forest hover:underline">
            See all {s.length} countries <ArrowRight size={14} />
          </Link>
        </Card>
        <div className="enter grid grid-cols-2 gap-4 lg:col-span-7" style={{ "--i": 3 } as React.CSSProperties}>
          <Stat tint="#fde4da" value={`${(oos / 1e6).toFixed(1)}M`} label="children and youth out of school in Critical-tier countries" />
          <Stat tint="#d9eee3" value={`${s.length}/${scored.length}`} label="countries with enough recent data to score" />
          <Stat tint="#e5e1fa" value={`${laysCrit.toFixed(1)} yrs`} label={`of effective learning in Critical countries, against ${laysAll.toFixed(1)} overall`} />
          <Stat tint="#f5eac4" value={`${dd}`} label="countries face a double deficit: struggling schools and low AI preparedness" />
          <div className="col-span-2 tile flex items-center justify-between gap-4 bg-forest p-5 text-white">
            <p className="text-[14px] leading-snug text-white/85">Every figure carries its year and source. Gaps are flagged, never filled in.</p>
            <Link href="/app/method" className="shrink-0 rounded-full bg-white/10 px-4 py-2 text-[13px] font-medium hover:bg-white/20">How it works</Link>
          </div>
        </div>
      </div>

      <Link href="/app/sdg12" className="card lift enter flex flex-col gap-4 p-5 sm:flex-row sm:items-center md:p-6">
        <span className="grid h-10 w-10 shrink-0 place-items-center rounded-full bg-coral-tint text-coral-ink"><Recycle size={20} /></span>
        <span className="min-w-0 flex-1">
          <span className="block text-[16px] font-semibold leading-snug tracking-[-0.02em]">{Math.round(lostTotal)} million pupil-years a year are spent in school without learning</span>
          <span className="mt-1 block text-[13px] text-muted">SDG 12 lens: where reusable materials and sustainability content would reach the most learners.{sdgLead && ` ${sdgLead.name} ranks first, with ${Math.round(sdgLead.sdg12.waste_share_pct ?? 0)}% of school time lost across ${people(sdgLead.sdg12.pupils_total)} pupils.`}</span>
        </span>
        <span className="inline-flex shrink-0 items-center gap-1.5 text-[13.5px] font-medium text-forest">Open the lens <ArrowUpRight size={14} /></span>
      </Link>

      <Card>
        <CardTitle title={leadN ? `${leadRegion} holds ${leadN} of the ${crit.length} Critical-tier countries` : "Where need is concentrated"}
          note="Select a country on the map to open its profile." />
        <WorldMap scored={scored} />
        <Source>Grey hatching: fewer than 3 of 4 score components reported since 2012. Source: 10alytics Education Track data (UNESCO UIS, World Bank HCI via Our World in Data); World Bank school-age population; Edustain score.</Source>
      </Card>

      <Card>
        <CardTitle title="Average score by region" />
        <div className="space-y-3">
          {byRegion.map((r) => (
            <div key={r.r} className="grid grid-cols-[minmax(140px,280px)_1fr_48px] items-center gap-3">
              <span className="truncate text-[13.5px]">{r.r} <span className="text-faint">({r.n})</span></span>
              <span className="h-3 rounded-[4px] bg-canvas"><span className="block h-full rounded-[4px] bg-forest" style={{ width: `${r.avg}%` }} /></span>
              <span className="num text-right text-[13px]">{r.avg.toFixed(1)}</span>
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
}
