#!/usr/bin/env python3
"""DPT redesign — pipeline-report-form-view.tsx edits.

All replacements are anchor-based with strict assertions: each anchor must
exist exactly once in the searched scope, so no other report module
(MPT / UT / Weld Scan / Metro / Visual / Condition) can be touched by accident.
"""
import re, sys

P = "src/components/views/pipeline-report-form-view.tsx"
s = open(P, encoding="utf-8").read()
orig_len = len(s)
applied = []

def sub1(old, new, scope_start=0, label=""):
    """Replace first occurrence of `old` at/after scope_start. Assert exists."""
    global s
    i = s.find(old, scope_start)
    assert i != -1, f"ANCHOR NOT FOUND: {label or old[:80]!r}"
    s = s[:i] + new + s[i + len(old):]
    applied.append(label or old.strip()[:60])
    return i + len(new)

def assert_count(text, n, label):
    c = s.count(text)
    assert c == n, f"{label}: expected {n} occurrence(s), found {c}: {text[:80]!r}"

# ────────────────────────────────────────────────────────────────────
# A1. DptObservationRow — new fields
# ────────────────────────────────────────────────────────────────────
old = """interface DptObservationRow {
  id?: string;
  serialNo: number;
  sortOrder: number;
  description: string;
  weldType: string;
  indicationSize: string;
  result: "Accept" | "Reject";
  remarks: string;
  customColumnValues: string;
  _isNew?: boolean;
}"""
new = """interface DptObservationRow {
  id?: string;
  serialNo: number;
  sortOrder: number;
  description: string;
  weldType: string;
  weldDimension: string;
  indicationType: string;
  indicationSize: string;
  result: "Accept" | "Reject";
  remarks: string;
  observationResult: string;
  customColumnValues: string;
  _isNew?: boolean;
}"""
assert s.count(old) == 1
sub1(old, new, label="DptObservationRow interface")

# ────────────────────────────────────────────────────────────────────
# A2. DPT option constants + DptParamControl component (after
#     the VESSEL_WELD_TYPE_OPTIONS definition)
# ────────────────────────────────────────────────────────────────────
anchor = 'const VESSEL_WELD_TYPE_OPTIONS = ["Fillet Weld", "Butt Weld", "Other"];'
assert s.count(anchor) == 1
insert = anchor + """

// ─── DPT PARAMETER FIELD OPTIONS (DPT redesign) ───
// Selectable options for the Dye Penetrant Testing parameter fields.
// Every field is rendered as a typeable input with a native datalist of
// these options — the user can pick a listed option OR type a custom
// value. Values are stored in the same string columns as before, so
// legacy saved values always load and remain editable.
const DPT_SURFACE_PREPARATION_OPTIONS = ["Grinding", "Buffing", "Wire Brushing"];
const DPT_METHOD_OF_PRE_CLEANING_OPTIONS = ["Solvent Cleaning", "Degreasing", "Wire Brushing"];
const DPT_POST_CLEANING_OPTIONS = ["Solvent Wiping", "Water Washing"];
const DPT_PENETRANT_TYPE_OPTIONS = ["Visible Dye Penetrant", "Fluorescent Penetrant"];
const DPT_PENETRANT_PROCESS_OPTIONS = ["Solvent Removable", "Water Washable"];
const DPT_APPLYING_PENETRANT_OPTIONS = ["Spray", "Brush"];
const DPT_REMOVING_EXCESS_PENETRANT_OPTIONS = ["Solvent Wiping"];
const DPT_APPLYING_DEVELOPER_OPTIONS = ["Spray"];
const DPT_LIGHTING_EQUIPMENT_OPTIONS = ["500 Lux", "1000 Lux"];
// Type of Indication options for the DPT results table (custom entry allowed).
const DPT_INDICATION_TYPE_OPTIONS = ["Linear Indication", "Rounded Indication", "No Indication"];
// Weld-type options for the TANK DPT results table (tank rows had no
// weld-type column before the redesign).
const TANK_WELD_TYPE_OPTIONS = ["Butt Weld", "Fillet Weld", "Other"];

// Widget configuration per DPT parameter field (DPT redesign). Keyed by
// the Piping/Vessel field name — Tank fields (tdpt*) are normalised by
// replacing the leading "tdpt" with "dpt".
//   • kind "combo"   → typeable input + datalist of selectable options
//   • kind "numeric" → typeable numeric input (inputMode="decimal");
//     the placeholder shows the expected unit (°C / minutes). No fixed
//     dropdown is forced.
const DPT_PARAM_WIDGETS: Record<string, { kind: "combo" | "numeric"; options?: string[]; placeholder: string }> = {
  dptSurfacePreparation: { kind: "combo", options: DPT_SURFACE_PREPARATION_OPTIONS, placeholder: "e.g. Grinding" },
  dptSurfaceTemperature: { kind: "numeric", placeholder: "e.g. 32 °C" },
  dptMethodOfPreCleaning: { kind: "combo", options: DPT_METHOD_OF_PRE_CLEANING_OPTIONS, placeholder: "e.g. Solvent Cleaning" },
  dptDryingTimeAfterPreCleaning: { kind: "numeric", placeholder: "e.g. 5 minutes" },
  dptPostCleaning: { kind: "combo", options: DPT_POST_CLEANING_OPTIONS, placeholder: "e.g. Solvent Wiping" },
  dptPenetrantType: { kind: "combo", options: DPT_PENETRANT_TYPE_OPTIONS, placeholder: "e.g. Visible Dye Penetrant" },
  dptPenetrantProcess: { kind: "combo", options: DPT_PENETRANT_PROCESS_OPTIONS, placeholder: "e.g. Solvent Removable" },
  dptMethodOfApplyingPenetrant: { kind: "combo", options: DPT_APPLYING_PENETRANT_OPTIONS, placeholder: "e.g. Spray" },
  dptMethodOfRemovingExcessPenetrant: { kind: "combo", options: DPT_REMOVING_EXCESS_PENETRANT_OPTIONS, placeholder: "e.g. Solvent Wiping" },
  dptMethodOfApplyingDeveloper: { kind: "combo", options: DPT_APPLYING_DEVELOPER_OPTIONS, placeholder: "e.g. Spray" },
  dptPenetratingTime: { kind: "numeric", placeholder: "e.g. 10 minutes" },
  dptDevelopmentTime: { kind: "numeric", placeholder: "e.g. 10 minutes" },
  dptInterpretationTime: { kind: "numeric", placeholder: "e.g. 10 minutes" },
  dptLightingEquipment: { kind: "combo", options: DPT_LIGHTING_EQUIPMENT_OPTIONS, placeholder: "e.g. 1000 Lux" },
};

// One Dye Penetrant Testing parameter control (DPT redesign). Renders a
// combo (options + free text), a numeric input, or a plain typeable text
// input depending on the widget configuration for the field. Shared by
// the Piping / Vessel / Tank DPT parameter sections.
function DptParamControl({
  fieldKey,
  value,
  onChange,
  fallbackPlaceholder,
}: {
  fieldKey: string;
  value: string;
  onChange: (v: string) => void;
  fallbackPlaceholder: string;
}) {
  const widget = DPT_PARAM_WIDGETS[fieldKey.replace(/^tdpt/, "dpt")];
  const listId = `dpt-param-options-${fieldKey}`;
  if (widget?.kind === "numeric") {
    return (
      <Input
        inputMode="decimal"
        className="h-8 text-sm"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={widget.placeholder}
      />
    );
  }
  if (widget?.kind === "combo") {
    return (
      <>
        <Input
          className="h-8 text-sm"
          list={listId}
          value={value}
          onChange={(e) => onChange(e.target.value)}
          placeholder={widget.placeholder}
        />
        <datalist id={listId}>
          {widget.options!.map((o) => (
            <option key={o} value={o} />
          ))}
        </datalist>
      </>
    );
  }
  return (
    <Input
      className="h-8 text-sm"
      value={value}
      onChange={(e) => onChange(e.target.value)}
      placeholder={fallbackPlaceholder}
    />
  );
}"""
s = s.replace(anchor, insert, 1)
applied.append("DPT options + DptParamControl component")

# ────────────────────────────────────────────────────────────────────
# A3. TankDetailRow + EMPTY row + parser — new fields
# ────────────────────────────────────────────────────────────────────
old = """interface TankDetailRow {
  partDetails: string;
  idNo: string;
  weldDimension: string;
  indicationSize: string;
  observationResult: string;
}
const EMPTY_TANK_DETAIL_ROW: TankDetailRow = {
  partDetails: "",
  idNo: "",
  weldDimension: "",
  indicationSize: "",
  observationResult: "",
};"""
new = """interface TankDetailRow {
  partDetails: string;
  idNo: string;
  weldType: string;
  weldDimension: string;
  indicationType: string;
  indicationSize: string;
  observationResult: string;
}
const EMPTY_TANK_DETAIL_ROW: TankDetailRow = {
  partDetails: "",
  idNo: "",
  weldType: "",
  weldDimension: "",
  indicationType: "",
  indicationSize: "",
  observationResult: "",
};"""
assert s.count(old) == 1
sub1(old, new, label="TankDetailRow interface + EMPTY row")

old = """function parseTankDetailRows(json: string | null | undefined): TankDetailRow[] {
  try {
    const parsed = JSON.parse(json ?? "[]");
    if (Array.isArray(parsed)) {
      return parsed.map((r: Record<string, unknown>) => ({
        partDetails: String(r.partDetails ?? ""),
        idNo: String(r.idNo ?? ""),
        weldDimension: String(r.weldDimension ?? ""),
        indicationSize: String(r.indicationSize ?? ""),
        observationResult: String(r.observationResult ?? ""),
      }));"""
new = """function parseTankDetailRows(json: string | null | undefined): TankDetailRow[] {
  try {
    const parsed = JSON.parse(json ?? "[]");
    if (Array.isArray(parsed)) {
      return parsed.map((r: Record<string, unknown>) => ({
        partDetails: String(r.partDetails ?? ""),
        idNo: String(r.idNo ?? ""),
        weldType: String(r.weldType ?? ""),
        weldDimension: String(r.weldDimension ?? ""),
        indicationType: String(r.indicationType ?? ""),
        indicationSize: String(r.indicationSize ?? ""),
        observationResult: String(r.observationResult ?? ""),
      }));"""
assert s.count(old) == 1
sub1(old, new, label="parseTankDetailRows")

# ────────────────────────────────────────────────────────────────────
# B1. ReportHeader interface — piping DPT consumable split fields
# ────────────────────────────────────────────────────────────────────
old = """  dptSolventCleaner: string;
  dptPenetrant: string;
  dptDeveloper: string;"""
new = """  dptSolventCleaner: string;
  dptPenetrant: string;
  dptDeveloper: string;
  // Piping DPT consumables — split Type / Make + Product / Description
  // (the legacy combined strings above stay in sync on save).
  dptSolventMake: string;
  dptSolventProduct: string;
  dptPenetrantMake: string;
  dptPenetrantProduct: string;
  dptDeveloperMake: string;
  dptDeveloperProduct: string;"""
assert s.count(old) == 1
sub1(old, new, label="ReportHeader interface fields")

# B2. EMPTY_HEADER defaults
old = """  dptSolventCleaner: "",
  dptPenetrant: "",
  dptDeveloper: "","""
new = """  dptSolventCleaner: "",
  dptPenetrant: "",
  dptDeveloper: "",
  dptSolventMake: "",
  dptSolventProduct: "",
  dptPenetrantMake: "",
  dptPenetrantProduct: "",
  dptDeveloperMake: "",
  dptDeveloperProduct: "","""
assert s.count(old) == 1
sub1(old, new, label="EMPTY_HEADER defaults")

# B3. Edit-load mapping — split fields with legacy fallback
old = """          dptSolventCleaner: r.dptSolventCleaner ?? "",
          dptPenetrant: r.dptPenetrant ?? "",
          dptDeveloper: r.dptDeveloper ?? "","""
new = """          dptSolventCleaner: r.dptSolventCleaner ?? "",
          dptPenetrant: r.dptPenetrant ?? "",
          dptDeveloper: r.dptDeveloper ?? "",
          // Split consumable entry (DPT redesign). Legacy reports saved a
          // single combined string per consumable — show it in the
          // Product / Description cell so no saved data disappears.
          dptSolventMake: r.dptSolventMake ?? "",
          dptSolventProduct: r.dptSolventProduct ?? r.dptSolventCleaner ?? "",
          dptPenetrantMake: r.dptPenetrantMake ?? "",
          dptPenetrantProduct: r.dptPenetrantProduct ?? r.dptPenetrant ?? "",
          dptDeveloperMake: r.dptDeveloperMake ?? "",
          dptDeveloperProduct: r.dptDeveloperProduct ?? r.dptDeveloper ?? "","""
assert s.count(old) == 1
sub1(old, new, label="edit-load consumable split fallback")

# ────────────────────────────────────────────────────────────────────
# C. DPT observation load mapping — new fields (legacy remarks →
#    Observation & Result fallback)
# ────────────────────────────────────────────────────────────────────
old = """            description: o.description ?? "",
            weldType: o.weldType ?? "",
            indicationSize: o.indicationSize ?? "",
            result: o.result === "Reject" ? "Reject" : "Accept",
            remarks: o.remarks ?? "",
            customColumnValues: o.customColumnValues ?? "{}","""
new = """            description: o.description ?? "",
            weldType: o.weldType ?? "",
            weldDimension: o.weldDimension ?? "",
            indicationType: o.indicationType ?? "",
            indicationSize: o.indicationSize ?? "",
            result: o.result === "Reject" ? "Reject" : "Accept",
            remarks: o.remarks ?? "",
            // Legacy rows have no redesigned Observation & Result value —
            // fall back to the legacy remarks so nothing disappears.
            observationResult: o.observationResult ?? o.remarks ?? "",
            customColumnValues: o.customColumnValues ?? "{}","""
assert s.count(old) == 1
sub1(old, new, label="dptObservations load mapping")

# ────────────────────────────────────────────────────────────────────
# D. addDptObservation defaults
# ────────────────────────────────────────────────────────────────────
old = """          serialNo: nextSerial,
          sortOrder: arr.length,
          description: "",
          weldType: "",
          indicationSize: "",
          result: "Accept",
          remarks: "",
          customColumnValues: "{}",
          _isNew: true,"""
new = """          serialNo: nextSerial,
          sortOrder: arr.length,
          description: "",
          weldType: "",
          weldDimension: "",
          indicationType: "",
          indicationSize: "",
          result: "Accept",
          remarks: "",
          observationResult: "",
          customColumnValues: "{}",
          _isNew: true,"""
assert s.count(old) == 1
sub1(old, new, label="addDptObservation defaults")

# ────────────────────────────────────────────────────────────────────
# E. Save branch — keep legacy combined consumable strings in sync
# ────────────────────────────────────────────────────────────────────
old = """        payload.dptCustomColumns = header.dptCustomColumns;"""
new = """        payload.dptCustomColumns = header.dptCustomColumns;
        // Piping consumables (DPT redesign): keep the legacy combined
        // strings in sync with the split Type / Make + Product /
        // Description entries ("Make / Product"). If both split cells are
        // empty the legacy value is preserved untouched.
        payload.dptSolventCleaner = [header.dptSolventMake, header.dptSolventProduct].filter(Boolean).join(" / ") || header.dptSolventCleaner || "";
        payload.dptPenetrant = [header.dptPenetrantMake, header.dptPenetrantProduct].filter(Boolean).join(" / ") || header.dptPenetrant || "";
        payload.dptDeveloper = [header.dptDeveloperMake, header.dptDeveloperProduct].filter(Boolean).join(" / ") || header.dptDeveloper || "";"""
assert s.count(old) == 1
sub1(old, new, label="save-branch legacy consumable sync")

# ────────────────────────────────────────────────────────────────────
# F. Parameter widget swaps — 9 lists (piping ×1, vessel ×4, tank ×4).
#     Each swap replaces the FIRST plain-Input parameter cell after the
#     list's unique anchor tuple.
# ────────────────────────────────────────────────────────────────────
OLD_CELL = """<td className="px-2 py-1.5">
                      <Input
                        className="h-8 text-sm"
                        value={header[fieldKey]}
                        onChange={(e) => updateHeader(fieldKey, e.target.value)}
                        placeholder={placeholder}
                      />
                    </td>"""
NEW_CELL = """<td className="px-2 py-1.5">
                      <DptParamControl
                        fieldKey={fieldKey}
                        value={header[fieldKey]}
                        onChange={(v) => updateHeader(fieldKey, v)}
                        fallbackPlaceholder={placeholder}
                      />
                    </td>"""
param_anchors = [
    '["Testing Standard", "dptTestingStandard", "e.g. ASME Section V Article 6 / ASTM E165"],',   # piping
    '["Testing Standard", "dptTestingStandard", "e.g. ASME Section V 2023, Article 6"],',          # vessel list 1
    '["Surface Preparation", "dptSurfacePreparation", "e.g. Grinding and wire brush"],',           # vessel list 2
    '["Penetrant Type", "dptPenetrantType", "e.g. Colour contrast (visible), solvent removable"],',# vessel list 3
    '["Penetrating Time", "dptPenetratingTime", "e.g. 10 minutes"],',                              # vessel list 4
    '["Testing Standard", "tdptTestingStandard", "e.g. ASME Section V 2023, Article 6"],',         # tank list 1
    '["Surface Preparation", "tdptSurfacePreparation", "e.g. Grinding and wire brush"],',          # tank list 2
    '["Penetrant Type", "tdptPenetrantType", "e.g. Colour contrast (visible), solvent removable"],',# tank list 3
    '["Penetrating Time", "tdptPenetratingTime", "e.g. 10 minutes"],',                             # tank list 4
]
for k, a in enumerate(param_anchors):
    pos = s.find(a)
    assert pos != -1, f"param anchor {k} missing"
    cell_pos = s.find(OLD_CELL, pos)
    assert cell_pos != -1, f"param cell {k} missing"
    s = s[:cell_pos] + NEW_CELL + s[cell_pos + len(OLD_CELL):]
    applied.append(f"param widget swap #{k + 1}")

# ────────────────────────────────────────────────────────────────────
# G. PIPELINE_DPT Consumable Details — 3-column table
# ────────────────────────────────────────────────────────────────────
start = s.find('          <div className="overflow-x-auto">\n            <table className="w-full text-sm border-collapse">\n              <tbody>\n                {/* Solvent — dropdown + custom input */}')
assert start != -1, "piping consumable block start"
end_marker = """              </tbody>
            </table>
          </div>"""
end = s.find(end_marker, start)
assert end != -1
end += len(end_marker)
new_block = """          <div className="overflow-x-auto">
            <table className="w-full text-sm border-collapse">
              <thead>
                <tr className="bg-purple-800 text-white">
                  <th className="border border-purple-900 px-2 py-2 text-center w-1/5">Consumable</th>
                  <th className="border border-purple-900 px-2 py-2 text-center">Type / Make</th>
                  <th className="border border-purple-900 px-2 py-2 text-center">Product / Description</th>
                </tr>
              </thead>
              <tbody>
                {([
                  ["Solvent", "dptSolvent"],
                  ["Penetrant", "dptPenetrant"],
                  ["Developer", "dptDeveloper"],
                ] as const).map(([label, prefix]) => (
                  <tr key={prefix} className="border-b border-zinc-200">
                    <td className="bg-purple-50 border-r border-zinc-200 px-3 py-2 font-medium text-zinc-700">
                      {label}
                    </td>
                    <td className="px-2 py-1.5">
                      <Input
                        className="h-8 text-sm"
                        value={header[`${prefix}Make` as keyof ReportHeader] as string}
                        onChange={(e) => updateHeader(`${prefix}Make` as keyof ReportHeader, e.target.value as never)}
                        placeholder="e.g. Magnaflux"
                      />
                    </td>
                    <td className="px-2 py-1.5">
                      <Input
                        className="h-8 text-sm"
                        value={header[`${prefix}Product` as keyof ReportHeader] as string}
                        onChange={(e) => updateHeader(`${prefix}Product` as keyof ReportHeader, e.target.value as never)}
                        placeholder="e.g. SKC-01 cleaner"
                      />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>"""
s = s[:start] + new_block + s[end:]
applied.append("piping consumable table (Type/Make + Product/Description)")

open(P, "w", encoding="utf-8").write(s)
print("PHASE 1 OK —", len(applied), "edits applied")
for a in applied:
    print("  ✓", a)
print(f"size {orig_len} → {len(s)}")
