"use client";

import { useEffect, useId, useMemo, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { MagnifyingGlass } from "@phosphor-icons/react";
import { COUNTRIES, DEFAULT_WEIGHTS, scoreAll, type Scored } from "@/lib/engine";
import { TierPill } from "@/components/ui";

const fold = (s: string) => s.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
const DEFAULT_SCORED = scoreAll(DEFAULT_WEIGHTS);

/** Accessible country combobox. "/" focuses it from anywhere. The list opens instantly (it is used many times a
 *  session and from the keyboard, so it does not animate). */
export function CountrySearch({ scored = DEFAULT_SCORED, placeholder = "Search 217 countries", size = "md", hrefFor }: {
  scored?: Scored[]; placeholder?: string; size?: "md" | "lg"; hrefFor?: (iso: string) => string }) {
  const router = useRouter();
  const [q, setQ] = useState("");
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(0);
  const input = useRef<HTMLInputElement>(null);
  const listId = useId();
  const by = useMemo(() => new Map(scored.map((c) => [c.iso3, c])), [scored]);

  const results = useMemo(() => {
    const t = fold(q.trim());
    const base = t
      ? COUNTRIES.filter((c) => fold(c.name).includes(t) || c.iso3.toLowerCase() === t)
          .sort((a, b) => Number(!fold(a.name).startsWith(t)) - Number(!fold(b.name).startsWith(t)) || a.name.localeCompare(b.name))
      : [...scored].filter((c) => c.score !== null).sort((a, b) => (b.score as number) - (a.score as number));
    return base.slice(0, 8).map((c) => by.get(c.iso3) as Scored);
  }, [q, scored, by]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const tag = (e.target as HTMLElement)?.tagName;
      if (e.key === "/" && tag !== "INPUT" && tag !== "TEXTAREA" && tag !== "SELECT") { e.preventDefault(); input.current?.focus(); }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  const go = (iso: string) => { setOpen(false); setQ(""); input.current?.blur(); router.push(hrefFor ? hrefFor(iso) : `/app/country/${iso}`); };

  return (
    <div className="relative w-full">
      <label className={`flex items-center gap-2.5 rounded-full bg-surface shadow-[var(--shadow-float)] ring-1 ring-transparent focus-within:ring-forest/40 ${size === "lg" ? "px-5 py-3.5" : "px-4 py-2.5"}`}>
        <MagnifyingGlass size={size === "lg" ? 19 : 17} className="shrink-0 text-faint" aria-hidden />
        <input ref={input} value={q} placeholder={placeholder} role="combobox" aria-expanded={open} aria-controls={listId}
          aria-autocomplete="list" aria-activedescendant={open && results[active] ? `${listId}-${results[active].iso3}` : undefined}
          aria-label="Search for a country"
          onChange={(e) => { setQ(e.target.value); setOpen(true); setActive(0); }}
          onFocus={() => setOpen(true)} onBlur={() => setTimeout(() => setOpen(false), 120)}
          onKeyDown={(e) => {
            if (e.key === "ArrowDown") { e.preventDefault(); setOpen(true); setActive((a) => Math.min(a + 1, results.length - 1)); }
            else if (e.key === "ArrowUp") { e.preventDefault(); setActive((a) => Math.max(a - 1, 0)); }
            else if (e.key === "Enter" && results[active]) { e.preventDefault(); go(results[active].iso3); }
            else if (e.key === "Escape") { setOpen(false); input.current?.blur(); }
          }}
          className={`w-full bg-transparent outline-none placeholder:text-faint ${size === "lg" ? "text-[16px]" : "text-[14px]"}`} />
        <kbd className="hidden shrink-0 rounded-md border border-rule px-1.5 text-[11px] text-faint sm:inline">/</kbd>
      </label>
      {open && (
        <ul id={listId} role="listbox" className="card absolute left-0 right-0 top-[calc(100%+8px)] z-50 max-h-[360px] overflow-auto p-2">
          {!q.trim() && <li className="px-3 pb-1 pt-1.5 text-[11.5px] text-faint" aria-hidden>Highest priority</li>}
          {results.length ? results.map((c, i) => (
            <li key={c.iso3} id={`${listId}-${c.iso3}`} role="option" aria-selected={i === active}
              onMouseDown={(e) => { e.preventDefault(); go(c.iso3); }} onMouseEnter={() => setActive(i)}
              className={`flex cursor-pointer items-center justify-between gap-3 rounded-2xl px-3 py-2.5 ${i === active ? "bg-canvas" : ""}`}>
              <span className="min-w-0">
                <span className="block truncate text-[14px] font-medium text-ink">{c.name}</span>
                <span className="block truncate text-[12px] text-faint">{c.region}</span>
              </span>
              <span className="flex shrink-0 items-center gap-2">
                {c.score !== null && <span className="num text-[13px]">{c.score.toFixed(1)}</span>}
                <TierPill tier={c.tier} />
              </span>
            </li>
          )) : <li className="px-3 py-3 text-[13.5px] text-muted">No country matches &ldquo;{q}&rdquo;. Try its English name or ISO code.</li>}
        </ul>
      )}
    </div>
  );
}
