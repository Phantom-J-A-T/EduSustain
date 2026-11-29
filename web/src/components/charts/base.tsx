"use client";

import { useEffect, useRef, useState, type ReactNode } from "react";

/** Width of a container, kept in sync with ResizeObserver so SVG charts stay crisp at any size. */
export function useWidth<T extends HTMLElement>(initial = 640) {
  const ref = useRef<T | null>(null);
  const [w, setW] = useState(initial);
  useEffect(() => {
    if (!ref.current) return;
    const ro = new ResizeObserver(([e]) => setW(Math.max(240, Math.floor(e.contentRect.width))));
    ro.observe(ref.current);
    return () => ro.disconnect();
  }, []);
  return [ref, w] as const;
}

export interface Tip { x: number; y: number; content: ReactNode }

export function Tooltip({ tip }: { tip: Tip | null }) {
  if (!tip) return null;
  return (
    <div role="tooltip" className="pointer-events-none absolute z-20 min-w-[150px] max-w-[260px] rounded-2xl bg-forest px-3.5 py-2.5 text-[12.5px] leading-snug text-white shadow-lg"
      style={{ left: tip.x, top: tip.y, transform: "translate(-50%, calc(-100% - 12px))" }}>
      {tip.content}
    </div>
  );
}

export const AXIS = { fontSize: 11, fill: "#8a938d", fontFamily: "var(--font-geist-mono)" } as const;
export const GRID = "#e3e8e2";
