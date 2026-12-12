// ECT export smoke (Part 1 verification): regenerate the PDF + Word for an
// existing ECT report through the app's own generators and check the
// client-requested corrections — every page numbered, no Additional
// remarks, no Optional-Image block, Instrument Used table + images intact.
import { PrismaClient } from "@prisma/client";
import { generateEctReportPdf } from "../src/lib/pdf/ect-report";
import { generateEctReportWord } from "../src/lib/word/ect-report";
import { execSync } from "child_process";
import { writeFileSync } from "fs";
import { Writable } from "stream";

const prisma = new PrismaClient();
const REPORT_ID = process.argv[2] ?? "cmximw9u80017rbc9b4atbrn4"; // ECT 4564 (Approved)

class Buf extends Writable {
  chunks: Buffer[] = [];
  _write(c: Buffer, _e: unknown, cb: (e?: null) => void) { this.chunks.push(c); cb(); }
  toBuffer() { return Buffer.concat(this.chunks); }
}

async function main() {
  const pdfSink = new Buf();
  const done = new Promise<void>((res) => pdfSink.on("finish", () => res()));
  await generateEctReportPdf(pdfSink, REPORT_ID);
  await done; // PDFKit flushes asynchronously — wait for the stream to finish
  const pdfBytes = pdfSink.toBuffer();
  writeFileSync("/tmp/ect-new.pdf", pdfBytes);
  const wordBuf = await generateEctReportWord(REPORT_ID);
  writeFileSync("/tmp/ect-new.docx", wordBuf);
  console.log("pdf bytes:", pdfBytes.length, "word bytes:", wordBuf.length);
  if (pdfBytes.length < 1000) throw new Error("PDF stream empty — generator produced nothing");
  execSync("pdftotext /tmp/ect-new.pdf /tmp/ect-new.txt");
  const txt = require("fs").readFileSync("/tmp/ect-new.txt", "utf8");
  const pageMarks = [...txt.matchAll(/Page (\d+)/g)].map((m) => Number(m[1]));
  const pages = txt.split("\f").filter((s: string) => s.trim()).length;
  const expected = Array.from({ length: pages }, (_, i) => i + 1);
  const allNumbered = expected.every((n) => pageMarks.includes(n));
  const duplicates = pageMarks.length !== new Set(pageMarks).size;
  console.log("pdf pages:", pages, "page marks:", pageMarks.join(","));
  console.log("every page numbered:", allNumbered, "duplicates:", duplicates);
  console.log("has 'Additional remarks':", /Additional remarks/i.test(txt));
  console.log("has Purpose section:", /Purpose/i.test(txt));
  console.log("Instrument Used section:", /Instrument Used/i.test(txt));
  console.log("Total No. of Tubes rows:", (txt.match(/Total No\. of Tubes/g) ?? []).length);
}

main().finally(() => prisma.$disconnect());
