"use client";

import type { ReactNode } from "react";
import { motion, useReducedMotion } from "motion/react";

/** Page transition between atlas views (spatial consistency: new content arrives, the rail stays put).
 *  Occasional navigation, so a short ease-out entrance; reduced motion keeps the fade and drops the movement. */
export default function Template({ children }: { children: ReactNode }) {
  const reduce = useReducedMotion();
  return (
    <motion.div
      initial={reduce ? { opacity: 0 } : { opacity: 0, transform: "translateY(8px)" }}
      animate={reduce ? { opacity: 1 } : { opacity: 1, transform: "translateY(0px)" }}
      transition={{ duration: 0.24, ease: [0.23, 1, 0.32, 1] }}
    >
      {children}
    </motion.div>
  );
}
