/* Measure the exact rendered widths of the Hardness PDF strings that matter
   for column sizing (Carlito, the family's Calibri metric-compatible face). */
const PDFDocument = require("pdfkit");
const fs = require("fs");
const path = require("path");
const doc = new PDFDocument({ size: [595.28, 841.89] });
const cdir = path.join(process.cwd(), "assets", "fonts");
doc.registerFont("Calibri-Bold", path.join(cdir, "Carlito-Bold.ttf"));
doc.registerFont("Calibri", path.join(cdir, "Carlito-Regular.ttf"));

const MARGIN = 28;
const USABLE_W = 595.28 - 2 * MARGIN;
const cellPad = 5;
const measW = Math.floor((USABLE_W - 40 - 90 - 56 - 52) / 5);
const resultW2 = USABLE_W - 40 - 90 - 56 - measW * 5;
console.log("USABLE_W =", USABLE_W.toFixed(2), " measW =", measW, " resultW2 =", resultW2.toFixed(2));
for (const s of ["Accepted", "Rejected", "Average", "Acceptance Criteria", "Instrument Make & Model", "Instrument Sl. No.", "Type of Instrument", "Sl. No.", "Circumferential"]) {
  const bold = doc.font("Calibri-Bold").fontSize(12).widthOfString(s);
  const reg = doc.font("Calibri").fontSize(12).widthOfString(s);
  console.log(`"${s}"  bold12=${bold.toFixed(1)}  reg12=${reg.toFixed(1)}`);
}
console.log("result cell avail (resultW2-10):", (resultW2 - 10).toFixed(2));
console.log("two-col label avail (0.38*USABLE-10):", (USABLE_W * 0.38 - 10).toFixed(2));
