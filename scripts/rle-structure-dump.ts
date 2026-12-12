// RLE (RLA) export smoke: regenerate the current PDF for the RLE report and
// dump its ToC + section headings so the restructure works from ground truth.
// Input assembly mirrors the approve route's generateAndPersistPdf call.
import { PrismaClient } from "@prisma/client";
import { generatePipelineReportPdf } from "../src/lib/pdf/pipeline-report";
import { execSync } from "child_process";
import { writeFileSync } from "fs";
import { Writable } from "stream";

const prisma = new PrismaClient();
const REPORT_ID = process.argv[2] ?? "cmxk5csut001zp3h1tgu8lngt"; // RLE "123456"

class Buf extends Writable {
  chunks: Buffer[] = [];
  _write(c: Buffer, _e: unknown, cb: (e?: null) => void) { this.chunks.push(c); cb(); }
  toBuffer() { return Buffer.concat(this.chunks); }
}

async function main() {
  const report = await prisma.pipelineInspection.findUnique({
    where: { id: REPORT_ID },
    include: {
      measurements: true,
      visualObservations: { orderBy: { sortOrder: "asc" } },
      dptObservations: { orderBy: { sortOrder: "asc" } },
      certificates: { orderBy: [{ category: "asc" }, { sortOrder: "asc" }] },
      revisions: true,
      inspector: true,
      approver: true,
      client: { select: { id: true, name: true, logoPath: true, contactName: true, contactPhone: true, contactEmail: true, address: true } },
      plant: { select: { id: true, name: true, location: true, address: true } },
      reportPhotos: { orderBy: { sortOrder: "asc" } },
      drawingLinks: {
        include: {
          drawing: {
            include: {
              client: { select: { id: true, name: true } },
              plant: { select: { id: true, name: true } },
              revisions: { orderBy: { createdAt: "desc" } },
            },
          },
        },
      },
    },
  });
  if (!report) throw new Error("report not found");
  const linkedDrawings: Array<Record<string, unknown>> = [];
  for (const link of (report as never as { drawingLinks: Array<Record<string, never>> }).drawingLinks) {
    const drawing = link.drawing as unknown as {
      id: string; title: string; drawingNumber: string; drawingType: string;
      client?: { name?: string } | null; plant?: { name?: string } | null;
      revisions: Array<{ id: string; revisionNumber: string; fileName: string; filePath: string; fileExtension: string; mimeType: string; isActive: boolean }>;
    };
    const activeRev = drawing.revisions.find((r) => r.isActive) ?? drawing.revisions[0];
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

  const pdfSink = new Buf();
  const done = new Promise<void>((res) => pdfSink.on("finish", () => res()));
  await generatePipelineReportPdf(
    { report: report as never, measurements: (report as never as { measurements: never }).measurements, linkedDrawings: linkedDrawings as never },
    pdfSink,
    "portrait",
  );
  await done;
  const pdfBytes = pdfSink.toBuffer();
  writeFileSync("/tmp/rle-current.pdf", pdfBytes);
  console.log("pdf bytes:", pdfBytes.length);
  execSync("pdftotext -layout /tmp/rle-current.pdf /tmp/rle-current.txt");
  const txt = require("fs").readFileSync("/tmp/rle-current.txt", "utf8");
  const lines = txt.split("\n");
  for (const l of lines) {
    const s = l.replace(/\s+/g, " ").trim();
    if (!s) continue;
    if (/^\d+(\.\d+)*\.?\s+[A-Z]/.test(s) && s.length < 95) console.log(s);
  }
}

main().finally(() => prisma.$disconnect());
