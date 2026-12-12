// RLE (RLA) Word smoke: generate the Word document for the RLE report and
// dump its section headings so the restructure can be verified end-to-end.
import { generatePipelineReportWord } from "../src/lib/word/pipeline-report";
import { execSync } from "child_process";
import { writeFileSync } from "fs";

const REPORT_ID = process.argv[2] ?? "cmxk5csut001zp3h1tgu8lngt"; // RLE "123456"

async function main() {
  const buf = await generatePipelineReportWord(REPORT_ID);
  writeFileSync("/tmp/rle-new.docx", buf);
  console.log("docx bytes:", buf.length);
  execSync("cd /tmp && rm -rf rle-docx && mkdir rle-docx && cd rle-docx && unzip -q /tmp/rle-new.docx word/document.xml");
  execSync(`node -e "
const fs = require('fs');
const xml = fs.readFileSync('/tmp/rle-docx/word/document.xml', 'utf8');
const paras = xml.split('<w:p ').slice(1).map(p => (p.match(/<w:t[^>]*>([^<]*)<\\/w:t>/g) || []).map(t => t.replace(/<[^>]+>/g, '')).join(''));
for (const s of paras) {
  const t = s.trim();
  if (/^\\d+(\\.\\d+)*\\.?\\s+[A-Z]/.test(t) && t.length < 90) console.log(t);
}"`);
}

main().catch((e) => { console.error("ERR", e.message); process.exit(1); });
