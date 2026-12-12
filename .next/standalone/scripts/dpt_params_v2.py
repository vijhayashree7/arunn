#!/usr/bin/env python3
"""DPT params v2:
1. Remove the Penetrant Process row from the form (3 blocks), report
   preview (3 sections) and PDF (3 procedure tables).
2. Replace the datalist-based parameter combo with a strict <Select> +
   Custom flow: users can only pick an option; Backspace/Delete cannot
   erase the selection; "Custom" shows a separate text input; the stored
   value is the actual option text or the typed custom text.
3. Penetrant Type options gain "Solvent Removal"; every dropdown gains
   "Custom". Typeable fields (Testing Standard, Acceptance Criteria,
   Surface Temperature, Drying Time, Penetrating / Development /
   Interpretation Time) stay plain inputs.
"""
applied = []

# ────────────────────────────────────────────────────────────────────
# 1. Form — remove the three Penetrant Process parameter rows
# ────────────────────────────────────────────────────────────────────
P = "src/components/views/pipeline-report-form-view.tsx"
s = open(P, encoding="utf-8").read()
form_done = 'function DptSelectControl(' in s

if not form_done:
  for line, expected in (
    ('                  ["Penetrant Process", "dptPenetrantProcess", "e.g. Solvent removable / Water washable"],\n', 2),
    ('                  ["Penetrant Process", "tdptPenetrantProcess", "e.g. Solvent removable / Water washable"],\n', 1),
):
      assert s.count(line) == expected, f"expected {expected}, found {s.count(line)}"
      s = s.replace(line, "", expected)
applied.append("form: 3× Penetrant Process rows removed (piping + vessel + tank)")

# ────────────────────────────────────────────────────────────────────
# 2. Form — widget map: kind combo→select, Penetrant Type + Solvent
#    Removal, drop dptPenetrantProcess entry
# ────────────────────────────────────────────────────────────────────
old = """// Widget configuration per DPT parameter field (DPT redesign). Keyed by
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
};"""
new = """// Widget configuration per DPT parameter field (DPT redesign v2). Keyed by
// the Piping/Vessel field name — Tank fields (tdpt*) are normalised by
// replacing the leading "tdpt" with "dpt". The Penetrant Process field
// was removed from the DPT parameters entirely (its saved values stay in
// the database but the field is no longer collected or printed).
//   • kind "select"  → strict dropdown: the user can only pick one of the
//     listed options or "Custom" (which reveals a separate text input).
//     Free typing inside the dropdown is impossible and Backspace /
//     Delete cannot erase the selection. The stored value is the option
//     text itself (or the typed custom text — never the word "Custom").
//   • kind "numeric" → typeable numeric input (inputMode="decimal");
//     the placeholder shows the expected unit (°C / minutes). No fixed
//     dropdown is forced.
const DPT_PARAM_WIDGETS: Record<string, { kind: "select" | "numeric"; options?: string[]; placeholder: string }> = {
  dptSurfacePreparation: { kind: "select", options: DPT_SURFACE_PREPARATION_OPTIONS, placeholder: "Select surface preparation" },
  dptSurfaceTemperature: { kind: "numeric", placeholder: "e.g. 32 °C" },
  dptMethodOfPreCleaning: { kind: "select", options: DPT_METHOD_OF_PRE_CLEANING_OPTIONS, placeholder: "Select pre-cleaning method" },
  dptDryingTimeAfterPreCleaning: { kind: "numeric", placeholder: "e.g. 5 minutes" },
  dptPostCleaning: { kind: "select", options: DPT_POST_CLEANING_OPTIONS, placeholder: "Select post cleaning" },
  dptPenetrantType: { kind: "select", options: DPT_PENETRANT_TYPE_OPTIONS, placeholder: "Select penetrant type" },
  dptMethodOfApplyingPenetrant: { kind: "select", options: DPT_APPLYING_PENETRANT_OPTIONS, placeholder: "Select application method" },
  dptMethodOfRemovingExcessPenetrant: { kind: "select", options: DPT_REMOVING_EXCESS_PENETRANT_OPTIONS, placeholder: "Select removal method" },
  dptMethodOfApplyingDeveloper: { kind: "select", options: DPT_APPLYING_DEVELOPER_OPTIONS, placeholder: "Select developer application" },
  dptPenetratingTime: { kind: "numeric", placeholder: "e.g. 10 minutes" },
  dptDevelopmentTime: { kind: "numeric", placeholder: "e.g. 10 minutes" },
  dptInterpretationTime: { kind: "numeric", placeholder: "e.g. 10 minutes" },
  dptLightingEquipment: { kind: "select", options: DPT_LIGHTING_EQUIPMENT_OPTIONS, placeholder: "Select lighting equipment" },
};"""
assert s.count(old) == 1
s = s.replace(old, new, 1)
applied.append("form: DPT_PARAM_WIDGETS → strict select kinds, Penetrant Process dropped")

# Penetrant Type option list gains "Solvent Removal"; the now-unused
# Penetrant Process option constant is removed.
old = """const DPT_PENETRANT_TYPE_OPTIONS = ["Visible Dye Penetrant", "Fluorescent Penetrant"];
const DPT_PENETRANT_PROCESS_OPTIONS = ["Solvent Removable", "Water Washable"];"""
new = """const DPT_PENETRANT_TYPE_OPTIONS = ["Visible Dye Penetrant", "Fluorescent Penetrant", "Solvent Removal"];"""
assert s.count(old) == 1
s = s.replace(old, new, 1)
applied.append("form: Penetrant Type options + Solvent Removal; process options removed")

# ────────────────────────────────────────────────────────────────────
# 3. Form — DptSelectControl (strict dropdown + Custom) and the
#    DptParamControl select branch
# ────────────────────────────────────────────────────────────────────
old = """// One Dye Penetrant Testing parameter control (DPT redesign). Renders a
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
new = """// One strict DPT dropdown (DPT redesign v2): a real <Select> the user can
// only pick from — free typing inside the dropdown is impossible and
// Backspace / Delete cannot erase the selection (the trigger is a button,
// not a text input). A "Custom" item is always available; picking it
// shows a separate text input for the actual custom value. The stored
// value is the selected option text itself (or the typed custom text —
// never the word "Custom"). A saved value that is not one of the preset
// options (e.g. legacy data) opens in Custom mode with the stored text.
function DptSelectControl({
  value,
  onChange,
  options,
  placeholder,
}: {
  value: string;
  onChange: (v: string) => void;
  options: string[];
  placeholder: string;
}) {
  const opts = [...options, "Custom"];
  const matchesPreset = options.some((o) => o === value);
  const isCustom = value !== "" && !matchesPreset;
  // Local state tracks whether the Custom entry input is shown; kept in
  // sync when the value changes externally (e.g. loading a saved report).
  const [showCustom, setShowCustom] = useState(isCustom);
  useEffect(() => {
    setShowCustom(value !== "" && !options.some((o) => o === value));
  }, [value, options]);

  const dropdownKey = showCustom ? "Custom" : matchesPreset ? value : "";
  return (
    <div className="flex flex-col gap-1.5">
      <Select
        value={dropdownKey || undefined}
        onValueChange={(key) => {
          if (key === "Custom") {
            // Switch to Custom mode. If the current value is a preset
            // option (or empty) start from an empty custom entry; if a
            // custom value was already typed, keep it for editing.
            setShowCustom(true);
            if (matchesPreset || value === "") onChange("");
          } else {
            // A predefined option was picked — hide the custom input and
            // store the option text itself.
            setShowCustom(false);
            onChange(key);
          }
        }}
      >
        <SelectTrigger className="h-8 text-sm">
          <SelectValue placeholder={placeholder || "Select"} />
        </SelectTrigger>
        <SelectContent>
          {opts.map((o) => (
            <SelectItem key={o} value={o}>{o}</SelectItem>
          ))}
        </SelectContent>
      </Select>
      {showCustom && (
        <Input
          className="h-8 text-sm"
          value={value}
          onChange={(e) => onChange(e.target.value)}
          placeholder="Enter custom value"
        />
      )}
    </div>
  );
}

// One Dye Penetrant Testing parameter control (DPT redesign). Renders a
// strict dropdown with a Custom entry, a numeric input, or a plain
// typeable text input depending on the widget configuration for the
// field. Shared by the Piping / Vessel / Tank DPT parameter sections.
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
  if (widget?.kind === "select") {
    return (
      <DptSelectControl
        value={value}
        onChange={onChange}
        options={widget.options!}
        placeholder={widget.placeholder}
      />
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
assert s.count(old) == 1
s = s.replace(old, new, 1)
applied.append("form: DptSelectControl strict dropdown + Custom flow")
open(P, "w", encoding="utf-8").write(s)

# ────────────────────────────────────────────────────────────────────
# 4. Detail view — remove Penetrant Process from the three previews
# ────────────────────────────────────────────────────────────────────
P2 = "src/components/views/pipeline-report-detail-view.tsx"
s2 = open(P2, encoding="utf-8").read()
for line, expected in (
    ('                    ["Penetrant Process", report.dptPenetrantProcess],\n', 2),
    ('                ["Penetrant Process", report.tdptPenetrantProcess],\n', 1),
):
    assert s2.count(line) == expected, f"detail view: expected {expected}, found {s2.count(line)} of {line!r}"
    s2 = s2.replace(line, "", expected)
applied.append("detail view: Penetrant Process removed from 3 previews")
open(P2, "w", encoding="utf-8").write(s2)

# ────────────────────────────────────────────────────────────────────
# 5. PDF — remove Penetrant Process from the three procedure tables
# ────────────────────────────────────────────────────────────────────
P3 = "src/lib/pdf/pipeline-report.ts"
s3 = open(P3, encoding="utf-8").read()
for line in (
    '        ["Penetrant Process", dptReport.dptPenetrantProcess],\n',
    '        ["Penetrant Process", vdptReport.dptPenetrantProcess],\n',
    '        ["Penetrant Process", tdptReport.tdptPenetrantProcess],\n',
):
    assert s3.count(line) == 1, f"pdf: found {s3.count(line)} of {line!r}"
    s3 = s3.replace(line, "", 1)
applied.append("pdf: Penetrant Process removed from 3 procedure tables")
open(P3, "w", encoding="utf-8").write(s3)

print("OK —", len(applied), "edit groups applied")
for a in applied:
    print("  ✓", a)
