// ─── Vacuum Box Testing (VBT) — form-state model ───
//
// Sixth main report module (alongside Piping / Vessel / Tank / Metro / VBT).
// Fully independent storage: the VbtInspection table holds only the report
// identity + workflow columns; ALL report content lives in the `formState`
// JSON column (plain strings/numbers inside, never executable content) —
// the same storage model MetroInspection uses.
//
// Content model follows the client's reference report
// "Tank Vacuum Box Test Report – May 2025":
//   1. TEST RESULTS                       (rich text)
//   2. OBSERVATIONS                       (rich text)
//   3. TEST PARAMETERS                    (joint/weld rows + parameter fields)
//   4. TANK TECHNICAL DETAILS             (14 editable fields)
//   5. REFERENCE STANDARDS                (editable rows — the reference's
//                                          seven standards are part of the
//                                          report FORMAT, prefilled)
//   6. LIST OF INSPECTION ACTIVITIES      (editable rows — the reference's
//                                          two activities prefilled)
//   7. TANK BOTTOM PLATE DRAWING          (single image, category DRAWING)
//   8. VACUUM BOX TEST PHOTOGRAPHS        (gallery, category INSPECTION)
//   9. CALIBRATION CERTIFICATE            (gallery, category CERTIFICATE)
// Cover: header band, report no / date, tank block, title, 3-signatory
// sign-off table (name / designation / signature / date).

export const VBT_REPORT_TYPE = "VBT" as const;
export type VbtReportType = typeof VBT_REPORT_TYPE;
export const VBT_TYPES: VbtReportType[] = [VBT_REPORT_TYPE];

// Part 2 — the report title is ONLY "VACUUM BOX TESTING" (front page and
// any display usage). The previous long wording "Tank Bottom Plate Weld
// Inspection by Vacuum Box Testing (VBT)" is fully removed.
export const VBT_REPORT_TITLE = "VACUUM BOX TESTING";
export const VBT_HEADER_TEST_LABEL = "VACUUM BOX TEST";
export const VBT_HEADER_REPORT_LABEL = "INSPECTION REPORT";

// ─── Fixed dropdown option lists (from the reference format) ───
export const VBT_LOCATION_OPTIONS = ["Sketch Plates", "Annular Plates", "Corner Joint"];
export const VBT_JOINT_OPTIONS = ["Butt Joint", "Lap Joint", "Corner Joint"];
export const VBT_WELD_OPTIONS = ["Butt Weld", "Fillet Weld"];
export const VBT_VACUUM_BOX_TYPE_OPTIONS = ["Flat Type", "Corner Type"];
export const VBT_TEST_MEDIUM_OPTIONS = ["Detergent Liquid", "Water", "Soap Solution"];
export const VBT_ACCEPTANCE_OPTIONS = ["No Bubbles accepted"];
// Type of Construction — the ONLY predefined option is "Above Ground
// Vertical Type"; "Custom" is the second choice (rendered by VbtSelect's
// customLabel, which opens a text input so the user can type their own
// construction type). The actual typed value is stored in
// technical.typeOfConstruction and printed verbatim in the review screen
// and PDF. No other predefined options exist.
export const VBT_TYPE_OF_CONSTRUCTION_OPTIONS = [
  "Above Ground Vertical Type",
];

// ─── Reference Standards — prefilled from the reference (pages 4-5) ───
// These are the report format's standing reference documents, not
// inspection data. The rows stay fully editable and addable.
export const VBT_DEFAULT_STANDARDS: Array<{ code: string; description: string }> = [
  { code: "ASME V", description: "Non-Destructive Examination" },
  { code: "API Std. 650", description: "Welded Steel Tanks for Oil Storage" },
  { code: "API Std. 620", description: "Welded Steel Storage Tanks" },
  { code: "API Std. 653", description: "Inspection And Repair of Storage Tanks" },
  { code: "EEMUA Std. 154", description: "Guidance to owners on demolition of Vertical steel Storage Tanks" },
  { code: "EEMUA Std. 159", description: "Guide to the Inspection, Maintenance and repair of Above ground vertical cylindrical steel storage tanks" },
  { code: "QF 71085", description: "Leak Test report\nManufacturer’s Operations Manual" },
];

// ─── List of Inspection Activities — prefilled from the reference (page 5) ───
export const VBT_DEFAULT_ACTIVITIES: string[] = ["Visual Inspection", "Vacuum Box Test"];

// ─── Sign-off (cover page, 3 columns) ───
export interface VbtSignatory {
  name: string;
  designation: string;
  date: string;
}

// ─── Joint / weld rows (Test Locations block of the Test Parameters table) ───
// Contiguous rows sharing the same location are drawn as ONE grouped row in
// the PDF (location cell + joint/weld cells spanning the group), reproducing
// the reference's multi-line cells.
export interface VbtJointWeldRow {
  id: string;
  location: string; // Sketch Plates | Annular Plates | Corner Joint | custom
  joint: string;    // Butt Joint | Lap Joint | Corner Joint | custom
  weld: string;     // Butt Weld | Fillet Weld | custom
}

// ─── Tank Technical Details (page 4 of the reference) ───
export interface VbtTechnicalDetails {
  item: string;
  tankNo: string;
  tankDescription: string;
  tankDiameter: string;
  tankHeight: string;
  capacity: string;
  material: string;
  bottomPlateThickness: string;
  noOfAnnularPlates: string;
  noOfSketchPlates: string;
  noOfWeldsForFlatTest: string;
  totalLengthOfWeldsFlat: string;
  totalLengthOfWeldsCorner: string;
  typeOfConstruction: string;
}

export interface VbtFormState {
  // Tank block — cover band + every body-page header.
  tankName: string;
  tankNo: string;
  unit: string;

  // Cover sign-off: Prepared By / Reviewed By / Approved By.
  signPrepared: VbtSignatory;
  signReviewed: VbtSignatory;
  signApproved: VbtSignatory;

  // 1. TEST RESULTS / 2. OBSERVATIONS — rich text (RT1 format, same as the
  // Piping/Vessel/Tank narrative fields; plain text renders as-is).
  results: string;
  observations: string;

  // 3. TEST PARAMETERS
  jointWeldRows: VbtJointWeldRow[];
  typeOfVacuumBoxUsed: string;
  testPressure: string;
  testMedium: string;
  testSurfaceTemperature: string;
  durationOfTest: string;
  vacuumBoxFlatSerial: string;
  vacuumBoxFlatCalDue: string;
  vacuumBoxCornerSerial: string;
  vacuumBoxCornerCalDue: string;
  pressureGaugeSerialNo: string;
  pressureGaugeCalDue: string;
  acceptanceCriteria: string;

  // 4. TANK TECHNICAL DETAILS
  technical: VbtTechnicalDetails;

  // 5. REFERENCE STANDARDS (editable, addable)
  standards: Array<{ id: string; code: string; description: string }>;

  // 6. LIST OF INSPECTION ACTIVITIES (editable, addable)
  activities: Array<{ id: string; label: string }>;

  // ── "User actually engaged this table" flags (empty-section hiding) ──
  // The standards and activities tables ship PREFILLED with the reference
  // format's standing content. A report whose tables were never touched
  // must not print them (the client requirement: tables with no entered
  // values are hidden from the report/PDF), so any add / edit / remove in
  // the form flips the flag to true and the section prints whole. Legacy
  // reports saved before the flag existed default to true whenever rows
  // are present (see normalizeVbtFormState) so nothing already printed
  // changes.
  standardsTouched: boolean;
  activitiesTouched: boolean;
}

// Row ids are opaque, unique, stable strings (never indices — adding or
// removing a row must not renumber the others).
let rowSeq = 0;
function newRowId(): string {
  rowSeq += 1;
  return `r${Date.now().toString(36)}${rowSeq.toString(36)}`;
}

export function newVbtRowId(): string {
  return newRowId();
}

import { REVIEWED_BY_NAME, REVIEWED_BY_DESIGNATION } from "./reviewed-by";

export function defaultVbtFormState(): VbtFormState {
  return {
    tankName: "",
    tankNo: "",
    unit: "",
    signPrepared: { name: "", designation: "", date: "" },
    signReviewed: { name: REVIEWED_BY_NAME, designation: REVIEWED_BY_DESIGNATION, date: "" },
    signApproved: { name: "", designation: "", date: "" },
    results: "",
    observations: "",
    jointWeldRows: [],
    typeOfVacuumBoxUsed: "",
    testPressure: "",
    testMedium: "",
    // Part 4 — the reference default numeric value (21) prefilled; the
    // fixed "ºC" unit renders beside it and only numbers can be typed.
    // Clearing the field hides the row again (empty-section hiding).
    testSurfaceTemperature: "21",
    durationOfTest: "",
    vacuumBoxFlatSerial: "",
    vacuumBoxFlatCalDue: "",
    vacuumBoxCornerSerial: "",
    vacuumBoxCornerCalDue: "",
    pressureGaugeSerialNo: "",
    pressureGaugeCalDue: "",
    acceptanceCriteria: "",
    technical: {
      item: "",
      tankNo: "",
      tankDescription: "",
      tankDiameter: "",
      tankHeight: "",
      capacity: "",
      material: "",
      bottomPlateThickness: "",
      noOfAnnularPlates: "",
      noOfSketchPlates: "",
      noOfWeldsForFlatTest: "",
      totalLengthOfWeldsFlat: "",
      totalLengthOfWeldsCorner: "",
      typeOfConstruction: "",
    },
    standards: VBT_DEFAULT_STANDARDS.map((s) => ({
      id: newRowId(),
      code: s.code,
      description: s.description,
    })),
    activities: VBT_DEFAULT_ACTIVITIES.map((label) => ({
      id: newRowId(),
      label,
    })),
    standardsTouched: false,
    activitiesTouched: false,
  };
}

// ─── Normalization ───
// Every stored value becomes a plain trimmed string (or a finite-length list
// of row objects with plain-string fields). Nothing executable, nothing
// oversized: single fields are capped at 4000 chars, rich text at 20000.

const MAX_FIELD = 4000;
const MAX_RICH = 20000;
const MAX_ROWS = 60;

function str(v: unknown, cap = MAX_FIELD): string {
  if (v === null || v === undefined) return "";
  return String(v).slice(0, cap);
}

function signatory(v: unknown): VbtSignatory {
  const o = (v ?? {}) as Record<string, unknown>;
  return { name: str(o.name, 200), designation: str(o.designation, 200), date: str(o.date, 100) };
}

/** Reviewed By is company-fixed (see reviewed-by.ts): empty stored values
 *  fall back to the standard reviewer; non-empty historical values pass
 *  through so approved reports keep their record. */
function reviewedSignatory(v: unknown): VbtSignatory {
  const s = signatory(v);
  return {
    ...s,
    name: s.name || REVIEWED_BY_NAME,
    designation: s.designation || REVIEWED_BY_DESIGNATION,
  };
}

export function normalizeVbtFormState(raw: unknown): VbtFormState {
  const def = defaultVbtFormState();
  const o = (raw ?? {}) as Record<string, unknown>;

  const out: VbtFormState = {
    tankName: str(o.tankName, 300),
    tankNo: str(o.tankNo, 200),
    unit: str(o.unit, 200),
    signPrepared: signatory(o.signPrepared),
    signReviewed: reviewedSignatory(o.signReviewed),
    signApproved: signatory(o.signApproved),
    results: str(o.results, MAX_RICH),
    observations: str(o.observations, MAX_RICH),
    jointWeldRows: [],
    typeOfVacuumBoxUsed: str(o.typeOfVacuumBoxUsed, 200),
    testPressure: str(o.testPressure, 200),
    testMedium: str(o.testMedium, 200),
    testSurfaceTemperature: str(o.testSurfaceTemperature, 200),
    durationOfTest: str(o.durationOfTest, 200),
    vacuumBoxFlatSerial: str(o.vacuumBoxFlatSerial, 200),
    vacuumBoxFlatCalDue: str(o.vacuumBoxFlatCalDue, 200),
    vacuumBoxCornerSerial: str(o.vacuumBoxCornerSerial, 200),
    vacuumBoxCornerCalDue: str(o.vacuumBoxCornerCalDue, 200),
    pressureGaugeSerialNo: str(o.pressureGaugeSerialNo, 200),
    pressureGaugeCalDue: str(o.pressureGaugeCalDue, 200),
    acceptanceCriteria: str(o.acceptanceCriteria, 300),
    technical: { ...def.technical },
    standards: [],
    activities: [],
    standardsTouched: false,
    activitiesTouched: false,
  };

  const t = (o.technical ?? {}) as Record<string, unknown>;
  for (const key of Object.keys(def.technical) as Array<keyof VbtTechnicalDetails>) {
    out.technical[key] = str(t[key], 300);
  }

  // Joint / weld rows — keep plain-string fields, drop anything malformed,
  // cap the count. Empty rows are removed.
  if (Array.isArray(o.jointWeldRows)) {
    for (const r of o.jointWeldRows.slice(0, MAX_ROWS)) {
      const rr = (r ?? {}) as Record<string, unknown>;
      const row: VbtJointWeldRow = {
        id: str(rr.id, 60) || newRowId(),
        location: str(rr.location, 200),
        joint: str(rr.joint, 200),
        weld: str(rr.weld, 200),
      };
      if (row.location.trim() || row.joint.trim() || row.weld.trim()) {
        out.jointWeldRows.push(row);
      }
    }
  }

  // Reference standards rows.
  if (Array.isArray(o.standards)) {
    for (const s of o.standards.slice(0, MAX_ROWS)) {
      const ss = (s ?? {}) as Record<string, unknown>;
      const code = str(ss.code, 200);
      const description = str(ss.description, 600);
      if (code.trim() || description.trim()) {
        out.standards.push({ id: str(ss.id, 60) || newRowId(), code, description });
      }
    }
  }

  // Inspection activities rows.
  if (Array.isArray(o.activities)) {
    for (const a of o.activities.slice(0, MAX_ROWS)) {
      const aa = (a ?? {}) as Record<string, unknown>;
      const label = str(aa.label, 300);
      if (label.trim()) {
        out.activities.push({ id: str(aa.id, 60) || newRowId(), label });
      }
    }
  }

  // ── Touched flags (empty-section hiding) with legacy back-compat ──
  // A stored boolean wins. Reports saved before the flag existed count as
  // touched whenever rows are present — their standards / activities were
  // part of the saved (possibly approved) report and must keep printing.
  out.standardsTouched = typeof o.standardsTouched === "boolean"
    ? o.standardsTouched
    : out.standards.length > 0;
  out.activitiesTouched = typeof o.activitiesTouched === "boolean"
    ? o.activitiesTouched
    : out.activities.length > 0;

  return out;
}
