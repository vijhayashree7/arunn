// Inspect RLE/RLA reports in the DB: counts, ids, key fields.
import { PrismaClient } from "@prisma/client";
const db = new PrismaClient();
try {
  const all = await db.pipelineInspection.findMany({
    select: { id: true, reportType: true, equipmentType: true, reportNumber: true, createdAt: true },
    orderBy: { createdAt: "asc" },
  });
  const byType = {};
  for (const r of all) byType[r.reportType] = (byType[r.reportType] ?? 0) + 1;
  console.log("TOTAL:", all.length);
  console.log("BY TYPE:", JSON.stringify(byType, null, 0));
  console.log("RLE reports:");
  for (const r of all.filter((x) => x.reportType === "RLE"))
    console.log(" ", r.id, "|", r.reportNumber, "|", r.clientName, "|", r.equipmentType);
} finally {
  await db.$disconnect();
}
