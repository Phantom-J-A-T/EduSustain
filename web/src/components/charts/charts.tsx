"use client";

import { useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import { geoNaturalEarth1, geoPath } from "d3-geo";
import { scaleLinear, scaleQuantize } from "d3-scale";
import { line as d3line } from "d3-shape";
import { motion, useReducedMotion } from "motion/react";
import { WORLD } from "@/lib/geo";
import { KEYS, LONG_LABEL, VULNERABLE_AT, fmt, type Alloc, type Key, type Quadrant, type Robust, type Scored } from "@/lib/engine";
import { COMP_COLOR, EMBER } from "@/components/ui";
import { AXIS, GRID, Tooltip, useWidth, type Tip } from "./base";

/* ----------------------------------------------------------------------------------- world map */
export function WorldMap({ scored, height = 420, interactive = true }: { scored: Scored[]; height?: number; interactive?: boolean }) {
  const [ref, w] = useWidth<HTMLDivElement>(900);
  const [tip, setTip] = useState<Tip | null>(null);
  const router = useRouter();
  const by = useMemo(() => new Map(scored.map((c) => [c.iso3, c])), [scored]);
  const color = scaleQuantize<string>().domain([0, 100]).range(EMBER);
  const h = Math.min(height, w * 0.52);
  const projection = useMemo(() => geoNaturalEarth1().rotate([-10, 0])
    .fitExtent([[4, 4], [w - 4, h - 4]], { type: "FeatureCollection", features: WORLD } as never), [w, h]);
  const path = geoPath(projection);
  return (
    <div ref={ref} className="relative w-full min-w-0">
      <svg width={w} height={h} role="img" aria-label="World map of education vulnerability scores">
        <defs>
          <pattern id="nodata" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
            <rect width="6" height="6" fill="#e6ebe5" /><line x1="0" y1="0" x2="0" y2="6" stroke="#d3dad2" strokeWidth="2" />
          </pattern>
        </defs>
        {WORLD.map((f) => {
          const c = f.iso3 ? by.get(f.iso3) : undefined;
          const fill = c?.score != null ? color(c.score) : "url(#nodata)";
          return (
            <path key={f.id + f.properties.name} d={path(f as never) ?? ""} fill={fill} stroke="#fbfcfa" strokeWidth={0.6}
              className={`region ${interactive && c ? "cursor-pointer hover:opacity-80" : ""}`}
              onMouseMove={interactive ? (e) => {
                const r = (e.currentTarget.ownerSVGElement as SVGSVGElement).getBoundingClientRect();
                setTip({ x: e.clientX - r.left, y: e.clientY - r.top, content: c ? (
                  <><b>{c.name}</b><br />{c.score !== null ? <>Score <span className="num">{c.score.toFixed(1)}</span>, {c.tier}, rank {c.rank}</> : "Not scored: too little recent data"}</>
                ) : <><b>{f.properties.name}</b><br />No data</> });
              } : undefined}
              onMouseLeave={() => setTip(null)}
              onClick={interactive && c ? () => router.push(`/app/country/${c.iso3}`) : undefined} />
          );
        })}
      </svg>
      {interactive && (
        <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-2 text-[12px] text-muted">
          <span>Lower need</span>
          <div className="flex overflow-hidden rounded-full">{EMBER.map((c) => <span key={c} className="h-2.5 w-7" style={{ background: c }} />)}</div>
          <span>Higher need</span>
          <span className="ml-2 inline-flex items-center gap-1.5"><span className="h-2.5 w-5 rounded-full" style={{ background: "repeating-linear-gradient(45deg,#e6ebe5 0 3px,#d3dad2 3px 5px)" }} />Not scored</span>
        </div>
      )}
      <Tooltip tip={tip} />
    </div>
  );
}

/* ----------------------------------------------------------------------------------- priority ladder (signature) */
export function Ladder({ rows, onPick }: { rows: Scored[]; onPick?: (iso: string) => void }) {
  const reduce = useReducedMotion();
  return (
    <ol className="space-y-2.5">
      {rows.map((c, i) => (
        <motion.li key={c.iso3} layout={reduce ? false : "position"} transition={{ layout: { duration: 0.3, ease: [0.77, 0, 0.175, 1] } }}>
          <button type="button" onClick={() => onPick?.(c.iso3)} disabled={!onPick} aria-label={`${c.name}, rank ${i + 1}, score ${c.score?.toFixed(1)}`}
            className="press grid w-full grid-cols-[22px_minmax(96px,0.9fr)_2fr_44px] items-center gap-3 rounded-xl px-1 py-1 text-left enabled:hover:bg-canvas/70">
            <span className="num text-[12px] text-faint">{i + 1}</span>
            <span className="truncate text-[14px] font-medium text-ink">{c.name}</span>
            <span className="h-3.5 rounded-[4px] bg-canvas">
              <motion.span className="block h-full origin-left rounded-[4px]"
                style={{ width: `${Math.max(c.score ?? 0, 3)}%`, background: i === 0 ? "#ee5d36" : "#12302a" }}
                initial={reduce ? false : { scaleX: 0 }} animate={{ scaleX: 1 }}
                transition={{ duration: 0.7, delay: 0.15 + i * 0.07, ease: [0.16, 1, 0.3, 1] }} />
            </span>
            <span className="num text-right text-[13px] text-ink">{c.score?.toFixed(1)}</span>
          </button>
        </motion.li>
      ))}
    </ol>
  );
}

/* ----------------------------------------------------------------------------------- stacked contribution bars */
export function DriverBars({ rows, onPick }: { rows: Scored[]; onPick?: (iso: string) => void }) {
  const [ref, w] = useWidth<HTMLDivElement>(800);
  const [tip, setTip] = useState<Tip | null>(null);
  const label = Math.min(170, w * 0.28), row = 26, top = 8, h = rows.length * row + top + 24;
  const x = scaleLinear().domain([0, 100]).range([label, w - 40]);
  return (
    <div ref={ref} className="relative w-full min-w-0 overflow-x-clip">
      <svg width={w} height={h} role="img" aria-label="Vulnerability score by component for top countries">
        {[0, 25, 50, 75, 100].map((t) => (
          <g key={t}><line x1={x(t)} x2={x(t)} y1={top} y2={h - 22} stroke={GRID} /><text x={x(t)} y={h - 6} textAnchor="middle" {...AXIS}>{t}</text></g>
        ))}
        {rows.map((c, i) => {
          let acc = 0;
          const y = top + i * row;
          return (
            <g key={c.iso3} className={onPick ? "cursor-pointer" : ""} onClick={() => onPick?.(c.iso3)}>
              <text x={label - 10} y={y + row / 2 + 4} textAnchor="end" fontSize={12.5} fill="#111613">{c.name.length > 24 ? c.name.slice(0, 23) + "…" : c.name}</text>
              {KEYS.map((k) => {
                const v = c.contrib[k] ?? 0;
                const x0 = x(acc); acc += v;
                return v > 0 ? (
                  <rect key={k} x={x0} y={y + 5} width={Math.max(0, x(acc) - x0 - 1.5)} height={row - 10} rx={4} fill={COMP_COLOR[k]}
                    onMouseMove={(e) => {
                      const r = (e.currentTarget.ownerSVGElement as SVGSVGElement).getBoundingClientRect();
                      setTip({ x: e.clientX - r.left, y: e.clientY - r.top, content: <><b>{c.name}</b><br />{LONG_LABEL[k]}: <span className="num">{v.toFixed(1)}</span> points</> });
                    }} onMouseLeave={() => setTip(null)} />
                ) : null;
              })}
              <text x={x(acc) + 6} y={y + row / 2 + 4} {...AXIS} fill="#111613">{c.score?.toFixed(1)}</text>
            </g>
          );
        })}
      </svg>
      <Tooltip tip={tip} />
    </div>
  );
}

export function ComponentLegend() {
  return (
    <div className="flex flex-wrap gap-x-4 gap-y-2 text-[12.5px] text-muted">
      {KEYS.map((k) => <span key={k} className="inline-flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-[3px]" style={{ background: COMP_COLOR[k] }} />{LONG_LABEL[k]}</span>)}
    </div>
  );
}

/* ----------------------------------------------------------------------------------- rank stability */
export function RankRange({ rows, robust }: { rows: Scored[]; robust: Map<string, Robust> }) {
  const [ref, w] = useWidth<HTMLDivElement>(800);
  const [tip, setTip] = useState<Tip | null>(null);
  const data = rows.map((c) => ({ c, r: robust.get(c.iso3) })).filter((d) => d.r);
  const maxR = Math.max(12, ...data.map((d) => d.r!.rankP90)) + 2;
  const label = Math.min(170, w * 0.28), row = 26, top = 8, h = data.length * row + top + 24;
  const x = scaleLinear().domain([1, maxR]).range([label, w - 16]);
  const ticks = x.ticks(6).filter((t) => Number.isInteger(t));
  return (
    <div ref={ref} className="relative w-full min-w-0 overflow-x-clip">
      <svg width={w} height={h} role="img" aria-label="Rank range across 2,000 alternative weightings">
        {ticks.map((t) => <g key={t}><line x1={x(t)} x2={x(t)} y1={top} y2={h - 22} stroke={GRID} /><text x={x(t)} y={h - 6} textAnchor="middle" {...AXIS}>{t}</text></g>)}
        {data.map(({ c, r }, i) => {
          const y = top + i * row + row / 2;
          return (
            <g key={c.iso3} onMouseMove={(e) => {
              const b = (e.currentTarget.ownerSVGElement as SVGSVGElement).getBoundingClientRect();
              setTip({ x: e.clientX - b.left, y: e.clientY - b.top, content: <><b>{c.name}</b><br />Median rank <span className="num">{Math.round(r!.rankMedian)}</span>, range {Math.round(r!.rankP10)} to {Math.round(r!.rankP90)}<br />Top 10 in {Math.round(r!.topShare * 100)}% of weightings</> });
            }} onMouseLeave={() => setTip(null)}>
              <text x={label - 10} y={y + 4} textAnchor="end" fontSize={12.5} fill="#111613">{c.name.length > 24 ? c.name.slice(0, 23) + "…" : c.name}</text>
              <rect x={x(r!.rankP10)} y={y - 4} width={Math.max(8, x(r!.rankP90) - x(r!.rankP10))} height={8} rx={4} fill="#dceae2" />
              <circle cx={x(r!.rankMedian)} cy={y} r={6} fill="#12302a" stroke="#fbfcfa" strokeWidth={2} />
            </g>
          );
        })}
      </svg>
      <Tooltip tip={tip} />
    </div>
  );
}

/* ----------------------------------------------------------------------------------- horizontal component bars (country) */
export function ContributionBars({ c }: { c: Scored }) {
  return (
    <div className="space-y-3">
      {KEYS.map((k) => {
        const v = c.contrib[k], comp = c.components[k];
        return (
          <div key={k} className="grid grid-cols-[150px_1fr_64px] items-center gap-3">
            <span className="text-[13px] text-muted">{LONG_LABEL[k]}</span>
            <span className="h-3 rounded-[4px] bg-canvas">
              {comp !== null && <span className="block h-full rounded-[4px]" style={{ width: `${Math.max(2, ((v ?? 0) / 45) * 100)}%`, background: COMP_COLOR[k] }} />}
            </span>
            <span className="num text-right text-[13px]">{comp === null ? <span className="text-faint">no data</span> : `${(v ?? 0).toFixed(1)} pts`}</span>
          </div>
        );
      })}
    </div>
  );
}

/* ----------------------------------------------------------------------------------- AI quadrant scatter */
export function QuadrantChart({ rows, cut, highlight, onPick }: {
  rows: (Scored & { quadrant: Quadrant })[]; cut: number; highlight?: string; onPick?: (iso: string) => void }) {
  const [ref, w] = useWidth<HTMLDivElement>(900);
  const [tip, setTip] = useState<Tip | null>(null);
  const h = Math.min(480, Math.max(320, w * 0.55)), m = { l: 44, r: 16, t: 16, b: 40 };
  const x = scaleLinear().domain([0, 100]).range([m.l, w - m.r]);
  const y = scaleLinear().domain([0.12, 0.84]).range([h - m.b, m.t]);
  const labelled = new Set([...rows.filter((r) => r.quadrant === "Double deficit").sort((a, b) => (b.score ?? 0) - (a.score ?? 0)).slice(0, 4).map((r) => r.iso3), highlight ?? ""]);
  return (
    <div ref={ref} className="relative w-full min-w-0 overflow-x-clip">
      <svg width={w} height={h} role="img" aria-label="Education vulnerability against IMF AI Preparedness Index">
        <rect x={x(VULNERABLE_AT)} y={y(cut)} width={x(100) - x(VULNERABLE_AT)} height={y(0.12) - y(cut)} fill="#fde4da" opacity={0.55} rx={14} />
        {[0, 20, 40, 60, 80, 100].map((t) => <text key={t} x={x(t)} y={h - 18} textAnchor="middle" {...AXIS}>{t}</text>)}
        {[0.2, 0.4, 0.6, 0.8].map((t) => <g key={t}><line x1={m.l} x2={w - m.r} y1={y(t)} y2={y(t)} stroke={GRID} /><text x={m.l - 8} y={y(t) + 4} textAnchor="end" {...AXIS}>{t.toFixed(1)}</text></g>)}
        <line x1={x(VULNERABLE_AT)} x2={x(VULNERABLE_AT)} y1={m.t} y2={h - m.b} stroke="#8a938d" strokeDasharray="3 4" />
        <line x1={m.l} x2={w - m.r} y1={y(cut)} y2={y(cut)} stroke="#8a938d" strokeDasharray="3 4" />
        <text x={w - m.r} y={h - 2} textAnchor="end" fontSize={11.5} fill="#59625d">Education vulnerability (Edustain) →</text>
        <text x={12} y={m.t + 4} fontSize={11.5} fill="#59625d" transform={`rotate(-90 12 ${m.t + 4})`} textAnchor="end">AI preparedness (IMF) →</text>
        {rows.map((c) => {
          const dd = c.quadrant === "Double deficit", hl = c.iso3 === highlight;
          return (
            <circle key={c.iso3} cx={x(c.score as number)} cy={y(c.ind.aipi.v)} r={hl ? 8 : dd ? 6 : 5}
              fill={hl ? "#12302a" : dd ? "#ee5d36" : "#b9c3bc"} stroke="#fbfcfa" strokeWidth={1.5}
              className={onPick ? "cursor-pointer" : ""} onClick={() => onPick?.(c.iso3)}
              onMouseMove={(e) => {
                const b = (e.currentTarget.ownerSVGElement as SVGSVGElement).getBoundingClientRect();
                setTip({ x: e.clientX - b.left, y: e.clientY - b.top, content: <><b>{c.name}</b><br />Vulnerability <span className="num">{c.score?.toFixed(1)}</span>, AI preparedness <span className="num">{c.ind.aipi.v.toFixed(2)}</span><br />{c.quadrant}</> });
              }} onMouseLeave={() => setTip(null)} />
          );
        })}
        {rows.filter((c) => labelled.has(c.iso3)).map((c) => (
          <text key={c.iso3} x={x(c.score as number)} y={y(c.ind.aipi.v) - 11} textAnchor="middle" fontSize={11.5} fontWeight={500} fill="#111613">{c.name}</text>
        ))}
      </svg>
      <Tooltip tip={tip} />
    </div>
  );
}

/* ----------------------------------------------------------------------------------- trend line */
export function TrendChart({ series, unit = "" }: { series: { name: string; color: string; points: [number, number][] }[]; unit?: string }) {
  const [ref, w] = useWidth<HTMLDivElement>(600);
  const [tip, setTip] = useState<Tip | null>(null);
  const pts = series.flatMap((s) => s.points);
  if (!pts.length) return <p className="text-[13px] text-muted">No time series for this measure.</p>;
  const h = 240, m = { l: 40, r: 12, t: 12, b: 28 };
  const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]);
  const x = scaleLinear().domain([Math.min(...xs), Math.max(...xs)]).range([m.l, w - m.r]);
  const y = scaleLinear().domain([Math.min(0, Math.min(...ys)), Math.max(...ys) * 1.08 || 1]).nice().range([h - m.b, m.t]);
  const ln = d3line<[number, number]>().x((d) => x(d[0])).y((d) => y(d[1]));
  return (
    <div ref={ref} className="relative w-full min-w-0 overflow-x-clip">
      <svg width={w} height={h} role="img" aria-label="Trend over time">
        {y.ticks(4).map((t) => <g key={t}><line x1={m.l} x2={w - m.r} y1={y(t)} y2={y(t)} stroke={GRID} /><text x={m.l - 8} y={y(t) + 4} textAnchor="end" {...AXIS}>{t}</text></g>)}
        {x.ticks(6).filter(Number.isInteger).map((t) => <text key={t} x={x(t)} y={h - 8} textAnchor="middle" {...AXIS}>{t}</text>)}
        {series.map((s) => (
          <g key={s.name}>
            <path d={ln(s.points) ?? ""} fill="none" stroke={s.color} strokeWidth={2} />
            {s.points.map((p) => (
              <circle key={p[0]} cx={x(p[0])} cy={y(p[1])} r={4} fill={s.color} stroke="#fbfcfa" strokeWidth={2}
                onMouseMove={(e) => {
                  const b = (e.currentTarget.ownerSVGElement as SVGSVGElement).getBoundingClientRect();
                  setTip({ x: e.clientX - b.left, y: e.clientY - b.top, content: <><b>{s.name}</b>, {p[0]}<br /><span className="num">{fmt(p[1], unit)}</span></> });
                }} onMouseLeave={() => setTip(null)} />
            ))}
          </g>
        ))}
      </svg>
      {series.length > 1 && (
        <div className="mt-2 flex flex-wrap gap-4 text-[12.5px] text-muted">
          {series.map((s) => <span key={s.name} className="inline-flex items-center gap-1.5"><span className="h-0.5 w-4" style={{ background: s.color }} />{s.name}</span>)}
        </div>
      )}
      <Tooltip tip={tip} />
    </div>
  );
}

/* ----------------------------------------------------------------------------------- paired bars (girls vs boys) */
export function PairBars({ rows }: { rows: { label: string; f: number; m: number }[] }) {
  const max = Math.max(100, ...rows.flatMap((r) => [r.f, r.m]));
  return (
    <div className="space-y-4">
      {rows.map((r) => (
        <div key={r.label}>
          <div className="mb-1.5 text-[13px] text-muted">{r.label}</div>
          {([["Girls", r.f, "#ee5d36"], ["Boys", r.m, "#12302a"]] as const).map(([who, v, col]) => (
            <div key={who} className="mb-1 grid grid-cols-[44px_1fr_52px] items-center gap-2">
              <span className="text-[12px] text-faint">{who}</span>
              <span className="h-2.5 rounded-[4px] bg-canvas"><span className="block h-full rounded-[4px]" style={{ width: `${(v / max) * 100}%`, background: col }} /></span>
              <span className="num text-right text-[12.5px]">{v.toFixed(1)}%</span>
            </div>
          ))}
        </div>
      ))}
    </div>
  );
}

/* ----------------------------------------------------------------------------------- spending scatter */
export function SpendScatter({ rows, highlight, onPick }: { rows: Scored[]; highlight: string[]; onPick?: (iso: string) => void }) {
  const [ref, w] = useWidth<HTMLDivElement>(900);
  const [tip, setTip] = useState<Tip | null>(null);
  const d = rows.filter((c) => c.ind.edu_spend_gdp_pct && c.ind.lays);
  const h = Math.min(440, Math.max(300, w * 0.5)), m = { l: 40, r: 16, t: 16, b: 40 };
  const x = scaleLinear().domain([0, Math.min(14, Math.max(...d.map((c) => c.ind.edu_spend_gdp_pct.v)) + 0.5)]).range([m.l, w - m.r]);
  const y = scaleLinear().domain([0, 14]).range([h - m.b, m.t]);
  return (
    <div ref={ref} className="relative w-full min-w-0 overflow-x-clip">
      <svg width={w} height={h} role="img" aria-label="Education spending against learning-adjusted years">
        {[2, 4, 6, 8, 10, 12].map((t) => <g key={t}><line x1={m.l} x2={w - m.r} y1={y(t)} y2={y(t)} stroke={GRID} /><text x={m.l - 8} y={y(t) + 4} textAnchor="end" {...AXIS}>{t}</text></g>)}
        {x.ticks(7).map((t) => <text key={t} x={x(t)} y={h - 18} textAnchor="middle" {...AXIS}>{t}%</text>)}
        <rect x={m.l} y={y(6)} width={x(4) - m.l} height={y(0) - y(6)} fill="#fde4da" opacity={0.55} rx={12} />
        <line x1={x(4)} x2={x(4)} y1={m.t} y2={h - m.b} stroke="#8a938d" strokeDasharray="3 4" />
        <text x={x(4) + 6} y={m.t + 10} fontSize={11.5} fill="#59625d">4% of GDP benchmark</text>
        <text x={w - m.r} y={h - 2} textAnchor="end" fontSize={11.5} fill="#59625d">Public education spending, % of GDP →</text>
        {d.map((c) => {
          const hl = highlight.includes(c.iso3);
          return (
            <g key={c.iso3}>
              <circle cx={x(Math.min(c.ind.edu_spend_gdp_pct.v, x.domain()[1]))} cy={y(c.ind.lays.v)} r={hl ? 7 : 5}
                fill={hl ? "#ee5d36" : "#12302a"} fillOpacity={hl ? 1 : 0.42} stroke="#fbfcfa" strokeWidth={1.5}
                className={onPick ? "cursor-pointer" : ""} onClick={() => onPick?.(c.iso3)}
                onMouseMove={(e) => {
                  const b = (e.currentTarget.ownerSVGElement as SVGSVGElement).getBoundingClientRect();
                  setTip({ x: e.clientX - b.left, y: e.clientY - b.top, content: <><b>{c.name}</b><br />Spending <span className="num">{c.ind.edu_spend_gdp_pct.v.toFixed(1)}%</span> of GDP<br />Learning-adjusted years <span className="num">{c.ind.lays.v.toFixed(1)}</span></> });
                }} onMouseLeave={() => setTip(null)} />
              {hl && <text x={x(c.ind.edu_spend_gdp_pct.v)} y={y(c.ind.lays.v) - 11} textAnchor="middle" fontSize={11.5} fontWeight={500} fill="#111613">{c.name}</text>}
            </g>
          );
        })}
      </svg>
      <Tooltip tip={tip} />
    </div>
  );
}

/* ----------------------------------------------------------------------------------- allocation bars */
export function AllocationBars({ rows }: { rows: Alloc[] }) {
  const max = Math.max(...rows.map((r) => r.amount), 1);
  return (
    <div className="space-y-2.5">
      {rows.map((r) => (
        <div key={r.iso3} className="grid grid-cols-[minmax(110px,180px)_1fr_86px] items-center gap-3">
          <span className="truncate text-[13.5px]">{r.name}</span>
          <span className="h-3.5 rounded-[4px] bg-canvas"><span className="block h-full rounded-[4px] bg-forest" style={{ width: `${(r.amount / max) * 100}%` }} /></span>
          <span className="num text-right text-[13px]">${r.amount.toFixed(1)}M</span>
        </div>
      ))}
    </div>
  );
}

export { type Key };
