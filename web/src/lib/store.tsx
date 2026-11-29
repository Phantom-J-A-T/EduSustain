"use client";

import { createContext, useContext, useMemo, useSyncExternalStore, type ReactNode } from "react";
import { DEFAULT_WEIGHTS, KEYS, aiLens, normalise, robustness, scoreAll, type Robust, type Scored, type Weights } from "./engine";

/* Weights live in a tiny external store backed by localStorage, so they survive reloads and page switches
   without setState-in-effect, and the server render always uses the defaults. */
const STORAGE = "edustain.weights.v1";
const listeners = new Set<() => void>();
let current: Weights | null = null;

function read(): Weights {
  if (current) return current;
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE) ?? "null");
    current = saved && KEYS.every((k) => typeof saved[k] === "number") ? saved : DEFAULT_WEIGHTS;
  } catch { current = DEFAULT_WEIGHTS; }
  return current as Weights;
}
function write(w: Weights) {
  current = w;
  try { localStorage.setItem(STORAGE, JSON.stringify(w)); } catch { /* private mode */ }
  listeners.forEach((l) => l());
}
const subscribe = (l: () => void) => { listeners.add(l); return () => listeners.delete(l); };

interface Ctx {
  weights: Weights;
  setWeight: (k: keyof Weights, v: number) => void;
  reset: () => void;
  isDefault: boolean;
  valid: boolean;
  scored: Scored[];
  byIso: Map<string, Scored>;
  robust: Map<string, Robust>;
  lens: ReturnType<typeof aiLens>;
}

const EngineContext = createContext<Ctx | null>(null);

export function EngineProvider({ children }: { children: ReactNode }) {
  const weights = useSyncExternalStore(subscribe, read, () => DEFAULT_WEIGHTS);
  const value = useMemo<Ctx>(() => {
    const scored = scoreAll(weights);
    const n = normalise(weights);
    return {
      weights,
      setWeight: (k, v) => write({ ...read(), [k]: v }),
      reset: () => write(DEFAULT_WEIGHTS),
      isDefault: KEYS.every((k) => Math.abs(n[k] - DEFAULT_WEIGHTS[k]) < 1e-3),
      valid: KEYS.some((k) => weights[k] > 0),
      scored,
      byIso: new Map(scored.map((c) => [c.iso3, c])),
      robust: robustness(scored, weights),
      lens: aiLens(scored),
    };
  }, [weights]);
  return <EngineContext.Provider value={value}>{children}</EngineContext.Provider>;
}

export function useEngine(): Ctx {
  const ctx = useContext(EngineContext);
  if (!ctx) throw new Error("useEngine must be used inside EngineProvider");
  return ctx;
}
