// Smoke test — generate the Pipeline (Piping) Word export for one report of
// each available subtype from the local SQLite DB, then report byte sizes.
// Test artifacts only: output goes to /tmp/render (not a deliverable).
import { PrismaClient } from "@prisma/client";
import { generatePipelineReportWord } from "@/lib/word/pipeline-report";
import { writeFileSync, mkdirSync } from "fs";

const db = new PrismaClient();
const OUT = "/tmp/render/word-smoke";
mkdirSync(OUT, { recursive: true });

const CANDIDATES: Array<{ label: string; id: string }> = [
  { label: "RICH_THICKNESS", id: "cmx76f351002jrnmnqzyhw4ma" },
  { label: "RICH_DPT", id: "cmwubzal4003loodjd5n0a5pp" },
  { label: "RICH_MPT", id: "cmwullmmr005joobdc60llauq" },
  { label: "WS", id: "cmwojhnl6000tt3vavcrmex4t" },
  { label: "FALLBACK_VESSEL_UTM", id: "cmwnafd7s001fq9opgd8yylm1" },
];

(async () => {
  for (const c of CANDIDATES) {
    const row = await db.pipelineInspection.findUnique({ where: { id: c.id }, select: { reportNumber: true, reportType: true } });
    if (!row) { console.log(`${c.label}: report not found, skipped`); continue; }
    const started = Date.now();
    try {
      const buf = await generatePipelineReportWord(c.id);
      const file = `${OUT}/${c.label}.docx`;
      writeFileSync(file, buf);
      console.log(`${c.label} (${row.reportType} "${row.reportNumber}"): ${buf.length} bytes in ${Date.now() - started} ms -> ${file}`);
    } catch (e) {
      console.log(`${c.label}: FAILED after ${Date.now() - started} ms: ${(e as Error).message}`);
      console.log((e as Error).stack?.split("\n").slice(0, 6).join("\n") ?? "");
    }
  }
  await db.$disconnect();
})().catch((e) => { console.error(e); process.exit(1); });
