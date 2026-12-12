// Probe: embed the prepared vessel photos with pdfkit and watch RSS.
import PDFDocument from "pdfkit";
import { PassThrough } from "stream";
import { loadEmbeddableImage } from "@/lib/pdf/pipeline-report";

const dir = "/home/z/my-project/storage/photos";
const files = [
  "08_2026-11-24T07-23-48-153Z_dnclmd.png",
  "08_2026-11-24T07-23-48-662Z_ddysay.png",
  "08_2026-11-24T07-23-47-547Z_dauu9u.png",
  "08_2026-11-24T07-23-52-250Z_m38ryh.png",
  "08_2026-11-24T07-24-02-115Z_j9zsuv.png",
  "08_2026-11-24T07-24-01-750Z_57kr9f.png",
  "08_2026-11-24T07-23-57-365Z_s61th3.png",
  "08_2026-11-24T07-24-07-745Z_ssudqm.png",
  "08_2026-11-24T07-24-11-638Z_0d68wo.png",
  "08_2026-11-24T07-24-10-117Z_jqsiqk.png",
  "08_2026-11-24T07-24-13-211Z_auln8j.png",
  "08_2026-11-24T07-24-06-379Z_igk8g2.png",
  "08_2026-11-24T07-24-14-102Z_lm4ksr.png",
  "08_2026-11-24T07-24-16-433Z_1pand7.png",
];

const rss = () => console.log("rss:", (process.memoryUsage().rss / 1048576).toFixed(0), "MB");
rss();

const doc = new PDFDocument({ size: "A4" });
const sink = new PassThrough();
sink.resume();
doc.pipe(sink);

const bufs: Buffer[] = [];
for (const f of files) {
  const b = await loadEmbeddableImage(`${dir}/${f}`);
  if (b) bufs.push(b);
}
rss();
console.log("prepared:", bufs.length, "total bytes:", bufs.reduce((a, b) => a + b.length, 0));

let i = 0;
for (const b of bufs) {
  doc.addPage();
  doc.image(b, 50, 50, { fit: [500, 400], align: "center", valign: "center" });
  i++;
  if (i % 4 === 0) rss();
}
rss();
doc.end();
await new Promise((r) => sink.on("finish", r));
rss();
console.log("done, pages:", i);
