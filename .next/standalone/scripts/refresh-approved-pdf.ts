// Refresh the persisted (frozen-at-approval) PDF of an Approved pipeline
// report IN PLACE with the current front-page design — no DB changes, no
// workflow changes: the file referenced by report.pdfPath is regenerated
// from the SAME saved report data with the exact overrides the approve
// route applies (status Approved / approvedAt / approver / revisionNumber).
//
//   bun run scripts/refresh-approved-pdf.ts <reportId>
import { Writable } from "stream";
import { writeFileSync } from "fs";
import { db } from "../src/lib/db";
import { generatePipelineReportPdf } from "../src/lib/pdf/pipeline-report";

class BufferWritable extends Writable {
  chunks: Buffer[] = [];
  _write(chunk: Buffer, _enc: BufferEncoding, cb: (err?: Error | null) => void) {
    this.chunks.push(chunk);
    cb();
  }
  toBuffer(): Buffer {
    return Buffer.concat(this.chunks);
  }
}

async function main() {
  const id = process.argv[2];
  if (!id) throw new Error("usage: bun run scripts/refresh-approved-pdf.ts <reportId>");

  const report = await db.pipelineInspection.findUnique({
    where: { id },
    include: {
      client: { select: { id: true, name: true, logoPath: true } },
      plant: { select: { id: true, name: true, location: true, address: true } },
      inspector: { select: { id: true, name: true, email: true } },
      approver: { select: { id: true, name: true, email: true } },
      reportPhotos: { orderBy: { sortOrder: "asc" } },
      certificates: { orderBy: [{ category: "asc" }, { sortOrder: "asc" }] },
      drawingLinks: {
        include: {
          drawing: {
            include: {
              client: { select: { id: true, name: true } },
              plant: { select: { id: true, name: true } },
              equipment: { select: { id: true, name: true } },
              revisions: { orderBy: { createdAt: "desc" } },
            },
          },
        },
      },
      dptObservations: { orderBy: { sortOrder: "asc" } },
    },
  });
  if (!report) throw new Error("report not found");
  if (!report.pdfPath) throw new Error("report has no persisted PDF path");

  // Same approved-state overrides the approve route freezes into the PDF.
  const reportForPdf = {
    ...report,
    revisionNumber: report.revisionNumber ?? 1,
    status: "Approved",
    approvedAt: report.approvedAt ?? new Date(),
    approver: report.approver ?? undefined,
  };

  const writable = new BufferWritable();
  await new Promise<void>((resolve, reject) => {
    writable.on("finish", () => resolve());
    writable.on("error", reject);
    void generatePipelineReportPdf(
      {
        report: reportForPdf,
        measurements: (report as { measurements?: unknown }).measurements ?? [],
        photos: report.reportPhotos ?? [],
        linkedDrawings: [], // MPT-type reports render no drawing pages
      },
      writable,
      "portrait",
    );
  });
  const buf = writable.toBuffer();
  writeFileSync(report.pdfPath, buf);
  console.log(`refreshed ${report.reportNumber}: ${report.pdfPath} (${buf.length} bytes)`);
  await db.$disconnect();
}

main().catch((e) => { console.error(e); process.exit(1); });
