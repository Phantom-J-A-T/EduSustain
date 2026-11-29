"use client";

import { useRouter } from "next/navigation";
import type { ReactNode } from "react";
import { motion, useReducedMotion } from "motion/react";
import type { Quadrant, Robust, Scored } from "@/lib/engine";
import { Ladder, QuadrantChart, RankRange, WorldMap } from "@/components/charts/charts";

export function Reveal({ children, delay = 0, className = "" }: { children: ReactNode; delay?: number; className?: string }) {
  const reduce = useReducedMotion();
  return (
    <motion.div className={className} initial={reduce ? false : { opacity: 0, y: 18 }} whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, amount: 0.25 }} transition={{ duration: 0.7, delay, ease: [0.16, 1, 0.3, 1] }}>
      {children}
    </motion.div>
  );
}

export function HeroLadder({ rows }: { rows: Scored[] }) {
  const router = useRouter();
  return <Ladder rows={rows} onPick={(iso) => router.push(`/app/country/${iso}`)} />;
}

export function LandingMap({ scored }: { scored: Scored[] }) {
  return <WorldMap scored={scored} height={460} />;
}

export function MiniRange({ rows, robust }: { rows: Scored[]; robust: [string, Robust][] }) {
  return <RankRange rows={rows} robust={new Map(robust)} />;
}

export function MiniQuadrant({ rows, cut }: { rows: (Scored & { quadrant: Quadrant })[]; cut: number }) {
  const router = useRouter();
  return <QuadrantChart rows={rows} cut={cut} onPick={(iso) => router.push(`/app/country/${iso}`)} />;
}
