// Populate RLA-SHELL-TEST with a reference diagram, photos and certificates
// so the pagination rules can be verified end-to-end.
import sharp from "/home/z/my-project/node_modules/sharp/lib/index.js";

const ADMIN = "cmvoyxxdn0000sx4ao65tzrsp";
const BASE = "http://localhost:3000";
const ID = "cmxjy47tx0001kygaxev5m71q";
const H = { Authorization: `Bearer ${ADMIN}` };

const svgRect = (w, h, color, label) => Buffer.from(
  `<svg width="${w}" height="${h}"><rect width="${w}" height="${h}" fill="${color}"/>` +
  `<rect x="12" y="12" width="${w - 24}" height="${h - 24}" fill="none" stroke="#ffffff" stroke-width="4"/>` +
  `<text x="${w / 2}" y="${h / 2}" font-size="42" fill="#ffffff" text-anchor="middle" font-family="sans-serif">${label}</text></svg>`,
);

const jpg = async (w, h, color, label) =>
  await sharp(await svgRect(w, h, color, label)).jpeg({ quality: 82 }).toBuffer();

async function uploadPhoto(buf, name, category, caption) {
  const fd = new FormData();
  fd.append("file", new Blob([buf], { type: "image/jpeg" }), name);
  fd.append("category", category);
  if (caption) fd.append("caption", caption);
  const r = await fetch(`${BASE}/api/pipeline-inspections/${ID}/photos`, {
    method: "POST", headers: H, body: fd,
  });
  return r.status;
}

async function uploadCert(buf, name, category, title) {
  const fd = new FormData();
  fd.append("file", new Blob([buf], { type: "image/png" }), name);
  fd.append("category", category);
  fd.append("title", title);
  const r = await fetch(`${BASE}/api/pipeline-inspections/${ID}/certificates`, {
    method: "POST", headers: H, body: fd,
  });
  return r.status;
}

// Primary reference diagram (landscape) + rich-text captions (RT1 JSON).
const diagram = await jpg(900, 560, "#1d4ed8", "REFERENCE DIAGRAM");
const fd = new FormData();
fd.append("file", new Blob([diagram], { type: "image/jpeg" }), "diagram.jpg");
const up = await fetch(`${BASE}/api/pipeline-inspections/${ID}/primary-photo`, {
  method: "POST", headers: H, body: fd,
});
console.log("primary-photo:", up.status);

const capBlob = JSON.stringify([
  [{ t: "Shell of Storage Vessel V-101", b: true }],
  [{ t: "Corroded area under insulation — " }, { t: "UT examined", i: true }, { t: " — " }, { t: "critical zones", c: "#b91c1c", h: "fff3bf" }],
]);
await fetch(`${BASE}/api/pipeline-inspections/${ID}`, {
  method: "PUT", headers: { ...H, "Content-Type": "application/json" },
  body: JSON.stringify({ rleSiteObservation: JSON.stringify({ resultConclusion: "", observationSummary: "", internalDescription: "", frontCaption1: JSON.stringify(capBlob), frontCaption2: JSON.stringify([{ t: "Vertical cylindrical shell — SA-516 Gr.70", b: false }]) }) }),
}).then((r) => r.status).then((s) => console.log("captions PUT:", s));

// Photos: 6 site-external (2 pages worth), 2 site-internal, 2 UT, 3 MPT.
const colours = ["#047857", "#b45309", "#7c3aed", "#be123c", "#0e7490", "#4d7c0f", "#a21caf", "#334155"];
let n = 0;
for (const [cat, count] of [["SITE_EXT", 6], ["SITE_INT", 2], ["UT", 2], ["MPT", 3]]) {
  for (let i = 0; i < count; i++) {
    const buf = await jpg(480, 340, colours[n % colours.length], `PHOTO ${n + 1}`);
    const s = await uploadPhoto(buf, `photo-${n + 1}.jpg`, cat, `Test photograph ${n + 1} — ${cat}`);
    if (s !== 200 && s !== 201) console.log(`photo ${n + 1} (${cat}):`, s);
    n++;
  }
}
console.log("photos uploaded:", n);

// Certificates: 1 equipment + 1 personnel (PNG, portrait documents).
const certBuf = await sharp(await svgRect(760, 1040, "#7c2d12", "CALIBRATION CERTIFICATE")).png().toBuffer();
console.log("cert EQUIPMENT:", await uploadCert(certBuf, "cert-eq.png", "EQUIPMENT", "Calibration Certificate 2026"));
const certBuf2 = await sharp(await svgRect(760, 1040, "#155e75", "NDT LEVEL 2 CERTIFICATE")).png().toBuffer();
console.log("cert PERSONNEL:", await uploadCert(certBuf2, "cert-per.png", "PERSONNEL", "NDT Level 2 Certificate"));

console.log("DONE");
process.exit(0);
