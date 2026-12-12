// Download PDFs for all RLE reports via the API (Bearer userId auth).
import { PrismaClient } from "@prisma/client";
const db = new PrismaClient();
const ADMIN = process.argv[2];
const OUT = "/tmp/rle";
try {
  const reports = await db.pipelineInspection.findMany({
    where: { reportType: "RLE" },
    select: { id: true, reportNumber: true },
  });
  for (const r of reports) {
    const res = await fetch(`http://localhost:3000/api/pipeline-inspections/${r.id}/pdf`, {
      headers: { Authorization: `Bearer ${ADMIN}` },
    });
    const buf = Buffer.from(await res.arrayBuffer());
    const safe = String(r.reportNumber).replace(/[^A-Za-z0-9._-]/g, "_");
    const file = `${OUT}/before-${safe}.pdf`;
    (await import("fs")).writeFileSync(file, buf);
    console.log(r.reportNumber, "->", file, buf.length, "bytes");
  }
} finally {
  await db.$disconnect();
}
