// One-time migration: regenerate persisted approved-report PDFs in PORTRAIT.
// Historical revision artifacts (ReportRevision.pdfPath) are intentionally
// left untouched — they are the frozen bytes approved at the time.
// Run: npx tsx scripts/migrate-persisted-portrait.ts
import { db } from "../src/lib/db";
import { generatePipelineReportPdf, type LinkedDrawing } from "../src/lib/pdf/pipeline-report";
import { mkdirSync, writeFileSync } from "fs";
import { join } from "path";
import { Writable } from "stream";

const PDF_STORAGE_DIR = join(process.cwd(), "db", "approved-pdfs");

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
  const reports = await db.pipelineInspection.findMany({
    where: { status: "Approved", pdfPath: { not: null } },
    include: {
      client: { select: { id: true, name: true, logoPath: true } },
      plant: { select: { id: true, name: true, location: true, address: true } },
      inspector: { select: { id: true, name: true, email: true } },
      approver: { select: { id: true, name: true, email: true } },
      measurements: { orderBy: { sortOrder: "asc" }, include: { componentType: true, standard: true } },
      reportPhotos: { orderBy: { sortOrder: "asc" } },
      certificates: { orderBy: [{ category: "asc" }, { sortOrder: "asc" }] },
      drawingLinks: { include: { drawing: { include: { revisions: { orderBy: { createdAt: "desc" } } } } } },
    },
  });
  console.log(`approved reports with persisted PDFs: ${reports.length}`);
  mkdirSync(PDF_STORAGE_DIR, { recursive: true });

  for (const report of reports) {
    const linkedDrawings: LinkedDrawing[] = [];
    for (const link of (report as any).drawingLinks ?? []) {
      const drawing = link.drawing;
      const activeRev = link.drawingRevisionId
        ? drawing.revisions.find((r: any) => r.id === link.drawingRevisionId)
        : drawing.revisions.find((r: any) => r.isActive) ?? drawing.revisions[0];
      if (activeRev) {
        linkedDrawings.push({
          id: drawing.id, title: drawing.title, drawingNumber: drawing.drawingNumber,
          drawingType: drawing.drawingType, revisionNumber: activeRev.revisionNumber,
          fileName: activeRev.fileName, filePath: activeRev.filePath,
          fileExtension: activeRev.fileExtension, mimeType: activeRev.mimeType,
          clientName: drawing.client?.name, plantName: drawing.plant?.name,
        });
      }
    }
    const writable = new BufferWritable();
    await new Promise<void>((resolve, reject) => {
      writable.on("finish", () => resolve());
      writable.on("error", reject);
      void generatePipelineReportPdf(
        {
          report: report as never,
          measurements: (report.measurements ?? []) as never,
          photos: (report as any).reportPhotos ?? [],
          linkedDrawings,
        },
        writable,
        "portrait",
      );
    });
    const buffer = writable.toBuffer();
    if (buffer.length === 0) {
      console.error(`  ✗ ${report.reportNumber}: empty PDF, keeping old file`);
      continue;
    }
    const timestamp = new Date().toISOString().replace(/[:.]/g, "-").slice(0, -1);
    const filename = `${report.reportNumber.replace(/[^a-zA-Z0-9-]/g, "_")}_portrait_${timestamp}.pdf`;
    const filePath = join(PDF_STORAGE_DIR, filename);
    writeFileSync(filePath, buffer);
    await db.pipelineInspection.update({ where: { id: report.id }, data: { pdfPath: filePath } });
    console.log(`  ✓ ${report.reportNumber}: portrait PDF written (${buffer.length} bytes) → ${filePath}`);
  }
  await db.$disconnect();
}
main().catch(e => { console.error(e); process.exit(1); });
