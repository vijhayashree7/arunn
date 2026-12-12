// Piping UT export smoke: generate the PDF + Word for a PIPELINE_THICKNESS
// report and verify the Test Point first column, the Wall Loss (%) column
// and the typed Reviewed By sign-off.
import { PrismaClient } from "@prisma/client";
import { generatePipelineReportPdf } from "../src/lib/pdf/pipeline-report";
import { generatePipelineReportWord } from "../src/lib/word/pipeline-report";
import { execSync } from "child_process";
import { writeFileSync } from "fs";
import { Writable } from "stream";

const prisma = new PrismaClient();
const REPORT_ID = process.argv[2] ?? "cmx76f351002jrnmnqzyhw4ma"; // piping "67"

class Buf extends Writable {
  chunks: Buffer[] = [];
  _write(c: Buffer, _e: unknown, cb: (e?: null) => void) { this.chunks.push(c); cb(); }
  toBuffer() { return Buffer.concat(this.chunks); }
}

async function main() {
  const report = await prisma.pipelineInspection.findUnique({
    where: { id: REPORT_ID },
    include: {
      measurements: { orderBy: { sortOrder: "asc" } },
      certificates: { orderBy: [{ category: "asc" }, { sortOrder: "asc" }] },
      client: { select: { id: true, name: true, logoPath: true } },
      plant: { select: { id: true, name: true, location: true } },
      reportPhotos: { orderBy: { sortOrder: "asc" } },
      drawingLinks: { include: { drawing: { include: { revisions: { orderBy: { createdAt: "desc" } } } } } },
    },
  });
  if (!report) throw new Error("report not found");

  const pdfSink = new Buf();
  const done = new Promise<void>((res) => pdfSink.on("finish", () => res()));
  await generatePipelineReportPdf(
    { report: report as never, measurements: (report as never as { measurements: never }).measurements, linkedDrawings: [] as never },
    pdfSink,
    "portrait",
  );
  await done;
  writeFileSync("/tmp/pipe-ut.pdf", pdfSink.toBuffer());
  execSync("pdftotext -layout /tmp/pipe-ut.pdf /tmp/pipe-ut.txt");
  const txt = require("fs").readFileSync("/tmp/pipe-ut.txt", "utf8");
  console.log("── PDF checks ──");
  for (const probe of ["Test Point", "Wall", "Loss (%)", "10.5", "R. Venkatesan", "QA Manager", "Point No"]) {
    console.log(`  ${probe}: ${txt.includes(probe) ? "FOUND" : "absent"}`);
  }
  const tpLine = txt.split("\n").find((l) => l.includes("Test Point"));
  console.log("  header line:", tpLine?.trim().slice(0, 90));

  const docx = await generatePipelineReportWord(REPORT_ID);
  writeFileSync("/tmp/pipe-ut.docx", docx);
  execSync("cd /tmp && rm -rf pipe-docx && mkdir pipe-docx && cd pipe-docx && unzip -q /tmp/pipe-ut.docx word/document.xml");
  const xml = require("fs").readFileSync("/tmp/pipe-docx/word/document.xml", "utf8");
  const texts = [...xml.matchAll(/<w:t[^>]*>([^<]*)<\/w:t>/g)].map((m) => m[1]);
  console.log("── Word checks ──");
  for (const probe of ["Test Point", "Wall", "10.5", "R. Venkatesan", "QA Manager", "Pt No"]) {
    console.log(`  ${probe}: ${texts.some((t) => t.includes(probe)) ? "FOUND" : "absent"}`);
  }
  const firstCellIdx = texts.findIndex((t) => t.includes("Test Point"));
  console.log("  word table cells around Test Point:", texts.slice(firstCellIdx, firstCellIdx + 10).join(" | "));
}

main().finally(() => prisma.$disconnect());
