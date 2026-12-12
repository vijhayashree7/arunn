// Verify every pipe-size dropdown label renders as a clean Unicode
// fraction (no DN/OD, no slash fractions) — VESSEL_UTM display labels.
import { vutmFractionDisplay, vutmVSizeOptions, vutmHNpsOptions } from "../src/lib/vessel-ut-reference";

const bad: string[] = [];
const check = (labels: string[], source: string) => {
  for (const l of labels) {
    const d = vutmFractionDisplay(l);
    const ok = !/\d\s*\/\d/.test(d) && !/DN|OD|mm/.test(d);
    if (!ok) bad.push(`${source}: "${l}" -> "${d}"`);
  }
};

check(vutmHNpsOptions(), "HORIZONTAL NPS");
check(vutmVSizeOptions().map((o) => o.value), "VERTICAL inch");

const vLabels = vutmVSizeOptions().slice(0, 12).map((o) => `${o.value} -> ${vutmFractionDisplay(o.value)}`);
const hLabels = vutmHNpsOptions().slice(0, 12).map((n) => `${n} -> ${vutmFractionDisplay(n)}`);
console.log("VERTICAL (first 12):", vLabels.join(" | "));
console.log("HORIZONTAL (first 12):", hLabels.join(" | "));
console.log(bad.length === 0 ? "ALL LABELS CLEAN (no slash fractions, no DN/OD/mm)" : `FAILURES: ${bad.join(", ")}`);
