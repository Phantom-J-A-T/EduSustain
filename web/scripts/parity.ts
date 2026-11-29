/** Parity check: the browser engine must reproduce the Python engine's scores at default weights.
 *  Run:  npx tsx scripts/parity.ts */
import { COUNTRIES, DEFAULT_WEIGHTS, aiLens, allocate, robustness, scoreAll } from "../src/lib/engine";

const scored = scoreAll(DEFAULT_WEIGHTS);
let worst = 0, mismatched = 0;
for (const c of scored) {
  if ((c.score === null) !== (c.refScore === null)) mismatched++;
  if (c.score !== null && c.refScore !== null) worst = Math.max(worst, Math.abs(c.score - c.refScore));
}
const r = robustness(scored, DEFAULT_WEIGHTS);
const tcd = r.get("TCD");
const lens = aiLens(scored);
const alloc = allocate(scored, 100, 10, "need_x_scale", 0.25);
const total = alloc.reduce((s, a) => s + a.amount, 0);
console.log(`countries ${COUNTRIES.length}, scored ${scored.filter((c) => c.score !== null).length}`);
console.log(`max |web - python| score diff ${worst.toFixed(3)}, scored/unscored mismatches ${mismatched}`);
console.log(`Chad top-10 share ${tcd?.topShare}, double deficit ${lens.rows.filter((x) => x.quadrant === "Double deficit").length}`);
console.log(`allocation total ${total.toFixed(2)} (max share ${Math.max(...alloc.map((a) => a.share))}%)`);
if (worst > 0.11 || mismatched > 0 || Math.abs(total - 100) > 0.05) { console.error("PARITY FAILED"); process.exit(1); }
console.log("PARITY OK");
