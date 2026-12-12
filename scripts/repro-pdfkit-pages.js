const PDFDocument = require("/home/z/my-project/node_modules/pdfkit/js/pdfkit.js");
const fs = require("fs");

const PAGE_W = 595.28, PAGE_H = 841.89, M = 30;
const doc = new PDFDocument({ size: [PAGE_W, PAGE_H], margin: 0, bufferPages: true, autoFirstPage: false });
doc.pipe(fs.createWriteStream("/tmp/pdftest/repro.pdf"));
doc.addPage();                                        // p1 portrait
doc.text("portrait content", M, M);
doc.addPage({ size: "A4", layout: "landscape", margin: 0 }); // p2 landscape
doc.text("landscape content", M, M);
doc.addPage({ size: "A4", layout: "portrait", margin: 0 });  // p3 portrait
doc.text("portrait again", M, M);

const range = doc.bufferedPageRange();
console.log("buffered pages:", range.count);
for (let i = range.start; i < range.start + range.count; i++) {
  doc.switchToPage(i);
  const footW = doc.page.width - 2 * M;
  doc.text(`Page ${i - range.start + 1}`, M, doc.page.height - 16, { width: footW, align: "center", lineBreak: false });
}
doc.end();
doc.on("end", () => {
  const out = require("child_process").execSync(
    "pdfinfo /tmp/pdftest/repro.pdf | grep -E 'Pages|size'", { encoding: "utf8" });
  console.log(out);
});
