// Probe loadEmbeddableImage in isolation: input vs prepared output.
import { loadEmbeddableImage, imageSize } from "@/lib/pdf/pipeline-report";
import { readdirSync, statSync } from "fs";
import { join } from "path";

const dir = process.argv[2];
if (!dir) { console.error("usage: bun scripts/pdfgen_image_probe.ts <dir>"); process.exit(1); }
const files = readdirSync(dir).slice(0, 6);
for (const f of files) {
  const p = join(dir, f);
  const st = statSync(p);
  const buf = await loadEmbeddableImage(p);
  const d0 = imageSize(await import("fs").then(m => m.readFileSync(p)), null as never);
  console.log(
    f.slice(0, 28).padEnd(28),
    "in:", st.size, "B", JSON.stringify(d0),
    "-> out:", buf?.length, "B", buf ? JSON.stringify(imageSize(buf, null as never)) : "null",
  );
}
console.log("rss:", (process.memoryUsage().rss / 1048576).toFixed(0), "MB");
