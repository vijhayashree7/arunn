// Smoke test for the UT (GOV) Word generator: lists UT (GOV) reports,
// generates a real .docx for the first one (both variants if present), and
// reports size / correction warnings. Run: bun run scripts/ut-gov-word-smoke.ts
import { PrismaClient } from "@prisma/client";

const prisma = new PrismaClient();

async function main(): Promise<void> {
  const reports = await prisma.utGovReport.findMany({
    select: { id: true, reportNumber: true, reportType: true, status: true },
    take: 5,
    orderBy: { updatedAt: "desc" },
  });
  console.log("UT (GOV) reports in DB:", JSON.stringify(reports));
  const { generateUtGovReportWord } = await import("../src/lib/word/ut-gov-report");
  if (reports.length === 0) {
    console.log("No UT (GOV) reports available — generator import-only smoke test.");
    return;
  }
  for (const target of reports.slice(0, 2)) {
    const started = Date.now();
    const buf = await generateUtGovReportWord(target.id);
    console.log(`Generated ${buf.length} bytes in ${Date.now() - started} ms for ${target.reportNumber} (${target.reportType})`);
    // basic docx sanity: a valid zip starts with PK
    console.log("zip magic ok:", buf[0] === 0x50 && buf[1] === 0x4b);
    const out = `/tmp/ut-gov-smoke/${target.reportType}-${target.id}.docx`;
    await import("fs").then((fs) => {
      fs.mkdirSync("/tmp/ut-gov-smoke", { recursive: true });
      fs.writeFileSync(out, buf);
    });
    console.log("saved:", out);
  }
}

main()
  .then(() => prisma.$disconnect())
  .catch((e) => {
    console.error("SMOKE FAILED:", e instanceof Error ? e.message : e);
    process.exitCode = 1;
    void prisma.$disconnect();
  });
