// Which report types carry text in the four descriptive fields?
import { PrismaClient } from "@prisma/client";
const db = new PrismaClient();
try {
  const rows = await db.pipelineInspection.findMany({
    select: { reportType: true, inspectionDescription: true, siteObservationSummary: true, results: true, conclusion: true },
  });
  const agg = {};
  for (const r of rows) {
    const t = agg[r.reportType] ??= { n: 0, desc: 0, sum: 0, res: 0, con: 0 };
    t.n++;
    if ((r.inspectionDescription ?? "").trim()) t.desc++;
    if ((r.siteObservationSummary ?? "").trim()) t.sum++;
    if ((r.results ?? "").trim()) t.res++;
    if ((r.conclusion ?? "").trim()) t.con++;
  }
  for (const [k, v] of Object.entries(agg)) console.log(k.padEnd(20), JSON.stringify(v));
  // RLE site-observation blob: resultConclusion / observationSummary
  const rles = await db.pipelineInspection.findMany({ where: { reportType: "RLE" }, select: { reportNumber: true, rleSiteObservation: true } });
  for (const r of rles) {
    let b = {};
    try { b = JSON.parse(r.rleSiteObservation ?? "{}"); } catch {}
    console.log("RLE", r.reportNumber, "resultConclusion:", String(b.resultConclusion ?? "").length, "obsSummary:", String(b.observationSummary ?? "").length);
  }
} finally {
  await db.$disconnect();
}
