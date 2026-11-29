"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import { ArrowUpRight, DownloadSimple, Sparkle, Warning } from "@phosphor-icons/react";
import { KEYS, LONG_LABEL, NO_CHANGE, QUADRANT_TEXT, fmt, people, scenarioOutcome, type Indicator, type Scenario, type Scored } from "@/lib/engine";
import { AnimatedNumber } from "@/components/motion";
import { buildFacts, briefMarkdown } from "@/lib/brief";
import { useEngine } from "@/lib/store";
import { Card, CardTitle, ComponentWord, Source, TierPill } from "@/components/ui";
import { ContributionBars, PairBars, TrendChart } from "@/components/charts/charts";

const TRENDS: Record<string, { label: string; unit: string }> = {
  oos_rate_pct: { label: "Out-of-school rate", unit: "%" },
  ner_secondary: { label: "Secondary net enrolment", unit: "%" },
  lays: { label: "Learning-adjusted years", unit: " yrs" },
  lowsec_completion_pct: { label: "Lower-secondary completion", unit: "%" },
  youth_neet_pct: { label: "Youth NEET", unit: "%" },
  internet_users_pct: { label: "Internet users", unit: "%" },
  edu_spend_gdp_pct: { label: "Education spending, % of GDP", unit: "%" },
};

function Evidence({ title, rows }: { title: string; rows: [string, Indicator | undefined, string, string?][] }) {
  return (
    <div className="tile bg-canvas/70 p-5">
      <h3 className="mb-3 text-[14px] font-semibold">{title}</h3>
      <dl className="space-y-3">
        {rows.map(([label, ind, unit, note]) => (
          <div key={label} className="flex items-baseline justify-between gap-3">
            <dt className="text-[13px] leading-snug text-ink">{label}
              <span className="block text-[11.5px] text-faint">{ind?.y ?? "No recent data"}{note ? `, ${note}` : ""}</span></dt>
            <dd className={`num shrink-0 text-[14px] ${ind ? "text-ink" : "text-faint"}`}>{ind ? (unit === "$" ? "$" + Math.round(ind.v).toLocaleString("en-US") : unit === "ratio" ? fmt(ind.v, "", 0) : fmt(ind.v, unit, unit === "" ? 2 : 1)) : "No data"}</dd>
          </div>
        ))}
      </dl>
    </div>
  );
}

export function CountryView({ iso }: { iso: string }) {
  const { byIso, scored, robust, lens } = useEngine();
  const router = useRouter();
  const c = byIso.get(iso) as Scored | undefined;
  const names = useMemo(() => new Map(scored.map((x) => [x.iso3, x.name])), [scored]);
  const [ts, setTs] = useState<Record<string, [number, number][]> | null>(null);
  const [measure, setMeasure] = useState("oos_rate_pct");
  const [summary, setSummary] = useState<string | null>(null);
  const [status, setStatus] = useState<string>("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    fetch(`/data/ts/${iso}.json`).then((r) => (r.ok ? r.json() : {})).then(setTs).catch(() => setTs({}));
  }, [iso]);

  if (!c) return <Card><p>Unknown country code {iso}. <Link className="underline" href="/app/rankings">Back to the ranking</Link>.</p></Card>;

  const r = robust.get(iso);
  const quad = lens.rows.find((x) => x.iso3 === iso)?.quadrant ?? null;
  const drivers = KEYS.filter((k) => c.components[k] !== null && c.score !== null)
    .sort((a, b) => (c.contrib[b] ?? 0) - (c.contrib[a] ?? 0)).slice(0, 2);
  const facts = buildFacts(c, r, quad, names);
  const options = [...scored].sort((a, b) => (a.score === null ? 1 : 0) - (b.score === null ? 1 : 0) || (b.score ?? 0) - (a.score ?? 0) || a.name.localeCompare(b.name));
  const actions = c.recs.filter((x) => x.category !== "Data gap");
  const gaps = c.recs.filter((x) => x.category === "Data gap");
  const gender = [
    ["Primary net enrolment", "ner_primary_female", "ner_primary_male"],
    ["Secondary net enrolment", "ner_secondary_female", "ner_secondary_male"],
    ["Lower-secondary completion", "lowsec_completion_female_pct", "lowsec_completion_male_pct"],
    ["Tertiary gross enrolment", "ger_tertiary_female", "ger_tertiary_male"],
  ].filter(([, f, m]) => c.ind[f] && c.ind[m]).map(([label, f, m]) => ({ label, f: c.ind[f].v, m: c.ind[m].v }));
  const peers = c.peers.map((p) => ({ ...p, s: byIso.get(p.iso3) }));
  const learnFrom = peers.filter((p) => (p.nerChange ?? 0) > 2).sort((a, b) => (b.nerChange ?? 0) - (a.nerChange ?? 0))[0];
  const measures = Object.keys(TRENDS).filter((k) => ts?.[k]?.length);

  const download = () => {
    const url = URL.createObjectURL(new Blob([briefMarkdown(facts, summary)], { type: "text/markdown" }));
    Object.assign(document.createElement("a"), { href: url, download: `edustain_brief_${iso}.md` }).click();
    URL.revokeObjectURL(url);
  };
  const writeSummary = async () => {
    setBusy(true); setStatus("");
    try {
      const res = await fetch("/api/brief", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ facts }) });
      const j = await res.json();
      if (!res.ok) throw new Error(j.error ?? "The summary service did not respond.");
      setSummary(j.summary); setStatus(j.status);
    } catch (e) { setStatus(e instanceof Error ? e.message : "The summary could not be written."); }
    finally { setBusy(false); }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center gap-2">
        <select value={iso} onChange={(e) => router.push(`/app/country/${e.target.value}`)} aria-label="Choose a country"
          className="rounded-full border-0 bg-surface px-4 py-2 text-[13.5px] shadow-[var(--shadow-float)]">
          {options.map((o) => <option key={o.iso3} value={o.iso3}>{o.name}{o.score === null ? " (not scored)" : ""}</option>)}
        </select>
      </div>

      <div className="grid gap-6 lg:grid-cols-12">
        <Card className="enter lg:col-span-7">
          <p className="text-[13px] text-muted">{c.region}, {c.income}</p>
          <h1 className="display mt-1 text-[40px] md:text-[54px]">{c.name}</h1>
          {c.score !== null ? (
            <>
              <div className="mt-5 flex flex-wrap items-end gap-x-5 gap-y-3">
                <span className="text-[64px] font-medium leading-[0.9] tracking-[-0.04em]"><AnimatedNumber value={c.score} /><span className="num text-[20px] text-faint"> / 100</span></span>
                <div className="pb-1.5"><TierPill tier={c.tier} /><p className="mt-1.5 text-[13.5px] text-muted">Rank <b className="text-ink">{c.rank}</b> of {scored.filter((x) => x.score !== null).length}</p></div>
              </div>
              <p className="mt-5 max-w-[56ch] text-[15px] leading-relaxed text-ink/85">
                Driven most by {drivers.map((k, i) => <span key={k}>{i > 0 && " and "}<ComponentWord k={k}>{LONG_LABEL[k].toLowerCase()}</ComponentWord></span>)}.{" "}
                {r && (Math.round(r.rankP10) === Math.round(r.rankP90)
                  ? <>The rank holds under every one of 2,000 alternative weightings.</>
                  : <>Across 2,000 alternative weightings the rank stays between {Math.round(r.rankP10)} and {Math.round(r.rankP90)}, in the top 10 for {Math.round(r.topShare * 100)}% of them.</>)}
              </p>
              {c.coverage < 4 && <p className="mt-3 text-[13px] text-muted">Partial evidence: {4 - c.coverage} of 4 components has no recent data, so the other weights were re-scaled.</p>}
            </>
          ) : (
            <p className="mt-4 max-w-[56ch] text-[15px] leading-relaxed text-ink/85">Not scored: only {c.coverage} of 4 components have data since 2012, and at least 3 are needed. The evidence below is still shown, and the gaps are themselves a finding.</p>
          )}
          {c.quality && <p className="mt-4 flex gap-2 rounded-2xl bg-butter px-4 py-3 text-[13px]"><Warning size={18} className="shrink-0" />Check the data: {c.quality}</p>}
        </Card>
        <Card className="enter lg:col-span-5" style={{ "--i": 1 } as React.CSSProperties}>
          <CardTitle title="What the score is made of" note="Points each component adds to the score." />
          {c.score !== null ? <ContributionBars c={c} /> : <p className="text-[13.5px] text-muted">No score to break down.</p>}
          {quad && (
            <div className="tile mt-6 p-4" style={{ background: quad === "Double deficit" ? "#fde4da" : "#d9eee3" }}>
              <div className="text-[13px] font-semibold">AI-era position: {quad}</div>
              <p className="mt-1 text-[13px] leading-relaxed text-ink/75">{QUADRANT_TEXT[quad]}</p>
            </div>
          )}
        </Card>
      </div>

      {c.score !== null && <ScenarioCard c={c} />}

      <Card className="enter">
        <CardTitle title="The evidence" note="Latest value reported since 2012, with its year. Nothing is estimated or filled in." />
        <div className="grid gap-4 md:grid-cols-3">
          <Evidence title="Score inputs, challenge dataset" rows={[
            ["Out of school, primary and secondary age", c.ind.oos_rate_pct, "%", c.ind.oos_count ? people(c.ind.oos_count.v) : undefined],
            ["Learning-adjusted years of school", c.ind.lays, " yrs"],
            ["Secondary net enrolment", c.ind.ner_secondary, "%"],
            ["Gender gap, girls minus boys", c.ind.gender_gap_pp, " pts", c.ind.gender_gap_pp?.basis ?? undefined],
            ["Adults with no formal education", c.ind.adult_no_formal_edu_pct, "%"],
          ]} />
          <Evidence title="Latest signals, World Bank" rows={[
            ["Lower-secondary completion", c.ind.lowsec_completion_pct, "%"],
            ["Learning poverty", c.ind.learning_poverty_pct, "%"],
            ["Public education spending, % of GDP", c.ind.edu_spend_gdp_pct, "%"],
            ["Pupils per teacher, primary", c.ind.pupil_teacher_ratio_primary, "ratio"],
            ["GDP per capita", c.ind.gdp_per_capita_usd, "$"],
          ]} />
          <Evidence title="AI-era workforce readiness" rows={[
            ["AI Preparedness Index, IMF (0 to 1)", c.ind.aipi, ""],
            ["Human capital and labour policy, IMF", c.ind.aipi_human, "", "out of 0.25"],
            ["Digital infrastructure, IMF", c.ind.aipi_digital, "", "out of 0.25"],
            ["Youth not in education, employment or training", c.ind.youth_neet_pct, "%"],
            ["Individuals using the internet", c.ind.internet_users_pct, "%"],
          ]} />
        </div>
      </Card>

      {c.sdg12?.waste_share_pct !== null && c.sdg12?.waste_share_pct !== undefined && (
        <Card className="enter">
          <CardTitle title="SDG 12 lens: school time that does not turn into learning"
            note="Expected years of school minus learning-adjusted years (World Bank Human Capital Index, 2020), scaled by enrolled pupils.">
            <Link href="/app/sdg12" className="press inline-flex items-center gap-1.5 rounded-full bg-canvas px-4 py-2 text-[13px] font-medium hover:bg-forest-tint">All countries <ArrowUpRight size={14} /></Link>
          </CardTitle>
          <div className="grid gap-4 sm:grid-cols-4">
            <div className="tile bg-peach p-4"><div className="num text-[26px] leading-none">{c.sdg12.waste_share_pct.toFixed(0)}%</div><p className="mt-1.5 text-[12.5px] text-ink/70">of expected school time lost ({c.sdg12.waste_years?.toFixed(1)} of {c.ind.expected_years_school?.v.toFixed(1)} years)</p></div>
            <div className="tile bg-canvas p-4"><div className="num text-[26px] leading-none">{c.sdg12.pupil_years_lost_m !== null ? `${c.sdg12.pupil_years_lost_m.toFixed(1)}M` : "n/a"}</div><p className="mt-1.5 text-[12.5px] text-ink/70">pupil-years a year without learning</p></div>
            <div className="tile bg-canvas p-4"><div className="num text-[26px] leading-none">{c.sdg12.budget_pressure !== null ? c.sdg12.budget_pressure.toFixed(0) : "n/a"}</div><p className="mt-1.5 text-[12.5px] text-ink/70">budget pressure (100 = 2% of GDP or less)</p></div>
            <div className="tile bg-forest-tint p-4"><div className="num text-[26px] leading-none">{c.sdg12.sdg12_rank ? `#${c.sdg12.sdg12_rank}` : "n/a"}</div><p className="mt-1.5 text-[12.5px] text-ink/70">SDG 12 priority, of 168 countries</p></div>
          </div>
        </Card>
      )}

      <div className="grid gap-6 lg:grid-cols-12">
        <Card className="lg:col-span-5">
          <CardTitle title="Girls and boys" note="Latest year per measure." />
          {gender.length ? <PairBars rows={gender} /> : <p className="text-[13.5px] text-muted">No figures by sex are available.</p>}
        </Card>
        <Card className="enter lg:col-span-7">
          <CardTitle title="Over time">
            {!!measures.length && (
              <select value={measures.includes(measure) ? measure : measures[0]} onChange={(e) => setMeasure(e.target.value)} aria-label="Measure"
                className="rounded-full border-0 bg-canvas px-3.5 py-1.5 text-[13px]">
                {measures.map((k) => <option key={k} value={k}>{TRENDS[k].label}</option>)}
              </select>
            )}
          </CardTitle>
          {ts === null ? <div className="h-[240px] animate-pulse rounded-2xl bg-canvas" /> : measures.length ? (
            <TrendChart unit={TRENDS[measures.includes(measure) ? measure : measures[0]].unit}
              series={[{ name: c.name, color: "#12302a", points: ts[measures.includes(measure) ? measure : measures[0]] }]} />
          ) : <p className="text-[13.5px] text-muted">No time series available.</p>}
        </Card>
      </div>

      <section>
        <h2 className="mb-4 px-1 text-[22px] font-semibold tracking-[-0.03em]">What to do first</h2>
        <div className="grid gap-4 md:grid-cols-2">
          {actions.map((a) => (
            <article key={a.title} className="card enter p-6">
              <p className="text-[12px] text-faint">{a.category}, {a.sdg}</p>
              <h3 className="mt-1 text-[16px] font-semibold tracking-[-0.01em]">{a.title}</h3>
              <p className="mt-2 text-[13.5px] leading-relaxed text-ink/80">{a.action}</p>
              <p className="mt-3 rounded-xl bg-canvas px-3 py-2 text-[12.5px] text-muted">Evidence: {a.evidence}</p>
            </article>
          ))}
        </div>
        {!!gaps.length && <p className="mt-4 px-1 text-[13px] text-muted">Data gaps: {gaps.map((g) => g.title.replace("No recent data: ", "")).join("; ")}. Edustain reports a gap rather than assuming a problem.</p>}
      </section>

      {!!peers.length && (
        <Card>
          <CardTitle title="Countries with a similar profile"
            note="Nearest neighbours on the four score components. Those that raised secondary enrolment fastest are worth learning from.">
            <Link href={`/app/compare?c=${[iso, ...peers.slice(0, 3).map((p) => p.iso3)].join(",")}`} className="press inline-flex items-center gap-1.5 rounded-full bg-forest px-4 py-2 text-[13px] font-medium text-white hover:bg-forest-2">Compare side by side <ArrowUpRight size={14} /></Link>
          </CardTitle>
          {learnFrom?.s && (
            <p className="mb-4 rounded-2xl bg-mint px-4 py-3 text-[14px]">Learn from <b>{learnFrom.s.name}</b>: a similar starting profile, and secondary enrolment rose <span className="num">{learnFrom.nerChange?.toFixed(1)}</span> points over {learnFrom.span}.</p>
          )}
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
            {peers.map((p) => p.s && (
              <Link key={p.iso3} href={`/app/country/${p.iso3}`} className="tile lift group bg-canvas/70 p-4 hover:bg-canvas">
                <div className="flex items-start justify-between gap-2"><span className="text-[14px] font-medium">{p.s.name}</span><ArrowUpRight size={15} className="text-faint group-hover:text-ink" /></div>
                <div className="num mt-2 text-[22px]">{p.s.score?.toFixed(1)}</div>
                <div className="mt-1 text-[12px] text-muted">{p.nerChange !== null ? `${p.nerChange > 0 ? "+" : ""}${p.nerChange.toFixed(1)} pts enrolment, ${p.span}` : "No enrolment trend"}</div>
              </Link>
            ))}
          </div>
        </Card>
      )}

      <section id="brief" className="card scroll-mt-8 overflow-hidden">
        <div className="grid gap-0 lg:grid-cols-12">
          <div className="bg-forest p-7 text-white lg:col-span-5">
            <h2 className="text-[24px] font-semibold tracking-[-0.03em]">Country brief</h2>
            <p className="mt-2 text-[14px] leading-relaxed text-white/75">A one-page Markdown brief with every figure, year and source, ready to paste into a memo. Add a short AI-written summary that uses only these figures.</p>
            <div className="mt-6 flex flex-wrap gap-2">
              <button type="button" onClick={download} className="inline-flex items-center gap-2 rounded-full bg-coral px-5 py-2.5 text-[14px] font-medium text-white hover:brightness-105">
                <DownloadSimple size={17} /> Download brief
              </button>
              <button type="button" onClick={writeSummary} disabled={busy} className="inline-flex items-center gap-2 rounded-full bg-white/10 px-5 py-2.5 text-[14px] font-medium hover:bg-white/20 disabled:opacity-60">
                <Sparkle size={17} /> {busy ? "Writing summary" : summary ? "Rewrite summary" : "Write AI summary"}
              </button>
            </div>
            {status && <p className="mt-4 text-[12.5px] text-white/65" aria-live="polite">{status}</p>}
          </div>
          <div className="p-7 lg:col-span-7">
            {busy ? (
              <div className="space-y-3" aria-busy="true">{[92, 100, 84, 96, 70].map((w, i) => <div key={i} className="h-3.5 animate-pulse rounded-full bg-canvas" style={{ width: `${w}%` }} />)}</div>
            ) : summary ? (
              <div className="space-y-3 text-[14.5px] leading-relaxed text-ink/85">{summary.split(/\n\s*\n/).map((p, i) => <p key={i}>{p}</p>)}</div>
            ) : (
              <div className="text-[14px] text-muted">
                <p className="font-medium text-ink">The brief includes</p>
                <ul className="mt-2 space-y-1.5">
                  <li>Score, tier, rank and rank range</li><li>{facts.indicators.length} indicators with year and source</li>
                  <li>{facts.recommendations.length} recommended actions with evidence</li><li>Similar countries and data gaps</li>
                </ul>
              </div>
            )}
          </div>
        </div>
      </section>
      <Source>Sources: 10alytics Education Track data (UNESCO UIS, World Bank HCI, Wittgenstein Centre via Our World in Data); World Bank WDI; IMF AI Preparedness Index (2024).</Source>
    </div>
  );
}


const LEVERS: { key: keyof Scenario; label: string; unit: string; step: number; max: (c: Scored) => number; needs: string; probe: number; probeLabel: string }[] = [
  { key: "oos", label: "Cut the out-of-school rate by", unit: " pts", step: 1, max: (c) => Math.floor(c.ind.oos_rate_pct?.v ?? 0), needs: "oos_rate_pct", probe: 10, probeLabel: "10 points fewer out of school" },
  { key: "lays", label: "Add learning-adjusted years", unit: " yrs", step: 0.1, max: (c) => Math.round(Math.max(0, Math.min(4, 14 - (c.ind.lays?.v ?? 14))) * 10) / 10, needs: "lays", probe: 1, probeLabel: "1 more year of effective learning" },
  { key: "gapClose", label: "Close the gender gap by", unit: "%", step: 0.05, max: () => 1, needs: "gender_gap_pp", probe: 0.5, probeLabel: "Half the gender gap closed" },
  { key: "ner", label: "Raise secondary enrolment by", unit: " pts", step: 1, max: (c) => Math.floor(100 - (c.ind.ner_secondary?.v ?? 100)), needs: "ner_secondary", probe: 10, probeLabel: "10 points more secondary enrolment" },
];

function ScenarioCard({ c }: { c: Scored }) {
  const { scored, weights } = useEngine();
  const [s, setS] = useState<Scenario>(NO_CHANGE);
  const out = scenarioOutcome(scored, c, s, weights);
  const changed = JSON.stringify(s) !== JSON.stringify(NO_CHANGE);
  const levers = LEVERS.filter((l) => c.ind[l.needs] && l.max(c) > 0);
  const ranking = levers.map((l) => {
    const probe = { ...NO_CHANGE, [l.key]: Math.min(l.probe, l.max(c)) };
    return { l, drop: (c.score ?? 0) - (scenarioOutcome(scored, c, probe, weights).score ?? 0) };
  }).sort((a, b) => b.drop - a.drop);
  const best = ranking[0];
  const show = (l: (typeof LEVERS)[number], v: number) =>
    l.key === "gapClose" ? `${Math.round(v * 100)}%` : `${l.key === "lays" ? v.toFixed(1) : v}${l.unit}`;
  const moved = out.rank && c.rank ? out.rank - c.rank : 0;
  return (
    <section className="card enter overflow-hidden" style={{ "--i": 2 } as React.CSSProperties} aria-labelledby="whatif">
      <div className="grid lg:grid-cols-12">
        <div className="p-7 lg:col-span-7">
          <h2 id="whatif" className="text-[19px] font-semibold tracking-[-0.025em]">What would change the ranking?</h2>
          <p className="mt-1 max-w-[60ch] text-[13.5px] leading-relaxed text-muted">Move a lever to test an improvement. The score is recomputed with the same method and weights, and every other country stays as reported.</p>
          <div className="mt-6 space-y-6">
            {levers.map((l) => (
              <label key={l.key} className="block">
                <span className="mb-2 flex items-center justify-between text-[13.5px]"><span>{l.label}</span><span className="num text-muted">{show(l, s[l.key])}</span></span>
                <input type="range" className="weight w-full" min={0} max={l.max(c)} step={l.step} value={s[l.key]}
                  onChange={(e) => setS((x) => ({ ...x, [l.key]: Number(e.target.value) }))} aria-label={l.label} />
              </label>
            ))}
          </div>
          {!levers.length && <p className="mt-4 text-[13.5px] text-muted">No score inputs have data, so there is nothing to simulate.</p>}
          <button type="button" onClick={() => setS(NO_CHANGE)} disabled={!changed}
            className="press mt-6 rounded-full border border-rule px-4 py-2 text-[13px] font-medium enabled:hover:bg-canvas disabled:opacity-40">Reset levers</button>
        </div>
        <div className="flex flex-col justify-between gap-6 bg-forest-tint/60 p-7 lg:col-span-5">
          <div aria-live="polite">
            <p className="text-[13px] text-muted">{changed ? "With these changes" : "Today"}</p>
            <div className="mt-2 flex items-end gap-3">
              <AnimatedNumber value={out.score} className="text-[56px] font-medium leading-none tracking-[-0.04em]" />
              <span className="pb-1.5 text-[15px] text-faint">/ 100</span>
            </div>
            <div className="mt-3 flex flex-wrap items-center gap-2 text-[13.5px]">
              <TierPill tier={out.tier} />
              <span>Rank <b className="num">{out.rank ?? "n/a"}</b>{changed && c.rank ? <span className="text-muted"> (now {c.rank})</span> : null}</span>
            </div>
            {changed && c.score !== null && out.score !== null && (
              <p className="mt-4 text-[14px] leading-relaxed">
                The score falls by <b className="num">{(c.score - out.score).toFixed(1)}</b> points
                {moved > 0 ? <>, and {c.name} would move {moved} {moved === 1 ? "place" : "places"} down the priority list</> : <>, though {c.name} would keep its rank</>}.
              </p>
            )}
          </div>
          {best && best.drop > 0 && (
            <div className="rounded-2xl bg-surface p-4">
              <p className="text-[12.5px] text-muted">Score change for a comparable push on each lever</p>
              <ul className="mt-2 space-y-1.5">
                {ranking.map(({ l, drop }, i) => (
                  <li key={l.key} className="flex items-center justify-between gap-3 text-[13px]">
                    <span className={i === 0 ? "font-medium" : "text-ink/75"}>{l.probeLabel}</span>
                    <span className="num shrink-0">{drop > 0.05 ? `-${drop.toFixed(1)}` : <span className="text-faint">no change yet</span>}</span>
                  </li>
                ))}
              </ul>
              {ranking.some((r) => r.drop <= 0.05) && (
                <p className="mt-3 text-[11.5px] leading-relaxed text-faint">&ldquo;No change yet&rdquo; means {c.name} is still beyond the most extreme 5% of countries on that measure after this push, where the score is capped. A bigger improvement is needed before it registers.</p>
              )}
            </div>
          )}
        </div>
      </div>
    </section>
  );
}
