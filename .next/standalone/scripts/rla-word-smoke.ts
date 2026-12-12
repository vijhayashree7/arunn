// Smoke test for the RLA Word generator: lists RLA reports, generates a
// real .docx for the first one, and reports size / correction warnings.
// Run from the project root: bun run scripts/rla-word-smoke.ts
import { PrismaClient } from "@prisma/client";

const prisma = new PrismaClient();

async function main(): Promise<void> {
  const reports = await prisma.rlaAssessment.findMany({
    select: { id: true, reportNumber: true, status: true },
    take: 3,
    orderBy: { updatedAt: "desc" },
  });
  console.log("RLA reports in DB:", JSON.stringify(reports));
  if (reports.length === 0) {
    console.log("No RLA reports available — module-init smoke test only.");
    return;
  }
  const { generateRlaReportWord } = await import("../src/lib/word/rla-report");
  const target = reports[0];
  const started = Date.now();
  const buf = await generateRlaReportWord(target.id);
  console.log(`Generated ${buf.length} bytes in ${Date.now() - started} ms for ${target.reportNumber}`);
  // basic docx sanity: a valid zip starts with PK
  console.log("zip magic ok:", buf[0] === 0x50 && buf[1] === 0x4b);
  // save for the soffice visual check
  const out = "/tmp/rla-smoke/word-export.docx";
  await import("fs").then((fs) => {
    fs.mkdirSync("/tmp/rla-smoke", { recursive: true });
    fs.writeFileSync(out, buf);
  });
  console.log("saved:", out);
}

main()
  .then(() => prisma.$disconnect())
  .catch((e) => {
    console.error("SMOKE FAILED:", e instanceof Error ? e.message : e);
    process.exitCode = 1;
    void prisma.$disconnect();
  });
