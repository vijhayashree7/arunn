import PDFDocument from "pdfkit";
import { existsSync } from "fs";
const doc = new PDFDocument({ size: [595.28, 841.89], margin: 0, autoFirstPage: false });
doc.addPage();
const FB = "node_modules/geist/dist/fonts/geist-sans/Geist-Bold.ttf";
if (existsSync(FB)) doc.registerFont("GeistSans-Bold", FB);
doc.font("GeistSans-Bold").fontSize(10);
for (const t of ["UT Procedure No:", "Acceptance Standard:", "Sub Contract:"]) {
  console.log(t, "width:", doc.widthOfString(t).toFixed(1),
    "h@78:", doc.heightOfString(t, { width: 78 }).toFixed(1),
    "h@84:", doc.heightOfString(t, { width: 84 }).toFixed(1));
}
