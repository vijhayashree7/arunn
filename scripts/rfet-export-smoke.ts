// RFET export smoke (Part 2 verification): the replicated module must
// generate the full corrected report with every page numbered.
import { PrismaClient } from "@prisma/client";
import { generateRfetReportPdf } from "../src/lib/pdf/rfet-report";
import { generateRfetReportWord } from "../src/lib/word/rfet-report";
import { execSync } from "child_process";
import { writeFileSync } from "fs";
import { Writable } from "stream";

const prisma = new PrismaClient();
const REPORT_ID = process.argv[2] ?? "cmxk5yqet0001p3ur7qsrluny"; // RFET-LIVE-01

class Buf extends Writable {
  chunks: Buffer[] = [];
  _write(c: Buffer, _e: unknown, cb: (e?: null) => void) { this.chunks.push(c); cb(); }
  toBuffer() { return Buffer.concat(this.chunks); }
}

async function main() {
  const pdfSink = new Buf();
  const done = new Promise<void>((res) => pdfSink.on("finish", () => res()));
  await generateRfetReportPdf(pdfSink, REPORT_ID);
  await done;
  const pdfBytes = pdfSink.toBuffer();
  writeFileSync("/tmp/rfet-new.pdf", pdfBytes);
  const wordBuf = await generateRfetReportWord(REPORT_ID);
  writeFileSync("/tmp/rfet-new.docx", wordBuf);
  console.log("pdf bytes:", pdfBytes.length, "word bytes:", wordBuf.length);
  if (pdfBytes.length < 1000) throw new Error("PDF stream empty");
  execSync("pdftotext /tmp/rfet-new.pdf /tmp/rfet-new.txt");
  const txt = require("fs").readFileSync("/tmp/rfet-new.txt", "utf8");
  const pageMarks = [...txt.matchAll(/Page (\d+)/g)].map((m) => Number(m[1]));
  const pages = txt.split("\f").filter((s: string) => s.trim()).length;
  const allNumbered = Array.from({ length: pages }, (_, i) => i + 1).every((n) => pageMarks.includes(n));
  console.log("pdf pages:", pages, "page marks:", pageMarks.join(","));
  console.log("every page numbered:", allNumbered, "duplicates:", pageMarks.length !== new Set(pageMarks).size);
  console.log("has 'Additional remarks':", /Additional remarks/i.test(txt));
  console.log("RFET title:", /REMOTE FIELD ELECTROMAGNETIC TESTING/i.test(txt));
  console.log("Observations section:", /Observations/i.test(txt));
  console.log("Instrument Used section:", /Instrument Used/i.test(txt));
}

main().finally(() => prisma.$disconnect());
