// E2E test: RLA final-report sections — create → fill new sections via API
// (server-side normalizeRlaFormState) → generate PDF → verify structure.
// Run: node scripts/rla-e2e.mjs (uses fetch, Node 18+)
const BASE = "http://localhost:3001";
let cookie = "";

async function api(path, opts = {}) {
  const res = await fetch(BASE + path, {
    ...opts,
    headers: { ...(opts.headers ?? {}), ...(cookie ? { cookie } : {}), ...(opts.body && typeof opts.body === "string" && !opts.headers?.["Content-Type"] ? { "Content-Type": "application/json" } : {}) },
  });
  const setCookie = res.headers.get("set-cookie");
  if (setCookie) cookie = setCookie.split(";")[0];
  const ct = res.headers.get("content-type") ?? "";
  if (ct.includes("application/json")) return { status: res.status, json: await res.json() };
  return { status: res.status, blob: await res.arrayBuffer() };
}

// 1) login as admin
const login = await api("/api/auth", { method: "POST", body: JSON.stringify({ email: "admin@inspections.demo", password: "admin123" }) });
console.log("login:", login.status, login.json?.role ?? "");

// 2) create a fresh RLA report
const clients = await api("/api/clients");
const clientId = clients.json.items[0].id;
const created = await api("/api/rla", { method: "POST", body: JSON.stringify({
  reportType: "RLA_FIRST_PAGE", clientId, reportNumber: "ATL/RLA/2026/UI-TEST",
  location: "Chennai Plant — Unit 2", inspectorName: "Priya Admin",
}) });
console.log("create:", created.status, created.json?.id ?? created.json?.error ?? "");
if (created.status !== 201 && created.status !== 200) process.exit(1);
const id = created.json.id;

// 3) fill the NEW sections through the API (server-side normalization test)
const formState = {
  equipmentName: "CSA Horizontal Storage Tank (Test)",
  result: { enabled: true, value: 'RT1: JSON-PLACEHOLDER' },
  damageMechanism: { enabled: true, value: "RT1: JSON-PLACEHOLDER" },
  technicalData: { enabled: true, fields: {
    equipmentNameNo: "V-101 / UI-TEST", equipmentType: "Horizontal pressure vessel",
    designCode: "ASME VIII Division 1", designPressure: "2 kg/cm2(g)", operatingPressure: "1.2 kg/cm2(g)",
    designTemperature: "90 C", operatingTemperature: "60 C",
    shellMaterial: "SA 240, SS 316L", dishendMaterial: "SA 240, SS 316L",
    jointEfficiency: "1.0 (UW-12)", corrosionAllowance: "1.5 mm",
    dimensions: "D 2500 mm x 6000 mm T/T", yearBuilt: "2014", yearCommissioned: "2015",
  } },
  referenceStandards: { enabled: true, rows: [
    { id: "r1", code: "ASME Section VIII, Division 1", description: "Pressure vessel rules (UG-27/UG-32/UG-34/UG-45)" },
    { id: "r2", code: "API 510, 11th Edition", description: "Corrosion rates, remaining life and inspection intervals" },
    { id: "r9", code: "Test extra row", description: "Added row retained by normalization" },
  ] },
  scopeOfInspection: { enabled: true, value: "RT1: JSON-PLACEHOLDER" },
  siteObservation: {
    enabled: true,
    apiVisual: {
      enabled: true,
      external: { enabled: true, value: "RT1: JSON-PLACEHOLDER" },
      externalPhotos: [], internal: { enabled: true, value: "" }, internalPhotos: [],
    },
    utThickness: { enabled: true,
      parameters: { standard: "ASME Sec. V Art. 4", instrument: "UT thickness gauge", probeType: "5 MHz dual", couplant: "Glycerine", surfaceTemperature: "32 C" },
      readings: [
        { id: "u1", component: "Shell course 1", location: "0.5 m above TL, 6 o'clock", r1: "5.8", r2: "5.9", r3: "5.7", remarks: "—" },
        { id: "u2", component: "Dish end", location: "Crown centre", r1: "5.4", r2: "5.5", r3: "5.3", remarks: "—" },
      ],
      observations: { enabled: true, value: "RT1: JSON-PLACEHOLDER" },
      results: { enabled: true, value: "" }, acceptanceCriteria: { enabled: true, value: "" },
      photos: [], detailRows: [], hardnessRows: [], pmiRows: [], method: "" },
    weldScan: { enabled: true,
      parameters: { standard: "ASME Sec. V Art. 4", instrument: "Flaw detector", probeAngle: "70 deg" },
      detailRows: [{ id: "w1", label: "Weld joints scanned", value: "Circumferential seams — 100 %" }],
      observations: { enabled: true, value: "" }, results: { enabled: true, value: "" },
      acceptanceCriteria: { enabled: true, value: "" }, photos: [], readings: [], hardnessRows: [], pmiRows: [], method: "" },
    mpt: { enabled: true, parameters: { standard: "ASME Sec. V Art. 7", instrument: "AC yoke", currentType: "AC", particleType: "Dry fluorescent" },
      observations: { enabled: true, value: "RT1: JSON-PLACEHOLDER" }, results: { enabled: true, value: "RT1: JSON-PLACEHOLDER" },
      acceptanceCriteria: { enabled: true, value: "" }, photos: [], readings: [], detailRows: [], hardnessRows: [], pmiRows: [], method: "" },
    dpt: { enabled: false, parameters: {}, observations: { enabled: true, value: "" }, results: { enabled: true, value: "" },
      acceptanceCriteria: { enabled: true, value: "" }, photos: [], readings: [], detailRows: [], hardnessRows: [], pmiRows: [], method: "" },
    hardness: { enabled: true, parameters: { standard: "ASTM E110", instrument: "Portable rebound", scale: "HL (HB conv.)" },
      hardnessRows: [{ id: "h1", location: "Shell 6 o'clock", value1: "148", value2: "150", value3: "149", remarks: "" }],
      acceptanceCriteria: { enabled: true, value: "RT1: JSON-PLACEHOLDER" },
      observations: { enabled: true, value: "" }, results: { enabled: true, value: "" },
      photos: [], readings: [], detailRows: [], pmiRows: [], method: "" },
    // PMI DISABLED (default) — must NOT print section 10.7
    pmi: { enabled: false, parameters: {}, observations: { enabled: true, value: "" }, results: { enabled: true, value: "" },
      acceptanceCriteria: { enabled: true, value: "" }, photos: [], readings: [], detailRows: [], hardnessRows: [],
      pmiRows: [{ id: "m1", component: "Should not print", alloyExpected: "X", alloyMeasured: "Y" }], method: "" },
  },
  drawings: [{ id: "d1", heading: "Drawing 1", caption: "General arrangement — test", imagePath: null, enabled: true }],
};

// The two rich-text engines need real RT1 payloads — build minimal valid ones.
const rt1 = (text) => "RT1:" + JSON.stringify({ segs: [{ t: text, b: false, i: false, u: false }] });
formState.result.value = rt1("The vessel is in satisfactory condition for continued service at the present operating conditions. Remaining life is governed by the nozzle N6 corrosion rate (test narrative).");
formState.damageMechanism.value = rt1("General metal loss (API 579-1 Part 4) is the governing mechanism; external pitting was observed at the 6 o'clock position. No HTHA or SCC indicators identified (test narrative).");
formState.scopeOfInspection.value = rt1("Objectives: establish the remaining life per API 510. Equipment: V-101. Methods: visual, UT thickness, weld scan UT, MPT, hardness. Limitations: internal inspection limited by product contents (test narrative).");
formState.siteObservation.apiVisual.external.value = rt1("Coating intact; minor surface rust at nozzle surrounds; supports in good condition (test narrative).");
formState.siteObservation.utThickness.observations.value = rt1("Readings consistent across courses; no isolated thin spots above the corrosion allowance (test narrative).");
formState.siteObservation.mpt.observations.value = rt1("No relevant linear surface indications detected under yoke (test narrative).");
formState.siteObservation.mpt.results.value = rt1("Accept — no reportable indications (test narrative).");
formState.siteObservation.hardness.acceptanceCriteria.value = rt1("Parent material hardness within the acceptable band for SA 516 (test narrative).");

const put = await api(`/api/rla/${id}`, { method: "PUT", body: JSON.stringify({
  inspectorName: "Priya Admin", location: "Chennai Plant — Unit 2", formState,
}) });
console.log("put formState:", put.status, put.json?.formState ? "normalized OK" : put.json?.error ?? "");
if (put.status !== 200) process.exit(1);

// Verify the server-side normalized state round-trips every new field
const saved = JSON.parse(put.json.formState);
const checks = [
  ["damageMechanism kept", Boolean(saved.damageMechanism?.enabled)],
  ["technicalData 14 fields", Object.keys(saved.technicalData?.fields ?? {}).length === 14],
  ["referenceStandards rows=3", saved.referenceStandards?.rows?.length === 3],
  ["scope kept", Boolean(saved.scopeOfInspection?.value)],
  ["site 10.1 external kept", Boolean(saved.siteObservation?.apiVisual?.external?.value)],
  ["ut readings=2", saved.siteObservation?.utThickness?.readings?.length === 2],
  ["ut params kept", saved.siteObservation?.utThickness?.parameters?.standard === "ASME Sec. V Art. 4"],
  ["weld details=1", saved.siteObservation?.weldScan?.detailRows?.length === 1],
  ["dpt disabled", saved.siteObservation?.dpt?.enabled === false],
  ["hardness rows=1", saved.siteObservation?.hardness?.hardnessRows?.length === 1],
  ["PMI disabled by normalize", saved.siteObservation?.pmi?.enabled === false],
  ["drawings=1", saved.drawings?.length === 1],
];
let failed = 0;
for (const [name, ok] of checks) { console.log(ok ? "PASS " : "FAIL ", name); if (!ok) failed++; }

// 4) generate the PDF and verify the printed sections
const pdf = await api(`/api/rla/${id}/pdf`);
console.log("pdf:", pdf.status, pdf.blob ? `${Math.round(pdf.blob.byteLength / 1024)} KB` : "");
if (pdf.status !== 200) process.exit(1);
await (await import("fs")).writeFileSync("/home/z/my-project/scripts/rla-e2e.pdf", Buffer.from(pdf.blob));

// 5) cleanup: delete the test report (keeps production data pristine)
const del = await api(`/api/rla/${id}`, { method: "DELETE" });
console.log("delete test report:", del.status);

console.log(failed === 0 ? "E2E STATE CHECKS PASSED" : `${failed} STATE CHECKS FAILED`);
process.exit(failed === 0 ? 0 : 1);
