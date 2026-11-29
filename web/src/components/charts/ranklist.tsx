"use client";

import { LayoutGroup, motion, useReducedMotion } from "motion/react";
import { KEYS, LONG_LABEL, type Scored } from "@/lib/engine";
import { COMP_COLOR } from "@/components/ui";

/** Ranked rows with stacked component bars. When the weights change, rows slide to their new rank (spatial
 *  consistency: the reader sees which countries moved) and each bar rescales from the left. Moving on screen uses
 *  ease-in-out at 300ms; reduced motion turns the reordering off and keeps the instant result. */
export function RankList({ rows, onPick }: { rows: Scored[]; onPick?: (iso: string) => void }) {
  const reduce = useReducedMotion();
  return (
    <LayoutGroup>
      <ol className="space-y-1">
        {rows.map((c, i) => (
          <motion.li key={c.iso3} layout={reduce ? false : "position"}
            transition={{ layout: { duration: 0.3, ease: [0.77, 0, 0.175, 1] } }}>
            <button type="button" onClick={() => onPick?.(c.iso3)}
              aria-label={`${c.name}, rank ${i + 1}, score ${c.score?.toFixed(1)}`}
              className="press grid w-full grid-cols-[24px_minmax(92px,170px)_1fr_42px] items-center gap-3 rounded-xl px-2 py-1.5 text-left hover:bg-canvas/70">
              <span className="num text-[12px] text-faint">{i + 1}</span>
              <span className="truncate text-[13.5px] text-ink">{c.name}</span>
              <span className="relative block h-4">
                <span className="bar-fill absolute inset-0 flex gap-[2px] overflow-hidden rounded-[4px]" style={{ transform: `scaleX(${(c.score ?? 0) / 100})` }}>
                  {KEYS.map((k) => (c.contrib[k] ?? 0) > 0 && (
                    <span key={k} title={`${LONG_LABEL[k]}: ${(c.contrib[k] ?? 0).toFixed(1)} points`} className="h-full"
                      style={{ flexGrow: c.contrib[k] ?? 0, flexBasis: 0, background: COMP_COLOR[k] }} />
                  ))}
                </span>
              </span>
              <span className="num text-right text-[13px]">{c.score?.toFixed(1)}</span>
            </button>
          </motion.li>
        ))}
      </ol>
    </LayoutGroup>
  );
}
