// Temporarily set test front-page captions on RLE-TEST-001 (restores the
// exact original blob afterwards). Verifies the caption rendering path.
const ID = "cmxitkj620001qxag7cqihgs8";
const ADMIN = "cmvoyxxdn0000sx4ao65tzrsp";
const BASE = "http://localhost:3000";

const ORIGINAL =
  '{"internalDescription":"Internal surface shows localized pitting at the lower quadrant; general condition sound. Detailed internal inspection pending entry.","resultConclusion":"","observationSummary":"","frontCaption1":"","frontCaption2":""}';

const TEST = JSON.stringify({
  internalDescription: "Internal surface shows localized pitting at the lower quadrant; general condition sound. Detailed internal inspection pending entry.",
  resultConclusion: "",
  observationSummary: "",
  frontCaption1:
    'RT1:{"segs":[{"t":"Pressure Vessel RV-01","b":true,"i":true,"h":"#FEF08A","j":"center"}]}',
  frontCaption2:
    'RT1:{"segs":[{"t":"Horizontal cylindrical vessel \\u2014 Unit 1, North plot","i":true,"j":"center"}]}',
});

const mode = process.argv[2];
const body =
  mode === "restore"
    ? { rleSiteObservation: ORIGINAL }
    : { rleSiteObservation: TEST };
const res = await fetch(`${BASE}/api/pipeline-inspections/${ID}`, {
  method: "PUT",
  headers: { "Content-Type": "application/json", Authorization: `Bearer ${ADMIN}` },
  body: JSON.stringify(body),
});
const out = await res.json();
console.log(mode ?? "set", "->", res.status, out.ok ?? JSON.stringify(out).slice(0, 120));
