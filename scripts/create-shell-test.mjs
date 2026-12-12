// Create the dedicated RLA shell-calculation TEST report and fill the
// section 4.1 inputs (test values only — clearly labelled, Draft state).
const ADMIN = "cmvoyxxdn0000sx4ao65tzrsp";
const BASE = "http://localhost:3000";

// Reuse the client/plant of RLE-TEST-001 so no master data is created.
const ref = await fetch(`${BASE}/api/pipeline-inspections/cmxitkj620001qxag7cqihgs8`, {
  headers: { Authorization: `Bearer ${ADMIN}` },
}).then((r) => r.json());
const clientId = ref.clientId;
const plantId = ref.plantId;

const createRes = await fetch(`${BASE}/api/pipeline-inspections`, {
  method: "POST",
  headers: { "Content-Type": "application/json", Authorization: `Bearer ${ADMIN}` },
  body: JSON.stringify({
    reportNumber: "RLA-SHELL-TEST",
    reportType: "RLE",
    equipmentType: "RLE",
    clientId,
    plantId,
    vesselOrientation: "VERTICAL",
  }),
});
const created = await createRes.json();
if (!created.id) {
  console.log("CREATE FAILED:", createRes.status, JSON.stringify(created).slice(0, 200));
  process.exit(1);
}
console.log("created:", created.id);

const shellBlob = {
  design: {
    shellDiameter: "1000",
    shellThickness: "8.10",
    designPressure: "1.6",
    allowableStress: "138",
    jointEfficiency: "0.85",
    corrosionAllowance: "1.5",
  },
  lt: { referenceDate: "2020-06-01", referenceThickness: "9.50", currentDate: "2026-06-01", currentThickness: "8.10" },
  st: { referenceDate: "2024-06-01", referenceThickness: "8.60", currentDate: "2026-06-01", currentThickness: "8.10" },
  rateSelection: "LT",
  actualThickness: "8.10",
  nextInspectionOverride: "",
};
const putRes = await fetch(`${BASE}/api/pipeline-inspections/${created.id}`, {
  method: "PUT",
  headers: { "Content-Type": "application/json", Authorization: `Bearer ${ADMIN}` },
  body: JSON.stringify({ rlaShellCalc: JSON.stringify(shellBlob), inspectionArea: "RLA section 4.1 verification — test report" }),
});
const putJson = await putRes.json();
console.log("PUT:", putRes.status, putJson.ok ? "ok" : JSON.stringify(putJson).slice(0, 150));
console.log("TEST-ID:", created.id);
