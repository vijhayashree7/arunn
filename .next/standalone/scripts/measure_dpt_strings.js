// Measure 12pt Geist string widths for the Metro DPT grid layout decisions.
const PDFDocument = require("pdfkit");
const fs = require("fs");

const GEIST_REG = "/home/z/my-project/node_modules/geist/dist/fonts/geist-sans/Geist-Regular.ttf";
const GEIST_BOLD = "/home/z/my-project/node_modules/geist/dist/fonts/geist-sans/Geist-Bold.ttf";

const doc = new PDFDocument({ size: "A4" });
const reg = GEIST_REG, bold = GEIST_BOLD;
console.log("regular:", reg, "bold:", bold);
if (reg) doc.registerFont("GeistSans", reg);
if (bold) doc.registerFont("GeistSans-Bold", bold);
if (!reg) { doc.registerFont("GeistSans", "Helvetica"); console.log("!! fallback Helvetica"); }
if (!bold) doc.registerFont("GeistSans-Bold", "Helvetica-Bold");

const strings = [
  ["Before Weld", false], ["After Weld", false], ["Before PWHT", false], ["After PWHT", false],
  ["Machined", false], ["Welded", false], ["Brushed", false], ["N/A", false], ["Yes", false],
  ["Acceptance Standard", true], ["Acceptance", true], ["Surface Temperature", true],
  ["Surface", true], ["Temperature", true], ["Weld Type/", true], ["Configuration", true],
  ["Fillet Weld", false], ["AWS.D 1.1", false], ["Normal", false],
  ["STAGE OF EXAMINATION", true], ["SURFACE CONDITION", true],
];
for (const [s, b] of strings) {
  doc.font(b ? "GeistSans-Bold" : "GeistSans").fontSize(12);
  console.log(`${b ? "B" : " "} ${s.padEnd(26)} ${doc.widthOfString(s).toFixed(1)}pt`);
}
