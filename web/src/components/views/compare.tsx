"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { X } from "@phosphor-icons/react";
import { motion, AnimatePresence, useReducedMotion } from "motion/react";
import { KEYS, LONG_LABEL, fmt, type Scored } from "@/lib/engine";
import { useEngine } from "@/lib/store";
import { Card, CardTitle, Source, TierPill } from "@/components/ui";
import { CountrySearch } from "@/components/search";
import { TrendChart } from "@/components/charts/charts";
import { AnimatedNumber } from "@/components/motion";

/** Country colours: the validated categorical order, applied by position so a country keeps its colour. */
const SERIES = ["#008f8c", "#ee5d36", "#7059dd", "#c28a00"];

const ROWS: [string, string, string, number][] = [
  ["Out of school, primary and secondary age", "oos_rate_pct", "%", 1],
  ["Learning-adjusted years of school", "lays", " yrs", 1],
  ["Secondary net enrolment", "ner_secondary", "%", 1],
  ["Gender gap, girls minus boys", "gender_gap_pp", " pts", 1],
  ["Adults with no formal education", "adult_no_formal_edu_pct", "%", 0],
  ["Lower-secondary completion (World Bank)", "lowsec_completion_pct", "%", 1],
  ["Education spending, % of GDP", "edu_spend_gdp_pct", "%", 1],
  ["Youth not in education, employment or training", "youth_neet_pct", "%", 1],
  ["Individuals using the internet", "internet_users_pct", "%", 1],
  ["AI Preparedness Index (IMF, 0 to 1)", "aipi", "", 2],
];
const TRENDS: Record<string, string> = {
  oos_rate_pct: "Out-of-school rate (%)", ner_secondary: "Secondary net enrolment (%)", lays: "Learning-adjusted years",
  lowsec_completion_pct: "Lower-secondary completion (%)", youth_neet_pct: "Youth NEET (%)", internet_users_pct: "Internet users (%)",
};

export function CompareView() {
  const { scored, byIso } = useEngine();
  const router = useRouter();
  const params = useSearchParams();
  const reduce = useReducedMotion();
  const fallback = useMemo(() => [...scored].filter((c) => c.score !== null)
    .sort((a, b) => (b.score as number) - (a.score as number)).slice(0, 3).map((c) => c.iso3), [scored]);
  const sel = useMemo(() => {
    const raw = (params.get("c") ?? "").split(",").map((s) => s.trim().toUpperCase()).filter((s) => byIso.has(s));
    return (raw.length ? [...new Set(raw)] : fallback).slice(0, 4);
  }, [params, byIso, fallback]);
  const rows = sel.map((iso) => byIso.get(iso) as Scored);
  const [measure, setMeasure] = useState("oos_rate_pct");
  const [ts, setTs] = useState<Record<string, Record<string, [number, number][]>>>({});

  useEffect(() => {
    let alive = true;
    Promise.all(sel.map((iso) => fetch(`/data/ts/${iso}.json`).then((r) => (r.ok ? r.json() : {})).catch(() => ({}))))
      .then((all) => { if (alive) setTs(Object.fromEntries(sel.map((iso, i) => [iso, all[i]]))); });
    return () => { alive = false; };
  }, [sel]);

  const setSel = (next: string[]) => router.replace(`/app/compare?c=${next.join(",")}`, { scroll: false });
  const series = rows.map((c, i) => ({ name: c.name, color: SERIES[i], points: ts[c.iso3]?.[measure] ?? [] })).filter((s) => s.points.length);

  return (
    <div className="space-y-6">
      <header className="enter max-w-[780px]">
        <h1 className="display text-[38px] md:text-[48px]">Compare countries</h1>
        <p className="mt-3 max-w-[62ch] text-[15.5px] leading-relaxed text-muted">Put up to four countries side by side: score, what drives it, the evidence and the trend. The link updates as you go, so you can share the comparison.</p>
      </header>

      <div className="enter flex flex-wrap items-center gap-2" style={{ "--i": 1 } as React.CSSProperties}>
        <AnimatePresence initial={false}>
          {rows.map((c, i) => (
            <motion.span key={c.iso3} layout={!reduce}
              initial={reduce ? { opacity: 0 } : { opacity: 0, transform: "scale(0.95)" }}
              animate={reduce ? { opacity: 1 } : { opacity: 1, transform: "scale(1)" }}
              exit={reduce ? { opacity: 0 } : { opacity: 0, transform: "scale(0.95)" }}
              transition={{ duration: 0.2, ease: [0.23, 1, 0.32, 1] }}
              className="inline-flex items-center gap-2 rounded-full bg-surface py-1.5 pl-3 pr-1.5 text-[13.5px] font-medium shadow-[var(--shadow-float)]">
              <span className="h-2.5 w-2.5 rounded-full" style={{ background: SERIES[i] }} aria-hidden />
              {c.name}
              <button type="button" aria-label={`Remove ${c.name}`} disabled={rows.length <= 1}
                onClick={() => setSel(sel.filter((x) => x !== c.iso3))}
                className="press grid h-6 w-6 place-items-center rounded-full hover:bg-canvas disabled:opacity-30"><X size={13} /></button>
            </motion.span>
          ))}
        </AnimatePresence>
        {sel.length < 4 && (
          <div className="w-full sm:w-[280px]">
            <CountrySearch scored={scored} placeholder="Add a country" hrefFor={(iso) => `/app/compare?c=${[...sel.filter((x) => x !== iso), iso].join(",")}`} />
          </div>
        )}
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {rows.map((c, i) => (
          <Link key={c.iso3} href={`/app/country/${c.iso3}`} className="card lift enter block p-5" style={{ "--i": i + 2 } as React.CSSProperties}>
            <div className="flex items-center gap-2 text-[13px] text-muted"><span className="h-2.5 w-2.5 rounded-full" style={{ background: SERIES[i] }} />{c.region}</div>
            <div className="mt-1 text-[18px] font-semibold tracking-[-0.02em]">{c.name}</div>
            <div className="mt-3 flex items-end justify-between gap-2">
              <AnimatedNumber value={c.score} className="text-[34px] leading-none" />
              <TierPill tier={c.tier} />
            </div>
            <div className="mt-2 text-[12.5px] text-faint">{c.rank ? `Rank ${c.rank}` : "Not scored"}</div>
          </Link>
        ))}
      </div>

      <Card className="enter" >
        <CardTitle title="What drives each score" note="Component scores from 0 (least vulnerable) to 100 (most). Missing components are marked." />
        <div className="grid gap-x-10 gap-y-6 md:grid-cols-2">
          {KEYS.map((k) => (
            <div key={k}>
              <div className="mb-2 text-[13.5px] font-medium">{LONG_LABEL[k]}</div>
              <div className="space-y-1.5">
                {rows.map((c, i) => {
                  const v = c.components[k];
                  return (
                    <div key={c.iso3} className="grid grid-cols-[minmax(80px,120px)_1fr_44px] items-center gap-2">
                      <span className="truncate text-[12.5px] text-muted">{c.name}</span>
                      <span className="h-2.5 overflow-hidden rounded-[4px] bg-canvas">
                        <span className="bar-fill block h-full w-full rounded-[4px]" style={{ background: SERIES[i], transform: `scaleX(${(v ?? 0) / 100})` }} />
                      </span>
                      <span className={`num text-right text-[12.5px] ${v === null ? "text-faint" : ""}`}>{v === null ? "n/a" : v.toFixed(0)}</span>
                    </div>
                  );
                })}
              </div>
            </div>
          ))}
        </div>
      </Card>

      <Card className="enter overflow-hidden p-0 md:p-0">
        <div className="p-6 pb-3"><h2 className="text-[19px] font-semibold tracking-[-0.025em]">The evidence, side by side</h2></div>
        <div className="overflow-auto">
          <table className="w-full min-w-[640px] text-left text-[13.5px]">
            <thead className="text-[12px] text-muted"><tr className="border-b border-rule">
              <th className="px-4 py-2.5 pl-6 font-medium">Indicator</th>
              {rows.map((c, i) => <th key={c.iso3} className="px-4 py-2.5 font-medium"><span className="inline-flex items-center gap-1.5"><span className="h-2 w-2 rounded-full" style={{ background: SERIES[i] }} />{c.name}</span></th>)}
            </tr></thead>
            <tbody>{ROWS.map(([label, key, unit, d]) => (
              <tr key={key} className="border-b border-rule/60">
                <td className="px-4 py-2.5 pl-6 text-ink/80">{label}</td>
                {rows.map((c) => { const ind = c.ind[key];
                  return <td key={c.iso3} className={`num px-4 py-2.5 ${ind ? "" : "text-faint"}`}>{ind ? fmt(ind.v, unit, d) : "No data"}{ind?.y ? <span className="ml-1.5 text-[11px] text-faint">{ind.y}</span> : null}</td>; })}
              </tr>
            ))}</tbody>
          </table>
        </div>
      </Card>

      <Card className="enter">
        <CardTitle title="Over time">
          <select value={measure} onChange={(e) => setMeasure(e.target.value)} aria-label="Measure" className="rounded-full border-0 bg-canvas px-3.5 py-1.5 text-[13px]">
            {Object.entries(TRENDS).map(([k, l]) => <option key={k} value={k}>{l}</option>)}
          </select>
        </CardTitle>
        {series.length ? <TrendChart series={series} unit={measure === "lays" ? " yrs" : "%"} /> : <p className="text-[13.5px] text-muted">None of these countries has a time series for this measure.</p>}
        <Source>Challenge dataset and World Bank WDI. Each point is a reported year; gaps are years with no report.</Source>
      </Card>
    </div>
  );
}
