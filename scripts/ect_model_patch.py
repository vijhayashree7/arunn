# ECT model patch part 1 — T2/T3/T5/T6/T7/T8/T13 model-side changes.
# Run: python3 scripts/ect_model_patch.py  (from /home/z/my-project)
path = "src/lib/ect-form.ts"
s = open(path, encoding="utf8").read()
n = 0

def rep(old, new, tag):
    global s, n
    assert old in s, "NOT FOUND: " + tag
    s = s.replace(old, new, 1)
    n += 1

# ── T8: zero is a VALUE, empty is not ──
rep('''function parseQty(raw: unknown): number {
  const n = Number(String(raw ?? "").trim());
  return Number.isFinite(n) && n > 0 ? n : 0;
}''',
'''// An EMPTY observation field is "no value entered" (NaN); a field holding 0
// is a REAL zero that must survive into the Inspection Summary — never
// conflated with empty.
function parseQty(raw: unknown): number {
  const s = String(raw ?? "").trim();
  if (!s) return NaN;
  const n = Number(s);
  return Number.isFinite(n) && n >= 0 ? n : NaN;
}''', "parseQty")

rep('''export function ectInspectionSummary(state: EctFormState): EctSummaryRow[] {
  const total = parseQty(state.observationQuantities.TOTAL);
  const pct = (qty: number): string => {
    if (!total || qty <= 0) return "—";
    return `${((qty / total) * 100).toFixed(1)} %`;
  };
  const row = (description: string, colourKey: string, qty: number): EctSummaryRow => ({
    description, colourKey, quantity: qty, percentage: pct(qty),
  });''',
'''export function ectInspectionSummary(state: EctFormState): EctSummaryRow[] {
  const total = parseQty(state.observationQuantities.TOTAL);
  const totalValid = Number.isFinite(total) && total > 0;
  // Percentage of the entered quantity — an entered 0 renders a real
  // "0.0 %"; an EMPTY field renders "—" (never treated as zero).
  const pct = (qty: number): string => {
    if (!totalValid || !Number.isFinite(qty)) return "—";
    return `${((qty / total) * 100).toFixed(1)} %`;
  };
  const row = (description: string, colourKey: string, qty: number): EctSummaryRow => ({
    description, colourKey,
    quantity: Number.isFinite(qty) ? String(qty) : "-",
    percentage: pct(qty),
  });''', "summary zero-safe")

# EctSummaryRow.quantity becomes the DISPLAY string
old = '''export interface EctSummaryRow {
  description: string;
  colourKey: string;
  quantity: number;
  percentage: string;     // "—" when no total, else one decimal + " %"
}'''
assert old in s, "EctSummaryRow shape"
new = '''export interface EctSummaryRow {
  description: string;
  colourKey: string;
  quantity: string;       // display string — "-" when the field is EMPTY, "0" when zero
  percentage: string;     // "—" when no total / empty qty, else one decimal + " %"
}'''
s = s.replace(old, new, 1); n += 1

# ── T2/T7: reference-based option lists (MOC + calibration tube standard) ──
rep('''// ─── Option registry ───''',
'''// ─── Tube material options — heat-exchanger tube materials ───
// Standard industry material specs for HX / condenser tubes (nothing
// invented); Custom lets the user type any other material verbatim.
export const ECT_TUBE_MOC_OPTIONS: string[] = [
  "Carbon Steel – SA 179",
  "Carbon Steel – SA 210 Gr.A1",
  "Stainless Steel – SA 213 TP304",
  "Stainless Steel – SA 213 TP316",
  "Cu-Ni 90/10 – C70600",
  "Cu-Ni 70/30 – C71500",
  "Admiralty Brass – C44300",
  "Titanium – Gr.2",
];

// ─── Option registry ───''', "MOC options const")

rep('''  // Awaiting the client's option list — plain text input (Custom entry).
  tubeMaterial: { key: "tubeMaterial", options: [], custom: true },''',
'''  // Material of the tubes being examined — standard HX tube materials plus
  // Custom typing (the stored value is always saved verbatim).
  tubeMaterial: { key: "tubeMaterial", options: ECT_TUBE_MOC_OPTIONS, custom: true },''', "tubeMaterial options")

rep('''  calibrationTubeStandard: { key: "calibrationTubeStandard", options: [], custom: true },
  tubeMoc: { key: "tubeMoc", options: [], custom: true },''',
'''  // Calibration Tube Standard — the applicable codes from THIS report's own
  // Reference Documents list (page 10 of the ECT reference), nothing new
  // invented; Custom allows any other standard to be typed.
  calibrationTubeStandard: {
    key: "calibrationTubeStandard",
    options: [
      "ASME Sec-V – 2025, Article-8, Non-Destructive Examination Code",
      "ASME Sec.VIII, Div.1, edition, 2025, Rules for Construction of Pressure Vessels",
      "Aruntech Procedure, ATL/ANDT/ECT/05",
    ],
    custom: true,
  },
  tubeMoc: { key: "tubeMoc", options: ECT_TUBE_MOC_OPTIONS, custom: true },''', "calibration options")

# ── T6: purpose rich-text model ──
rep('''// NOTE: ECT_PURPOSE_TEXT ships as a provisional default pending the
// reference document's exact page-6 wording; swapping the constant updates
// every ECT report.
export const ECT_PURPOSE_TEXT =''',
'''// NOTE: ECT_PURPOSE_TEXT ships as a provisional default pending the
// reference document's exact page-6 wording; swapping the constant updates
// every ECT report.
//
// The Purpose section holds TWO free rich-text boxes (RT1: bold / italic /
// underline / text colour / highlight / alignment incl. justify — no
// formatting is ever forced). A stored text that still contains the
// {equipmentName} / {equipmentIdNo} tokens is rendered with the live values
// substituted (the reference sentence stays live until the user edits it);
// edited text is kept verbatim.
export const MAX_ECT_RICH = 20000;

export function ectRenderPurposeText(
  text: string,
  state: Pick<EctFormState, "equipmentName" | "equipmentIdNo">,
): string {
  return String(text ?? "")
    .replace(/\{equipmentName\}/g, state.equipmentName.trim() || "____")
    .replace(/\{equipmentIdNo\}/g, state.equipmentIdNo.trim() || "____");
}

export const ECT_PURPOSE_TEXT =''', "purpose model")

# ── T13: personnel — no more fixed Dharmaraj row ──
rep('''// ─── Personnel (reference page 11) ───
// The FIRST row is fixed: it ships locked (name/position/qualification are
// the reference's exact page-11 values) and normalization always restores it,
// so it can neither be edited nor deleted. The qualification block prints as
// six separate lines (the reference's bullet list).
export interface EctPersonnelRow {
  id: string;
  name: string;
  position: string;
  qualification: string;
  fixed?: boolean;
}

export const ECT_PERSONNEL_QUALIFICATIONS = [
  "M.S – Quality Management",
  "API – 510, 570, 571, 577, 580, 653 & 936",
  "ASNT NDT Level-3 in ET, LT, MT, PT, RT, UT & VT",
  "CSWIP 3.2.2 – Senior Welding Inspector",
  "BGAS Gr.1 – Senior Painting Inspector",
  "CSWIP Level-1 – Plant Inspector",
] as const;

export const ECT_PERSONNEL_FIXED_ROW: EctPersonnelRow = {
  id: "FIXED-1",
  name: "M.Dharmaraj",
  position: "ASNT NDT-ECT-Level-3",
  qualification: ECT_PERSONNEL_QUALIFICATIONS.join("\\n"),
  fixed: true,
};''',
'''// ─── Personnel (reference page 11) ───
// Every row is an editable, plain-white entry: name, position/designation
// and qualification are blank input fields (no prefilled block, no coloured
// background anywhere). New reports start with ONE blank row.
export interface EctPersonnelRow {
  id: string;
  name: string;
  position: string;
  qualification: string;
}

export function blankEctPersonnelRow(): EctPersonnelRow {
  return { id: newRowId(), name: "", position: "", qualification: "" };
}''', "personnel model")

# ── state interface: purpose fields ──
rep('''  // 1. Results and Conclusions — four editable report entries.
  scopeCompleted: string;
  findings: string;
  coverageLimitations: string;
  conclusion: string;''',
'''  // 1. Results and Conclusions — four editable report entries.
  scopeCompleted: string;
  findings: string;
  coverageLimitations: string;
  conclusion: string;

  // 6. Purpose — TWO free rich-text boxes (RT1 strings; formatting is never
  // forced). The reference sentence stays live via {equipmentName} /
  // {equipmentIdNo} tokens until the user edits the text.
  purposeText1: string;
  purposeText2: string;''', "state purpose fields")

# ── defaults ──
rep('''    scopeCompleted: "",
    findings: "",
    coverageLimitations: "",
    conclusion: "",''',
'''    scopeCompleted: "",
    findings: "",
    coverageLimitations: "",
    conclusion: "",
    purposeText1: ECT_PURPOSE_TEXT,   // live template — tokens render with the typed equipment values
    purposeText2: "",''', "defaults purpose")

rep('''    instrument: {
      // Reference page-4 fixed values — the default of every new report;
      // each field is a dropdown (single reference option) with a Custom
      // entry, so the fixed value cannot be edited accidentally.
      ...ECT_INSTRUMENT_DEFAULTS,
      lengthOfProbe: "",
    },''',
'''    instrument: {
      // Every dropdown starts at "Select" — no option is preselected and no
      // value is hardcoded; the reference values remain available as the
      // first options and Custom typing is always possible.
      instrumentMakeModel: "",
      softwareDetails: "",
      instrumentSlNo: "",
      probeUsed: "",
      probeSlNo: "",
      probeDiameter: "",
      lengthOfProbe: "",
    },''', "defaults instrument")

rep('''    personnel: [{ ...ECT_PERSONNEL_FIXED_ROW }],
  };
}''',
'''    personnel: [blankEctPersonnelRow()],
  };
}''', "defaults personnel")

# remove the now-unused defaults constant
rep('''// The reference document's fixed instrument values (page 4). They are the
// defaults of every new ECT report and the fallback when a stored report has
// an empty Make & Model / Software Details — the user can still switch any
// field to Custom and type a different value, which is then saved verbatim.
export const ECT_INSTRUMENT_DEFAULTS = {
  instrumentMakeModel: "Olympus & MS5800",
  softwareDetails: "Multiview 6.1R0",
  instrumentSlNo: "1035762",
  probeUsed: "ID probe – Differential with Bobbin",
  probeSlNo: "AVN-ECT-D-183",
  probeDiameter: "15",
} as const;

''', "", "remove ECT_INSTRUMENT_DEFAULTS")

open(path, "w", encoding="utf8").write(s)
print("ect-form.ts part 1:", n, "replacements")
