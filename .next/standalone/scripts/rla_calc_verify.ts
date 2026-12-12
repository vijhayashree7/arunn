// Verify the RLA calculation engine against the two client references:
//   1. "RLA Calculation Software.pdf" §4 sample (MPa inputs):
//      D=2000, P=0.5 MPa, S=120 MPa, E=1, L=2000, r=120, CA=1.5,
//      tactual=10, CR=0.20 → M=1.7706, shell 4.177, 2:1 4.168,
//      torispherical 7.381, hemispherical 2.084, RL 29.11/29.16/13.10/39.58.
//   2. "RLA Calculation.xlsx" workbook case (P=2 kg/cm², S=16680 psi):
//      shell treq 2.1335, torispherical dish (L=2500, r=250) 3.2840,
//      nozzle (tb3=3.22) 2.1335, rates 0.042857/0.085714/0.068571,
//      RL 83.219 / 24.687 / 15.553, next dates.
// Tolerance 0.2 % (the workbook rounds kg/cm²→psi at 14.22; the engine uses
// the exact constant 0.0980665 MPa — differences stay well inside 0.2 %).
import {
  computeRla,
  pressureToMpa,
  type RlaCalcInput,
} from "../src/lib/rla-calculations";

let failures = 0;
function expect(label: string, actual: number | null | undefined, expected: number, tolPct = 0.2) {
  const ok = actual !== null && actual !== undefined && Number.isFinite(actual)
    && Math.abs(actual - expected) <= (Math.abs(expected) * tolPct) / 100;
  console.log(`${ok ? "PASS" : "FAIL"}  ${label}: got ${actual?.toFixed(4)} expected ${expected}`);
  if (!ok) failures++;
}

function expectNear(label: string, actual: number | null | undefined, expected: number, tolPct = 0.2) {
  expect(label, actual, expected, tolPct);
}

const BASE = {
  vesselOrientation: "HORIZONTAL" as const,
  jointEfficiency: "1",
  corrosionAllowance: "1.5",
  shellMoc: "", headMoc: "", nozzleMoc: "",
  shellDesignThicknessMm: "10",
  dishDesignThicknessMm: "10",
  nozzles: [],
  readingsShell: { tInitial: "10.6", tPrevious: "10.3", tActual: "10", intervalLt: "3", intervalSt: "1.5" },
  readingsDish: { tInitial: "10.6", tPrevious: "10.3", tActual: "10", intervalLt: "3", intervalSt: "1.5" },
};

console.log("══ 1. PDF §4 sample — torispherical (general formula path) ══");
{
  const r = computeRla({
    ...BASE,
    headType: "TORI_GENERAL",
    designPressure: "0.5", pressureUnit: "MPa",
    allowableStress: "120", stressUnit: "MPa",
    shellDiameterMm: "2000",
    dishDiameterMm: "2000",
    dishCrownRadiusMm: "2000",
    dishKnuckleRadiusMm: "120",
    corrosionAllowance: "1.5",
    readingsShell: { tInitial: "10.6", tPrevious: "10.3", tActual: "10", intervalLt: "3", intervalSt: "1.5" },
    readingsDish: { tInitial: "10.6", tPrevious: "10.3", tActual: "10", intervalLt: "3", intervalSt: "1.5" },
  }, "2026-09-25");
  expectNear("M factor", r.mFactor, 1.7706, 0.05);
  expectNear("shell treq (4.177)", r.shell?.tRequired, 4.177, 0.05);
  expectNear("shell RL (29.11)", r.shell?.remainingLife, 29.11, 0.1);
  expectNear("dish treq general torispherical = 0.885PL/(SE-0.1P) (7.381)", r.dish?.tRequired, 7.381, 0.05);
  expectNear("dish RL (13.10)", r.dish?.remainingLife, 13.10, 0.1);
  console.log(`   internal interval: ${r.summary?.internalIntervalYears} · external: ${r.summary?.externalIntervalYears}`);
  console.log(`   next internal due: ${r.summaryExtra?.nextInternalDue} · external: ${r.summaryExtra?.nextExternalDue}`);
}

console.log("══ 1b. PDF §4 sample — the four PDF table formulas directly ══");
{
  // Same inputs, checking each head formula on the DISH component:
  const mk = (headType: RlaCalcInput["headType"]) => computeRla({
    ...BASE, headType,
    designPressure: "0.5", pressureUnit: "MPa",
    allowableStress: "120", stressUnit: "MPa",
    shellDiameterMm: "2000", dishDiameterMm: "2000",
    dishCrownRadiusMm: "2000", dishKnuckleRadiusMm: "120",
    corrosionAllowance: "0", // the PDF sample table is pressure-only
    readingsShell: { tInitial: "10.6", tPrevious: "10.3", tActual: "10", intervalLt: "3", intervalSt: "1.5" },
    readingsDish: { tInitial: "10.6", tPrevious: "10.3", tActual: "10", intervalLt: "3", intervalSt: "1.5" },
  }, "2026-09-25");
  expectNear("shell treq (4.177)", mk("ELL_2_1").shell?.tRequired, 4.177, 0.05);
  expectNear("2:1 ellipsoidal (4.168)", mk("ELL_2_1").dish?.tRequired, 4.168, 0.05);
  expectNear("standard torispherical (7.381)", mk("TORI_STANDARD").dish?.tRequired, 7.381, 0.05);
  // General torispherical (M-factor formula): the PDF sample's 7.381 comes
  // from the STANDARD formula; the general path with L=2000, r=120 gives
  // M=1.7706 → t = 0.5·2000·1.7706/(2·120−0.1) = 7.381 — same number here.
  expectNear("general torispherical (7.381)", mk("TORI_GENERAL").dish?.tRequired, 7.381, 0.05);
  expectNear("hemispherical (2.084, L = D/2)", mk("HEMISPHERICAL").dish?.tRequired, 2.084, 0.05);
}

console.log("══ 2. Excel workbook case ══");
{
  const r = computeRla({
    ...BASE,
    headType: "TORI_GENERAL",
    designPressure: "2", pressureUnit: "KGF_CM2",
    allowableStress: "16680", stressUnit: "PSI",
    corrosionAllowance: "0",
    shellDiameterMm: "2500",
    dishDiameterMm: "2500",
    dishCrownRadiusMm: "2500",
    dishKnuckleRadiusMm: "250",
    shellDesignThicknessMm: "6",
    dishDesignThicknessMm: "6",
    nozzles: [{
      id: "n1",
      label: "N6 (Bottom Outlet, OD 1.5\")",
      odMm: "48.3",
      designThickness: "3.68",
      tb3: "3.22",
      tb2: "0",
      readings: { tInitial: "3.68", tPrevious: "3.68", tActual: "3.2", intervalLt: "7", intervalSt: "7" },
    }],
    readingsShell: { tInitial: "6", tPrevious: "6", tActual: "5.7", intervalLt: "7", intervalSt: "7" },
    readingsDish: { tInitial: "6", tPrevious: "6", tActual: "5.4", intervalLt: "7", intervalSt: "7" },
  }, "2026-09-25");
  expectNear("shell treq (2.1335)", r.shell?.tRequired, 2.1335, 0.2);
  expectNear("dish M factor (1.5406)", r.mFactor, 1.5406, 0.05);
  expectNear("dish treq (3.2840)", r.dish?.tRequired, 3.2840, 0.2);
  expectNear("nozzle treq via UG-45 chain (2.1335)", r.nozzles[0]?.tRequired, 2.1335, 0.2);
  expectNear("shell CR (0.042857)", r.shell?.rate, 0.042857, 0.2);
  expectNear("dish CR (0.085714)", r.dish?.rate, 0.085714, 0.2);
  expectNear("nozzle CR (0.068571)", r.nozzles[0]?.rate, 0.068571, 0.2);
  expectNear("shell RL (83.219)", r.shell?.remainingLife, 83.219, 0.2);
  expectNear("dish RL (24.687)", r.dish?.remainingLife, 24.687, 0.2);
  expectNear("nozzle RL (15.553)", r.nozzles[0]?.remainingLife, 15.553, 0.2);
  expectNear("shell half life (41.61)", r.shell?.halfLife, 41.61, 0.2);
  console.log(`   governing: ${r.summary?.governing} · internal ${r.summary?.internalIntervalYears} y · external ${r.summary?.externalIntervalYears} y`);
  console.log(`   next internal due: ${r.summaryExtra?.nextInternalDue} · next external due: ${r.summaryExtra?.nextExternalDue}`);
  if (r.errors.length) console.log("   errors:", r.errors);
}

console.log("══ 3. Unit conversions ══");
expectNear("2 kg/cm² → MPa", pressureToMpa(2, "KGF_CM2"), 0.196133, 0.02);
expectNear("16680 psi → MPa", pressureToMpa(16680, "PSI"), 115.005, 0.02);

console.log("══ 4. Incomplete-data behaviour (no silent assumptions) ══");
{
  const r = computeRla({
    ...BASE, headType: "ELL_2_1",
    designPressure: "", pressureUnit: "MPa",
    allowableStress: "", stressUnit: "MPa",
    jointEfficiency: "", corrosionAllowance: "",
    shellDiameterMm: "", dishDiameterMm: "",
    readingsShell: { tInitial: "", tPrevious: "", tActual: "", intervalLt: "", intervalSt: "" },
    readingsDish: { tInitial: "", tPrevious: "", tActual: "", intervalLt: "", intervalSt: "" },
    nozzles: [{ id: "n1", label: "N1", odMm: "", designThickness: "", tb3: "", tb2: "", readings: { tInitial: "", tPrevious: "", tActual: "", intervalLt: "", intervalSt: "" } }],
  }, "2026-09-25");
  console.log(`   ok=${r.ok} errors=${r.errors.length} warnings=${r.warnings.length}`);
  console.log(`   shell computed: ${r.shell?.tRequired ?? "null"} (must be null)`);
  if (!r.ok && r.errors.length >= 6 && r.shell === null) console.log("PASS  incomplete inputs produce validation messages, no silent numbers");
  else { console.log("FAIL  incomplete-data behaviour"); failures++; }
  for (const e of r.errors.slice(0, 4)) console.log(`   · ${e}`);
}

console.log("══ 5. Flat / conical / general-ellipsoidal require their factors ══");
{
  const base = {
    ...BASE, headType: "FLAT" as const,
    designPressure: "0.5", pressureUnit: "MPa", allowableStress: "120", stressUnit: "MPa",
    shellDiameterMm: "2000", dishDiameterMm: "2000",
    corrosionAllowance: "0",
    readingsShell: { tInitial: "10.6", tPrevious: "10.3", tActual: "10", intervalLt: "3", intervalSt: "1.5" },
    readingsDish: { tInitial: "10.6", tPrevious: "10.3", tActual: "10", intervalLt: "3", intervalSt: "1.5" },
  };
  const noC = computeRla(base, "2026-09-25");
  const missing = noC.errors.some((e) => e.includes("Flat head: design factor C"));
  console.log(`${missing ? "PASS" : "FAIL"}  flat head without C reports a validation message`);
  if (!missing) failures++;
  const withC = computeRla({ ...base, dishFlatC: "0.22" }, "2026-09-25");
  // UG-34: t = d·√(C·P/(S·E)) = 2000·√(0.22·0.5/120) = 2000·0.030276 = 60.55
  expectNear("flat head treq (C=0.22 → 60.55)", withC.dish?.tRequired, 60.55, 0.05);

  const cone = computeRla({ ...base, headType: "CONICAL", dishApexAngleDeg: "30" }, "2026-09-25");
  // UG-32(g): t = 0.5·2000/(2·cos30°·(120−0.3)) = 1000/(1.7320508·119.7) = 4.826
  expectNear("conical 30° treq (4.826)", cone.dish?.tRequired, 4.826, 0.1);

  const ell = computeRla({ ...base, headType: "ELL_GENERAL", dishEllipsoidK: "1.54" }, "2026-09-25");
  // t = 1.54·0.5·2000/(2·120−0.1) = 1540/239.9 = 6.419
  expectNear("general ellipsoidal K=1.54 treq (6.419)", ell.dish?.tRequired, 6.419, 0.05);
}

console.log(failures === 0 ? "\nALL RLA CALCULATION CHECKS PASSED" : `\nFAILURES: ${failures}`);
process.exit(failures === 0 ? 0 : 1);
