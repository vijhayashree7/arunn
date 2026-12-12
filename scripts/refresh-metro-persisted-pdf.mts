// Refresh the persisted (frozen) PDF of an Approved Metro report so the
// downloaded bytes match the current generator — same mechanism as
// generateAndPersistPdf in the metro actions route. Usage:
//   npx tsx scripts/refresh-metro-persisted-pdf.mts <reportId>
import { mkdirSync } from "fs";
import { join } from "path";
import { Writable } from "stream";
import { db } from "../src/lib/db";
import { generateMetroReportPdf } from "../src/lib/pdf/metro-report";

const PDF_STORAGE_DIR = "/home/z/my-project/storage/pdfs";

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
  const reportId = process.argv[2];
  if (!reportId) throw new Error("usage: tsx scripts/refresh-metro-persisted-pdf.mts <reportId>");
  const report = await db.metroInspection.findUnique({
    where: { id: reportId },
    select: { id: true, reportNumber: true, reportType: true, status: true, pdfPath: true },
  });
  if (!report) throw new Error(`report ${reportId} not found`);

  const writable = new BufferWritable();
  await new Promise<void>((resolve, reject) => {
    writable.on("finish", () => resolve());
    writable.on("error", reject);
    void generateMetroReportPdf(writable, report.id);
  });
  const buffer = writable.toBuffer();

  mkdirSync(PDF_STORAGE_DIR, { recursive: true });
  const safeNum = report.reportNumber.replace(/[^A-Za-z0-9._-]+/g, "_");
  const path = join(PDF_STORAGE_DIR, `metro_${report.reportType}_${safeNum}_${Date.now()}.pdf`);
  (await import("fs")).writeFileSync(path, buffer);
  await db.metroInspection.update({ where: { id: report.id }, data: { pdfPath: path } });
  console.log(`refreshed ${report.reportType} ${report.reportNumber}: ${buffer.length} bytes -> ${path}`);
  await db.$disconnect();
}

main().catch((e) => { console.error(e); process.exit(1); });
