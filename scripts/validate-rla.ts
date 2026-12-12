// Validate the ArunTech RLA engine against the two client-supplied references:
//  1. "RLA Calculation.xlsx" worked example (Common / CR & RL_Shell / Dishend /
//     Nozzle / E-Torispehrical sheets, asset 334-ST16)
//  2. "RLA Calculation Software.pdf" §4 sample (D=2000, P=0.5 MPa, S=120 MPa)
// Run: npx tsx /home/z/my-project/scripts/validate-rla.ts
import {
  computeRla,
  fmt,
  type RlaCalcInput,
} from "/home/z/my-project/Arun-Tech/src/lib/rla-calculations";

let failures = 0;
function check(name: string, got: number | null, want: number, tol: number) {
  const ok = got !== null && Math.abs(got - want) <= tol;
  if (!ok) failures += 1;
  console.log(
    `${ok ? "PASS" : "FAIL"}  ${name}: got ${got === null ? "null" : fmt(got, 4)}  expected ≈ ${want} (±${tol})`,
  );
}

const base: RlaCalcInput = {
  vesselOrientation: "HORIZONTAL",
  headType: "TORI_GENERAL", // workbook dishend = 10% torispherical → general with L=2500, r=250
  designPressure: "2", pressureUnit: "KGF_CM2", // workbook: 2 kg/cm² → Common!B5 = 28.44 psi
  allowableStress: "16680", stressUnit: "PSI",
  jointEfficiency: "1", corrosionAllowance: "0",
  shellMoc: "SA 240, SS316L", headMoc: "SA 240, SS316L", nozzleMoc: "SA 312, TP316L",
  shellDiameterMm: "2500", shellDesignThicknessMm: "6",
  readingsShell: { tInitial: "6", tPrevious: "6", tActual: "5.7", intervalLt: "7", intervalSt: "7" },
  dishDiameterMm: "2500", dishCrownRadiusMm: "2500", dishKnuckleRadiusMm: "250",
  dishEllipsoidK: "", dishFlatC: "", dishApexAngleDeg: "", dishDesignThicknessMm: "6",
  readingsDish: { tInitial: "6", tPrevious: "6", tActual: "5.4", intervalLt: "7", intervalSt: "7" },
  nozzles: [
    {
      id: "n6", label: "N6 (Bottom Outlet)", odMm: "48.3", designThickness: "3.68",
      tb3: "3.22", tb2: "0",
      readings: { tInitial: "3.68", tPrevious: "3.68", tActual: "3.2", intervalLt: "7", intervalSt: "7" },
    },
  ],
};

console.log("════ 1. Excel workbook example — asset 334-ST16 ════");
const r1 = computeRla(base, "2026-09-25");
console.log("errors:", r1.errors);
console.log("warnings:", r1.warnings);
// Common!B11 / C50 → 2.1335 (psi-based shell treq)
check("Shell treq (Common!B11)", r1.shell?.tRequired ?? null, 2.1335, 0.001);
// Common!B22 → 2.1317 is the (2SE−0.2P) dish variant — informational
// E-Torispherical!B8 → M = 1.5406
check("Torispherical M factor", r1.mFactor, 1.540569, 0.0001);
// E-Torispherical!B13 → 3.2840
check("Dishend treq (E-Torispehrical!B13)", r1.dish?.tRequired ?? null, 3.283968, 0.001);
// CR & RL_Shell!E28 → 0.042857
check("Shell CR(LT)", r1.shell?.rateLt ?? null, 0.042857, 0.0001);
// CR & RL_Shell!E42 → 83.2189 ; I42/2 → 41.6094
check("Shell RL", r1.shell?.remainingLife ?? null, 83.2189, 0.05); // Excel rounds 2 kg/cm²→28.44 psi (×14.22); engine uses the exact 0.0980665 MPa constant
check("Shell ½RL", r1.shell?.halfLife ?? null, 41.6094, 0.01);
// Dishend!E28 → 0.085714 ; E42 → 24.687 ; I39 → 12.3435
check("Dishend CR(LT)", r1.dish?.rateLt ?? null, 0.085714, 0.0001);
check("Dishend RL", r1.dish?.remainingLife ?? null, 24.6870, 0.01);
check("Dishend ½RL", r1.dish?.halfLife ?? null, 12.3435, 0.01);
// Nozzle!E28 → 0.068571 ; E42 → 15.5535
const n6 = r1.nozzles[0];
check("Nozzle CR(LT)", n6?.rateLt ?? null, 0.068571, 0.0001);
check("Nozzle RL", n6?.remainingLife ?? null, 15.5535, 0.01);
// Common!C42 → tn = 0.03569 (reference nozzle-neck thickness)
check("Nozzle tn (Common!C42)", n6?.tnPressure ?? null, 0.035690, 0.0005);
// Common!C41 → Di = 48.3 − 2×3.2 = 41.9
check("Nozzle corroded Di", n6?.corrodedDi ?? null, 41.9, 0.001);
// Summary sheet governs on the smallest ½RL → nozzle 7.78 → internal interval = min(7.78, 10) = 7.78
check("Governing ½RL (nozzle)", r1.summary?.governingHalfLife ?? null, 7.7767, 0.01);
console.log("governing component:", r1.summary?.governing);
console.log("next internal due:", r1.summaryExtra?.nextInternalDue, "| next external due:", r1.summaryExtra?.nextExternalDue);

console.log("\n════ 2. RLA Calculation Software.pdf §4 sample ════");
// D=2000, P=0.5 MPa, S=120 MPa, E=1, L=2000, r=120, CA=1.5, tactual=10, CR=0.20
const mk = (headType: RlaCalcInput["headType"], extra?: Partial<RlaCalcInput>): RlaCalcInput => ({
  ...base,
  headType,
  designPressure: "0.5", pressureUnit: "MPa",
  allowableStress: "120", stressUnit: "MPa",
  corrosionAllowance: "1.5",
  shellDiameterMm: "2000",
  dishDiameterMm: "2000", dishCrownRadiusMm: "2000", dishKnuckleRadiusMm: "120",
  readingsShell: { tInitial: "10.2", tPrevious: "", tActual: "10", intervalLt: "1", intervalSt: "" },
  readingsDish: { tInitial: "10.2", tPrevious: "", tActual: "10", intervalLt: "1", intervalSt: "" },
  nozzles: [],
  ...extra,
});
const pdfShell = computeRla(mk("ELL_2_1"), "2026-01-01");
check("PDF sample: shell tmin (4.177)", pdfShell.shell?.tRequired ?? null, 4.1771, 0.001);
check("PDF sample: 2:1 ellipsoidal tmin (4.168)", pdfShell.dish?.tRequired ?? null, 4.1676, 0.001);
const pdfTori = computeRla(mk("TORI_GENERAL"), { dishCrownRadiusMm: "2000", dishKnuckleRadiusMm: "120" });
check("PDF sample: torispherical M (1.7706)", pdfTori.mFactor, 1.7706, 0.001);
check("PDF sample: torispherical tmin (7.381)", pdfTori.dish?.tRequired ?? null, 7.381, 0.01);
const pdfHemi = computeRla(mk("HEMISPHERICAL"));
check("PDF sample: hemispherical tmin (2.084)", pdfHemi.dish?.tRequired ?? null, 2.084, 0.01);
const pdfStd = computeRla(mk("TORI_STANDARD"), { dishKnuckleRadiusMm: "120" });
// 0.885·P·L/(S·E−0.1·P) = 0.885×0.5×2000/(120−0.05) = 7.3756
check("Standard torispherical formula (0.885PL/(SE−0.1P))", pdfStd.dish?.tRequired ?? null, 7.3756, 0.01);
const pdfFlat = computeRla(mk("FLAT", { dishFlatC: "0.2" }), "2026-01-01");
// UG-34: d√(CP/SE) = 2000×√(0.2×0.5/120) = 2000×0.028868 = 57.735
check("Flat head tmin (UG-34, C=0.2)", pdfFlat.dish?.tRequired ?? null, 57.735, 0.01);
const pdfCon = computeRla(mk("CONICAL", { dishApexAngleDeg: "30" }), "2026-01-01");
// UG-32(g): P·D/(2·cosα·(SE−0.6P)) = 0.5×2000/(2×0.8660×119.7) = 4.819
check("Conical head tmin (UG-32(g), α=30°)", pdfCon.dish?.tRequired ?? null, 4.819, 0.01);
const pdfEll = computeRla(mk("ELL_GENERAL", { dishEllipsoidK: "0.75" }), "2026-01-01");
check("General ellipsoidal (K=0.75)", pdfEll.dish?.tRequired ?? null, (0.75 * 0.5 * 2000) / (2 * 120 - 0.1), 0.01);

console.log("\n════ 3. Validation / edge-case handling ════");
const bad = computeRla(
  { ...base, designPressure: "", allowableStress: "", shellDiameterMm: "", corrosionAllowance: "", nozzles: [] },
  "2026-01-01",
);
console.log("empty-input errors:", bad.errors.length, "| ok flag:", bad.ok);
if (bad.errors.length < 3) { failures += 1; console.log("FAIL  expected ≥3 blocking errors for empty inputs"); }
if (bad.warnings.some((w) => w.includes("Corrosion allowance"))) {
  console.log("PASS  empty corrosion allowance flagged with a warning");
} else {
  failures += 1; console.log("FAIL  empty corrosion allowance silently treated as 0");
}
const zeroCr = computeRla(
  { ...base, nozzles: [], readingsShell: { tInitial: "5.7", tPrevious: "", tActual: "5.7", intervalLt: "7", intervalSt: "" } },
  "2026-01-01",
);
console.log("zero-corrosion warnings:", zeroCr.warnings.filter((w) => w.includes("remaining life")).length > 0 ? "present (rate ≤ 0 flagged)" : "MISSING");
if (zeroCr.shell?.rate !== null && zeroCr.shell !== null && (zeroCr.shell.rate ?? 1) <= 0) {
  if (zeroCr.shell.remainingLife !== null) { failures += 1; console.log("FAIL  zero CR must not produce a remaining life"); }
  else console.log("PASS  zero CR produces no misleading remaining life");
}

console.log(failures === 0 ? "\nALL CHECKS PASSED" : `\n${failures} CHECK(S) FAILED`);
process.exit(failures === 0 ? 0 : 1);
