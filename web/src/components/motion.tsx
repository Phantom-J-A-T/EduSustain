"use client";

import { useEffect, useRef } from "react";
import { animate, useReducedMotion } from "motion/react";

/** A number that eases to its new value when it changes (state indication: weights or a what-if moved it).
 *  Writes textContent directly, so React does not re-render every frame. */
export function AnimatedNumber({ value, digits = 1, suffix = "", className = "" }: {
  value: number | null; digits?: number; suffix?: string; className?: string }) {
  const ref = useRef<HTMLSpanElement>(null);
  const prev = useRef<number | null>(value);
  const reduce = useReducedMotion();
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const fmt = (v: number) => `${v.toLocaleString("en-US", { minimumFractionDigits: digits, maximumFractionDigits: digits })}${suffix}`;
    if (value === null) { el.textContent = "No data"; prev.current = null; return; }
    const from = prev.current ?? value;
    prev.current = value;
    if (reduce || from === value) { el.textContent = fmt(value); return; }
    const controls = animate(from, value, { duration: 0.28, ease: [0.23, 1, 0.32, 1], onUpdate: (v) => { el.textContent = fmt(v); } });
    return () => controls.stop();
  }, [value, digits, suffix, reduce]);
  return <span ref={ref} className={`num ${className}`}>{value === null ? "No data" : value.toFixed(digits) + suffix}</span>;
}

/** Fire-and-forget bus so any page can open the weights panel that lives in the app frame. */
export const openWeights = () => window.dispatchEvent(new CustomEvent("edustain:weights"));
