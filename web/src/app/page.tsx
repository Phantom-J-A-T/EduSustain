import Link from "next/link";
import { ArrowRight, ArrowUpRight, CheckCircle, FileText, Recycle } from "@phosphor-icons/react/dist/ssr";
import { COUNTRIES, DEFAULT_WEIGHTS, aiLens, byIso, people, robustness, scoreAll } from "@/lib/engine";
import { buildFacts } from "@/lib/brief";
import { Mark, Wordmark } from "@/components/ui";
import { HeroLadder, LandingMap, MiniQuadrant, MiniRange, Reveal } from "@/components/landing";
import { CountrySearch } from "@/components/search";

const median = (xs: number[]) => { const a = [...xs].sort((x, y) => x - y); return a.length % 2 ? a[(a.length - 1) / 2] : (a[a.length / 2 - 1] + a[a.length / 2]) / 2; };

export default function Landing() {
  const scored = scoreAll(DEFAULT_WEIGHTS);
  const s = scored.filter((c) => c.score !== null).sort((a, b) => (b.score as number) - (a.score as number));
  const crit = s.filter((c) => c.tier === "Critical");
  const oos = crit.reduce((t, c) => t + (c.ind.oos_count?.v ?? 0), 0);
  const robust = robustness(scored, DEFAULT_WEIGHTS);
  const lens = aiLens(scored);
  const dd = lens.rows.filter((r) => r.quadrant === "Double deficit").length;
  const top = s[0];
  const stableTop = s.filter((c) => (robust.get(c.iso3)?.topShare ?? 0) >= 0.9).length;
  const laysCrit = median(crit.filter((c) => c.ind.lays).map((c) => c.ind.lays.v));
  const names = new Map(scored.map((c) => [c.iso3, c.name]));
  const learn = top.peers.filter((p) => (p.nerChange ?? 0) > 2).sort((a, b) => (b.nerChange ?? 0) - (a.nerChange ?? 0))[0];
  const facts = buildFacts(top, robust.get(top.iso3), lens.rows.find((r) => r.iso3 === top.iso3)?.quadrant ?? null, names);
  const rangeRows = s.slice(0, 8);
  const lensRows = COUNTRIES.filter((c) => c.sdg12?.pupil_years_lost_m !== null && c.sdg12?.pupil_years_lost_m !== undefined);
  const lostTotal = lensRows.reduce((t, c) => t + (c.sdg12.pupil_years_lost_m ?? 0), 0);
  const lossTop = [...lensRows].sort((a, b) => (b.sdg12.pupil_years_lost_m ?? 0) - (a.sdg12.pupil_years_lost_m ?? 0)).slice(0, 6);
  const lossMax = lossTop[0]?.sdg12.pupil_years_lost_m ?? 1;
  const sdgLead = [...lensRows].filter((c) => c.sdg12.sdg12_rank === 1)[0];

  return (
    <div className="relative overflow-x-clip">
      {/* nav */}
      <header className="sticky top-4 z-40 mx-auto mt-4 w-[min(1180px,calc(100%-24px))]">
        <nav aria-label="Primary" className="flex items-center justify-between rounded-full bg-surface/90 py-2 pl-5 pr-2 shadow-[var(--shadow-rail)] backdrop-blur">
          <Link href="/" aria-label="Edustain home"><Wordmark /></Link>
          <div className="hidden items-center gap-7 text-[14px] text-muted md:flex">
            <a href="#how" className="hover:text-ink">How it works</a>
            <a href="#ai" className="hover:text-ink">AI era</a>
            <a href="#sdg12" className="hover:text-ink">SDG 12</a>
            <a href="#data" className="hover:text-ink">Data</a>
          </div>
          <Link href="/app" className="inline-flex items-center gap-2 rounded-full bg-forest px-5 py-2.5 text-[14px] font-medium text-white transition-colors hover:bg-forest-2">
            Open the atlas <ArrowRight size={15} />
          </Link>
        </nav>
      </header>

      <main className="mx-auto w-[min(1180px,calc(100%-24px))]">
        {/* hero */}
        <section className="grid items-center gap-10 pb-16 pt-14 md:pt-20 lg:grid-cols-12 lg:gap-14">
          <Reveal className="relative z-30 lg:col-span-6">
            <h1 className="display text-[44px] text-ink sm:text-[60px] lg:text-[70px]">Know where education needs help first.</h1>
            <p className="mt-6 max-w-[46ch] text-[18px] leading-relaxed text-muted">
              Edustain ranks {s.length} countries by educational need, explains each score, and shows who risks falling behind in the AI era.
            </p>
            <div className="mt-8 flex flex-wrap items-center gap-3">
              <Link href="/app" className="press inline-flex items-center gap-2 rounded-full bg-forest px-6 py-3.5 text-[15px] font-medium text-white hover:bg-forest-2">
                Open the atlas <ArrowRight size={16} />
              </Link>
              <Link href={`/app/country/${top.iso3}`} className="press inline-flex items-center gap-2 rounded-full bg-surface px-6 py-3.5 text-[15px] font-medium text-ink shadow-[var(--shadow-float)]">
                Read the {top.name} brief
              </Link>
            </div>
            <div className="mt-6 max-w-[440px]">
              <p className="mb-2 text-[13px] text-muted">Or jump straight to a country</p>
              <CountrySearch size="lg" placeholder="Try Nigeria, Kenya or Pakistan" />
            </div>
          </Reveal>

          <Reveal delay={0.12} className="relative lg:col-span-6">
            <div className="card relative z-10 p-6 md:p-7 lg:pb-24 lg:pt-20">
              <div className="mb-4">
                <h2 className="text-[16px] font-semibold tracking-[-0.02em]">Highest priority</h2>
                <span className="text-[12px] text-faint">Vulnerability score out of 100</span>
              </div>
              <HeroLadder rows={s.slice(0, 6)} />
            </div>
            <div className="tile relative z-20 -mt-6 ml-auto w-[78%] bg-peach p-5 shadow-[var(--shadow-float)] sm:w-[62%] lg:absolute lg:-bottom-10 lg:-left-10 lg:ml-0 lg:mt-0 lg:w-[54%]">
              <div className="num text-[34px] font-medium leading-none">{(oos / 1e6).toFixed(1)}M</div>
              <p className="mt-2 text-[13px] leading-snug text-ink/70">children and youth out of school in the {crit.length} Critical-tier countries</p>
            </div>
            <div className="tile absolute -top-10 right-0 z-20 hidden w-[46%] bg-lilac p-5 shadow-[var(--shadow-float)] lg:block xl:-right-6">
              <div className="num text-[34px] font-medium leading-none">{dd}</div>
              <p className="mt-2 text-[13px] leading-snug text-ink/70">countries with struggling schools and low AI preparedness</p>
            </div>
          </Reveal>
        </section>

        {/* map */}
        <Reveal>
          <section className="card mt-10 p-6 md:p-9">
            <div className="mb-6 grid gap-4 md:grid-cols-12 md:items-end">
              <h2 className="display text-[30px] md:col-span-7 md:text-[40px]">{crit.length} countries are in critical educational need.</h2>
              <p className="text-[15px] leading-relaxed text-muted md:col-span-5">Children there gain a median of {laysCrit.toFixed(1)} years of effective learning. Select any country to see why it ranks where it does.</p>
            </div>
            <LandingMap scored={scored} />
          </section>
        </Reveal>

        {/* bento */}
        <section id="how" className="scroll-mt-28 pt-24">
          <Reveal><h2 className="display max-w-[18ch] text-[34px] md:text-[48px]">A ranking that explains itself and holds up.</h2></Reveal>
          <div className="mt-10 grid gap-5 lg:grid-cols-12">
            <Reveal className="lg:col-span-7">
              <article className="card h-full p-7">
                <h3 className="text-[20px] font-semibold tracking-[-0.025em]">Every rank is stress-tested</h3>
                <p className="mt-2 max-w-[56ch] text-[14.5px] leading-relaxed text-muted">We re-rank every country under 2,000 alternative weightings. {top.name} holds first place in every one, and {stableTop} countries stay in the top 10 in at least 90% of them. The band shows how far each rank can move.</p>
                <div className="mt-5"><MiniRange rows={rangeRows} robust={rangeRows.map((c) => [c.iso3, robust.get(c.iso3)!])} /></div>
              </article>
            </Reveal>
            <Reveal delay={0.08} className="lg:col-span-5">
              <article className="tile flex h-full flex-col bg-mint p-7">
                <h3 className="text-[20px] font-semibold tracking-[-0.025em]">Learn from countries like yours</h3>
                <p className="mt-2 text-[14.5px] leading-relaxed text-ink/75">Edustain finds the countries with the most similar profile, then shows which of them improved fastest.</p>
                <ul className="mt-6 space-y-2">
                  {top.peers.slice(0, 4).map((p) => (
                    <li key={p.iso3} className="flex items-center justify-between rounded-2xl bg-white/60 px-4 py-2.5 text-[13.5px]">
                      <span>{names.get(p.iso3)}</span>
                      <span className="num text-ink/70">{p.nerChange === null ? "no trend" : `${p.nerChange > 0 ? "+" : ""}${p.nerChange.toFixed(1)} pts`}</span>
                    </li>
                  ))}
                </ul>
                {learn && (
                  <p className="mt-auto pt-6 text-[20px] font-medium leading-snug tracking-[-0.02em]">
                    {names.get(learn.iso3)} started close to {top.name}, then raised secondary enrolment by <span className="num">{learn.nerChange?.toFixed(1)}</span> points.
                  </p>
                )}
              </article>
            </Reveal>
            <Reveal className="lg:col-span-5">
              <article className="tile flex h-full flex-col bg-forest p-7 text-white">
                <FileText size={28} />
                <h3 className="mt-4 text-[20px] font-semibold tracking-[-0.025em]">A brief in one click</h3>
                <p className="mt-2 text-[14.5px] leading-relaxed text-white/75">Download a one-page brief with every figure, year and source, plus an optional AI summary grounded only in those figures.</p>
                <div className="mt-6 rounded-2xl bg-surface p-5 text-ink shadow-lg">
                  <p className="text-[13px] font-semibold">{top.name}: education priority brief</p>
                  <p className="mt-1 text-[12px] text-muted">Score {top.score?.toFixed(1)} / 100, {top.tier} tier, rank {top.rank}. {facts.indicators.length} indicators with year and source.</p>
                  <ul className="mt-3 space-y-1.5 text-[12.5px]">
                    {facts.recommendations.slice(0, 3).map((r) => <li key={r.action} className="flex gap-2"><CheckCircle size={16} weight="fill" className="shrink-0 text-coral" />{r.action}</li>)}
                  </ul>
                </div>
                <Link href={`/app/country/${top.iso3}#brief`} className="mt-auto inline-flex items-center gap-1.5 pt-6 text-[14px] font-medium text-[#ff8a66] hover:underline">Open the {top.name} brief <ArrowUpRight size={15} /></Link>
              </article>
            </Reveal>
            <Reveal delay={0.08} className="lg:col-span-7">
              <article id="ai" className="card h-full scroll-mt-28 p-7">
                <h3 className="text-[20px] font-semibold tracking-[-0.025em]">The AI-era lens</h3>
                <p className="mt-2 max-w-[58ch] text-[14.5px] leading-relaxed text-muted">AI is changing what work asks of school leavers. Plotting need against the IMF AI Preparedness Index finds {dd} countries facing a double deficit, shaded below.</p>
                <div className="mt-4"><MiniQuadrant rows={lens.rows} cut={lens.cut} /></div>
              </article>
            </Reveal>
            <Reveal className="lg:col-span-12">
              <article id="sdg12" className="card grid scroll-mt-28 gap-8 p-7 md:grid-cols-12 md:p-9">
                <div className="md:col-span-5">
                  <span className="grid h-10 w-10 place-items-center rounded-full bg-coral-tint text-coral-ink"><Recycle size={20} /></span>
                  <h3 className="mt-4 text-[26px] font-semibold leading-tight tracking-[-0.03em]">{Math.round(lostTotal)} million pupil-years a year are spent in school without learning</h3>
                  <p className="mt-3 max-w-[52ch] text-[14.5px] leading-relaxed text-muted">
                    The SDG 12 lens measures wasted school time: expected years of school minus learning-adjusted years, times enrolled pupils. It shows where reusable textbooks, sustainability topics in core readers and open resources would reach the most learners.
                    {sdgLead && <> {sdgLead.name} ranks first: {Math.round(sdgLead.sdg12.waste_share_pct ?? 0)}% of school time lost across {people(sdgLead.sdg12.pupils_total)} pupils.</>}
                  </p>
                  <Link href="/app/sdg12" className="mt-5 inline-flex items-center gap-1.5 text-[14px] font-medium text-forest hover:underline">Open the SDG 12 lens <ArrowUpRight size={15} /></Link>
                </div>
                <div className="md:col-span-7 md:pt-2">
                  <p className="mb-3 text-[12.5px] text-faint">Millions of pupil-years a year that do not turn into learning</p>
                  <ul className="space-y-2.5">
                    {lossTop.map((c) => (
                      <li key={c.iso3} className="grid grid-cols-[minmax(84px,130px)_1fr_52px] items-center gap-3 text-[13.5px]">
                        <span className="truncate">{c.name}</span>
                        <span className="h-3 rounded-[4px] bg-canvas"><span className={`block h-full rounded-[4px] ${c.iso3 === sdgLead?.iso3 ? "bg-coral" : "bg-forest"}`} style={{ width: `${((c.sdg12.pupil_years_lost_m ?? 0) / lossMax) * 100}%` }} /></span>
                        <span className="num text-right text-[13px]">{c.sdg12.pupil_years_lost_m?.toFixed(0)}M</span>
                      </li>
                    ))}
                  </ul>
                </div>
              </article>
            </Reveal>
          </div>
        </section>

        {/* data */}
        <section id="data" className="scroll-mt-28 pt-24">
          <div className="grid gap-10 lg:grid-cols-12">
            <Reveal className="lg:col-span-5">
              <h2 className="display text-[34px] md:text-[44px]">Every number has a year and a source.</h2>
              <p className="mt-5 max-w-[44ch] text-[15.5px] leading-relaxed text-muted">The score uses only the 10alytics challenge dataset. Verified outside data adds recency and the AI lens, and is never mixed into the score. Gaps are reported, never filled in.</p>
              <div className="mt-8 grid grid-cols-2 gap-4">
                <div className="tile bg-surface p-5 shadow-[var(--shadow-float)]"><div className="num text-[30px]">19</div><p className="mt-1 text-[13px] text-muted">automated tests on the scoring engine and data</p></div>
                <div className="tile bg-surface p-5 shadow-[var(--shadow-float)]"><div className="num text-[30px]">0.1</div><p className="mt-1 text-[13px] text-muted">max score gap between the web app and the Python engine</p></div>
              </div>
            </Reveal>
            <Reveal delay={0.08} className="lg:col-span-7">
              <ul className="card divide-y divide-rule px-7 py-2">
                {[
                  ["Out-of-school children, learning-adjusted years, enrolment by sex, adult education", "10alytics challenge dataset (UNESCO UIS, World Bank HCI via Our World in Data)"],
                  ["School-age population, completion, learning poverty", "World Bank and UNESCO UIS"],
                  ["Education spending, pupils per teacher, GDP per capita", "World Bank WDI"],
                  ["Youth not in education or work, internet use", "World Bank (ILO, ITU)"],
                  ["AI Preparedness Index and four sub-indices", "IMF, Staff Discussion Note SDN/2024/001"],
                  ["Expected years of school, enrolled pupils (SDG 12 lens)", "World Bank HCI and UNESCO UIS"],
                ].map(([what, who]) => (
                  <li key={what} className="grid gap-1 py-4 md:grid-cols-[1.2fr_1fr] md:gap-6">
                    <span className="text-[14.5px] font-medium text-ink">{what}</span><span className="text-[13.5px] text-muted">{who}</span>
                  </li>
                ))}
              </ul>
            </Reveal>
          </div>
        </section>

        {/* closing */}
        <Reveal>
          <section className="mt-24 overflow-hidden rounded-[var(--radius-card)] bg-forest p-8 text-white md:p-14">
            <div className="grid items-end gap-8 md:grid-cols-12">
              <div className="md:col-span-8">
                <h2 className="display text-[34px] md:text-[52px]">Start with the country that needs it most.</h2>
                <p className="mt-4 max-w-[52ch] text-[16px] leading-relaxed text-white/75">{top.name} scores {top.score?.toFixed(1)} out of 100 and ranks first under every weighting we tested.</p>
              </div>
              <div className="flex flex-wrap gap-3 md:col-span-4 md:justify-end">
                <Link href="/app" className="inline-flex items-center gap-2 rounded-full bg-coral px-6 py-3.5 text-[15px] font-medium text-white hover:brightness-105">Open the atlas <ArrowRight size={16} /></Link>
              </div>
            </div>
          </section>
        </Reveal>
      </main>

      <footer className="mx-auto mt-16 flex w-[min(1180px,calc(100%-24px))] flex-wrap items-center justify-between gap-4 border-t border-rule py-8 text-[13px] text-muted">
        <span className="inline-flex items-center gap-2"><Mark size={22} /> Edustain, built for the 10alytics Hackathon, Education Track.</span>
        <span>Data: 10alytics, World Bank, IMF, UNESCO UIS, Our World in Data. Decision support, not a guaranteed outcome.</span>
      </footer>
      {byIso.size === 0 && null}
    </div>
  );
}
