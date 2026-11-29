import type { CSSProperties, ReactNode } from "react";
import type { Key, Tier } from "@/lib/engine";

export const COMP_COLOR: Record<Key, string> = { E: "#008f8c", L: "#ee5d36", G: "#7059dd", A: "#c28a00" };
export const COMP_TEXT: Record<Key, string> = { E: "#006b69", L: "#b23a17", G: "#5640c4", A: "#7d5900" };
export const COMP_TINT: Record<Key, string> = { E: "#d6eeec", L: "#fde4da", G: "#e5e1fa", A: "#f5eac4" };
/** Sequential "ember" ramp for need intensity (light = low need). */
export const EMBER = ["#f6e9e2", "#f3d2c3", "#eeb299", "#e78d6c", "#d9653f", "#b9451f", "#862e13"];

const TIER_STYLE: Record<Tier, { bg: string; fg: string }> = {
  Critical: { bg: "#f9d2c4", fg: "#7e2510" },
  High: { bg: "#fde4d6", fg: "#93380f" },
  Moderate: { bg: "#f5eac4", fg: "#5f4700" },
  Low: { bg: "#d9eee3", fg: "#1d4a3f" },
  "Insufficient data": { bg: "#e7eae6", fg: "#59625d" },
};

export function TierPill({ tier, className = "" }: { tier: Tier; className?: string }) {
  const s = TIER_STYLE[tier];
  return (
    <span className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-[12.5px] font-medium ${className}`}
      style={{ background: s.bg, color: s.fg }}>{tier}</span>
  );
}

export function Mark({ size = 28, inverse = false }: { size?: number; inverse?: boolean }) {
  const ink = inverse ? "#fdfefc" : "#12302a";
  const top = inverse ? "#ff8a66" : "#ee5d36";
  return (
    <svg width={size} height={size} viewBox="0 0 48 48" aria-hidden="true">
      <rect x="9" y="8" width="5" height="32" rx="1.5" fill={ink} />
      <rect x="16" y="8" width="25" height="8" rx="2" fill={top} />
      <rect x="16" y="20" width="19.5" height="8" rx="2" fill={ink} />
      <rect x="16" y="32" width="15" height="8" rx="2" fill={ink} />
    </svg>
  );
}

export function Wordmark({ className = "" }: { className?: string }) {
  return (
    <span className={`inline-flex items-center gap-2 ${className}`}>
      <Mark size={28} />
      <span className="text-[19px] font-semibold tracking-[-0.03em] text-forest">Edustain</span>
    </span>
  );
}

export function Card({ children, className = "", style }: { children: ReactNode; className?: string; style?: CSSProperties }) {
  return <section className={`card min-w-0 p-6 md:p-7 ${className}`} style={style}>{children}</section>;
}

export function CardTitle({ title, note, children }: { title: string; note?: string; children?: ReactNode }) {
  return (
    <div className="mb-4 flex flex-wrap items-start justify-between gap-3">
      <div>
        <h2 className="text-[19px] font-semibold tracking-[-0.025em] text-ink">{title}</h2>
        {note && <p className="mt-1 max-w-[70ch] text-[13.5px] leading-relaxed text-muted">{note}</p>}
      </div>
      {children}
    </div>
  );
}

export function Source({ children }: { children: ReactNode }) {
  return <p className="mt-3 text-[12px] leading-relaxed text-faint">{children}</p>;
}

export function Stat({ value, label, tint, className = "" }: { value: string; label: string; tint: string; className?: string }) {
  return (
    <div className={`tile p-5 ${className}`} style={{ background: tint }}>
      <div className="num text-[30px] font-medium leading-none text-ink">{value}</div>
      <div className="mt-2 text-[13px] leading-snug text-ink/70">{label}</div>
    </div>
  );
}

export function ComponentWord({ k, children }: { k: Key; children: ReactNode }) {
  return <span className="font-medium" style={{ color: COMP_TEXT[k] }}>{children}</span>;
}
