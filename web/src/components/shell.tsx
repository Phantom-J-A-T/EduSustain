"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { AnimatePresence, motion } from "motion/react";
import {
  ArrowCounterClockwise, ArrowsLeftRight, BookOpenText, Coins, Cpu, FlagBanner, ListNumbers, PaperPlaneTilt, Recycle, SlidersHorizontal, SquaresFour, X,
} from "@phosphor-icons/react";
import { CountrySearch } from "@/components/search";
import { KEYS, LABEL, normalise } from "@/lib/engine";
import { useEngine } from "@/lib/store";
import { COMP_COLOR, Mark } from "@/components/ui";

const NAV = [
  { href: "/app", label: "Overview", icon: SquaresFour, exact: true },
  { href: "/app/rankings", label: "Rankings", icon: ListNumbers },
  { href: "/app/country", label: "Country", icon: FlagBanner },
  { href: "/app/compare", label: "Compare", icon: ArrowsLeftRight },
  { href: "/app/ai", label: "AI era", icon: Cpu },
  { href: "/app/sdg12", label: "SDG 12 lens", icon: Recycle },
  { href: "/app/resources", label: "Resources", icon: Coins },
  { href: "/app/method", label: "Method", icon: BookOpenText },
];

function RailButton({ label, active, children, onClick, href }: {
  label: string; active?: boolean; children: ReactNode; onClick?: () => void; href?: string }) {
  const cls = `press group relative grid h-10 w-10 place-items-center rounded-full md:h-11 md:w-11 ${
    active ? "text-forest" : "text-ink/80 hover:bg-canvas hover:text-ink"}`;
  const indicator = active ? (
    <motion.span layoutId="rail-active" aria-hidden className="absolute inset-0 -z-0 rounded-full bg-forest-tint"
      transition={{ duration: 0.22, ease: [0.23, 1, 0.32, 1] }} />
  ) : null;
  const body = <span className="relative z-10 grid place-items-center">{children}</span>;
  const tip = (
    <span className="pointer-events-none absolute left-[calc(100%+14px)] top-1/2 hidden -translate-y-1/2 whitespace-nowrap rounded-full bg-forest px-3 py-1.5 text-[12.5px] font-medium text-white opacity-0 shadow-md transition-opacity group-hover:opacity-100 group-focus-visible:opacity-100 md:block">
      {label}
    </span>
  );
  return href ? (
    <Link href={href} aria-label={label} aria-current={active ? "page" : undefined} className={cls}>{indicator}{body}{tip}</Link>
  ) : (
    <button type="button" aria-label={label} aria-pressed={active} onClick={onClick} className={cls}>{active && <span aria-hidden className="absolute inset-0 rounded-full bg-forest-tint" />}{body}{tip}</button>
  );
}

export function Rail({ onToggleWeights, weightsOpen }: { onToggleWeights: () => void; weightsOpen: boolean }) {
  const path = usePathname();
  const briefHref = path.startsWith("/app/country/") ? `${path}#brief` : "/app/country";
  return (
    <nav aria-label="Main" className="fixed z-40 max-md:inset-x-3 max-md:bottom-3 md:left-6 md:top-1/2 md:-translate-y-1/2">
      <div className="flex items-center gap-2 max-md:justify-between md:flex-col md:gap-3">
        <div className="flex w-full items-center justify-between gap-0.5 rounded-full bg-surface p-1.5 shadow-[var(--shadow-rail)] md:w-auto md:flex-col md:justify-start md:gap-1.5 md:p-2.5">
          <span className="max-md:hidden" data-weights-toggle><RailButton label="Adjust weights" active={weightsOpen} onClick={onToggleWeights}><SlidersHorizontal size={22} /></RailButton></span>
          <span className="hidden bg-rule md:block md:my-0.5 md:h-px md:w-6" aria-hidden />
          {NAV.map(({ href, label, icon: Icon, exact }) => {
            const active = exact ? path === href : path.startsWith(href);
            return (
              <RailButton key={href} href={href} label={label} active={active}>
                <Icon size={22} weight={active ? "fill" : "regular"} />
              </RailButton>
            );
          })}
        </div>
        <div className="hidden items-center gap-2 md:flex md:flex-col md:gap-3">
          <Link href={briefHref} aria-label="Country brief"
            className="group relative grid h-14 w-14 place-items-center rounded-full bg-surface text-ink shadow-[var(--shadow-rail)] transition-transform hover:-translate-y-0.5">
            <PaperPlaneTilt size={22} />
          </Link>
          <Link href="/" aria-label="Edustain home"
            className="grid h-14 w-14 place-items-center rounded-full bg-surface shadow-[var(--shadow-rail)] transition-transform hover:-translate-y-0.5">
            <span className="grid h-10 w-10 place-items-center rounded-full bg-forest"><Mark size={24} inverse /></span>
          </Link>
        </div>
      </div>
    </nav>
  );
}

export function WeightsPanel({ open, onClose }: { open: boolean; onClose: () => void }) {
  const { weights, setWeight, reset, isDefault } = useEngine();
  const n = normalise(weights);
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    const onDown = (e: PointerEvent) => {
      const t = e.target as HTMLElement;
      if (!ref.current?.contains(t) && !t.closest("[data-weights-toggle]")) onClose();
    };
    window.addEventListener("keydown", onKey);
    window.addEventListener("pointerdown", onDown);
    ref.current?.querySelector<HTMLInputElement>("input")?.focus();
    return () => { window.removeEventListener("keydown", onKey); window.removeEventListener("pointerdown", onDown); };
  }, [open, onClose]);
  return (
    <AnimatePresence>
      {open && (
        <motion.div ref={ref} role="dialog" aria-label="Score weights"
          initial={{ opacity: 0, x: -12, scale: 0.98 }} animate={{ opacity: 1, x: 0, scale: 1 }} exit={{ opacity: 0, x: -8 }}
          transition={{ type: "spring", stiffness: 380, damping: 32 }}
          className="card fixed z-50 w-[min(340px,calc(100vw-24px))] p-6 max-md:bottom-24 max-md:left-3 md:left-[104px] md:top-1/2 md:-translate-y-1/2">
          <div className="mb-1 flex items-center justify-between">
            <h2 className="text-[17px] font-semibold tracking-[-0.02em]">Score weights</h2>
            <button type="button" onClick={onClose} aria-label="Close weights" className="grid h-8 w-8 place-items-center rounded-full hover:bg-canvas"><X size={16} /></button>
          </div>
          <p className="mb-5 text-[13px] leading-relaxed text-muted">30 / 30 / 20 / 20 is a design assumption. Change it and every page updates, including the rank-stability test.</p>
          <div className="space-y-5">
            {KEYS.map((k) => (
              <label key={k} className="block">
                <span className="mb-2 flex items-center justify-between text-[13.5px]">
                  <span className="inline-flex items-center gap-2"><span className="h-2.5 w-2.5 rounded-[3px]" style={{ background: COMP_COLOR[k] }} />{LABEL[k]}</span>
                  <span className="num text-muted">{Math.round(n[k] * 100)}%</span>
                </span>
                <input type="range" className="weight w-full" min={0} max={100} step={5} value={Math.round(weights[k] * 100)}
                  onChange={(e) => setWeight(k, Number(e.target.value) / 100)} aria-label={`${LABEL[k]} weight`} />
              </label>
            ))}
          </div>
          <button type="button" onClick={reset} disabled={isDefault}
            className="mt-6 inline-flex items-center gap-2 rounded-full border border-rule px-4 py-2 text-[13px] font-medium enabled:hover:bg-canvas disabled:opacity-40">
            <ArrowCounterClockwise size={15} /> Reset to default
          </button>
        </motion.div>
      )}
    </AnimatePresence>
  );
}

export function AppFrame({ children }: { children: ReactNode }) {
  const [open, setOpen] = useState(false);
  const { valid, isDefault, weights, scored } = useEngine();
  useEffect(() => {
    const onOpen = () => setOpen(true);
    window.addEventListener("edustain:weights", onOpen);
    return () => window.removeEventListener("edustain:weights", onOpen);
  }, []);
  const n = normalise(weights);
  return (
    <>
      <Rail weightsOpen={open} onToggleWeights={() => setOpen((o) => !o)} />
      <WeightsPanel open={open} onClose={() => setOpen(false)} />
      <main className="mx-auto max-w-[1320px] px-4 pb-32 pt-6 md:pl-[128px] md:pr-8 md:pt-8">
        <div className="relative z-30 mb-6 flex flex-wrap items-center gap-3">
          <div className="min-w-0 flex-1 basis-[260px] md:max-w-[440px]"><CountrySearch scored={scored} /></div>
          <div className="ml-auto flex items-center gap-2">
            <button type="button" data-weights-toggle onClick={() => setOpen((o) => !o)} aria-expanded={open}
              className="press inline-flex items-center gap-2 rounded-full bg-surface px-4 py-2.5 text-[13.5px] font-medium shadow-[var(--shadow-float)] hover:bg-white">
              <SlidersHorizontal size={16} /> Weights{!isDefault && <span className="h-1.5 w-1.5 rounded-full bg-coral" aria-label="custom weights in use" />}
            </button>
            <Link href="/app/compare" className="press hidden items-center gap-2 rounded-full bg-forest px-4 py-2.5 text-[13.5px] font-medium text-white hover:bg-forest-2 sm:inline-flex">
              <ArrowsLeftRight size={16} /> Compare
            </Link>
          </div>
        </div>
        {!valid ? (
          <div className="card mb-6 p-5 text-[14px]">All four weights are 0, so no country can be scored. Open <b>Adjust weights</b> in the rail and set at least one above 0.</div>
        ) : !isDefault ? (
          <div className="mb-6 inline-flex flex-wrap items-center gap-x-3 gap-y-1 rounded-full bg-surface px-4 py-2 text-[12.5px] text-muted shadow-[var(--shadow-float)]">
            <span className="font-medium text-ink">Custom weights</span>
            {KEYS.map((k) => <span key={k}>{LABEL[k]} <span className="num">{Math.round(n[k] * 100)}%</span></span>)}
          </div>
        ) : null}
        {valid && children}
      </main>
    </>
  );
}
