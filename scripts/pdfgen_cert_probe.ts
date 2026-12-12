// Probe: prepare + embed the three vessel08 CERTIFICATES the way the
// generator does (loadEmbeddableImage + doc.image with fit), sampling RSS.
import PDFDocument from "pdfkit";
import { PassThrough } from "stream";
import { loadEmbeddableImage, imageSize } from "@/lib/pdf/pipeline-report";

const certs = [
  "/home/z/my-project/storage/certificates/08-EQUIPMENT-1795505037598.png",
  "/home/z/my-project/storage/certificates/08-PERSONNEL-1795505045251.png",
  "/home/z/my-project/storage/certificates/08-PERSONNEL-1795505056611.png",
];
const log = (m: string) => {
  try { require("fs").writeSync(2, `${m} rss=${(process.memoryUsage().rss / 1048576).toFixed(0)}MB\n`); } catch {}
};
log("start");
const doc = new PDFDocument({ size: "A4" });
const sink = new PassThrough();
sink.resume();
doc.pipe(sink);

for (const p of certs) {
  const buf = await loadEmbeddableImage(p);
  if (!buf) { log(`${p.split("/").pop()} FAILED TO LOAD`); continue; }
  log(`prepared ${p.split("/").pop()} ${buf.length}B dims=${JSON.stringify(imageSize(buf, null as never))}`);
  doc.addPage();
  doc.image(buf, 50, 50, { fit: [500, 600], align: "center", valign: "center" });
  log(`embedded ${p.split("/").pop()}`);
}
doc.end();
await new Promise((r) => sink.on("finish", r));
log("done");
