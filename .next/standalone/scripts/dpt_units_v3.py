#!/usr/bin/env python3
"""DPT reports v3 (Vessel / Piping / Tank):
1. Type of Indication in the Inspection Results tables → strict dropdown
   (DptSelectControl) with the existing predefined options + "Custom"
   (separate text input). No free typing in the dropdown, Backspace /
   Delete cannot erase a selection.
2. Automatic unit display: a shared formatWithUnit() helper appends
   mm / minutes / °C / Lux at display time only. Form inputs get a unit
   suffix hint; report preview and PDF show "56 mm", "10 minutes",
   "32 °C", … Values stay clean in the database; text values ("56 mm",
   "Nil", "1000 Lux") are never double-appended.
Untouched: MPT / UT / Weld Scan / Metro, other DPT structure & workflows.
"""
applied = []

# ────────────────────────────────────────────────────────────────────
# 1. Form view
# ────────────────────────────────────────────────────────────────────
P = "src/components/views/pipeline-report-form-view.tsx"
s = open(P, encoding="utf-8").read()
FORM_DONE = 'UnitSuffixInput' in s

if not FORM_DONE:
  # 1a. import the shared formatter
  old = 'import { Button } from "@/components/ui/button";'
  new = 'import { formatWithUnit, isBareNumber } from "@/lib/dpt-units";\nimport { Button } from "@/components/ui/button";'
  assert s.count(old) == 1
  s = s.replace(old, new, 1)
  applied.append("form: import formatWithUnit / isBareNumber")

  # 1b. widget map: units on the numeric fields + Lighting (custom entry)
  old = """const DPT_PARAM_WIDGETS: Record<string, { kind: "select" | "numeric"; options?: string[]; placeholder: string }> = {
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
  new = """// `unit` drives the automatic unit display: numeric inputs show it as a
  // suffix hint while typing (users enter just the number) and the value is
  // rendered with the unit in the report preview and PDF via
  // formatWithUnit(). For "select" fields the unit applies to the Custom
  // entry input / custom display value (e.g. Lighting Equipment "1200" →
  // "1200 Lux"); preset options already containing the unit are never
  // double-appended.
  const DPT_PARAM_WIDGETS: Record<string, { kind: "select" | "numeric"; options?: string[]; placeholder: string; unit?: string }> = {
    dptSurfacePreparation: { kind: "select", options: DPT_SURFACE_PREPARATION_OPTIONS, placeholder: "Select surface preparation" },
    dptSurfaceTemperature: { kind: "numeric", placeholder: "e.g. 32", unit: "°C" },
    dptMethodOfPreCleaning: { kind: "select", options: DPT_METHOD_OF_PRE_CLEANING_OPTIONS, placeholder: "Select pre-cleaning method" },
    dptDryingTimeAfterPreCleaning: { kind: "numeric", placeholder: "e.g. 5", unit: "minutes" },
    dptPostCleaning: { kind: "select", options: DPT_POST_CLEANING_OPTIONS, placeholder: "Select post cleaning" },
    dptPenetrantType: { kind: "select", options: DPT_PENETRANT_TYPE_OPTIONS, placeholder: "Select penetrant type" },
    dptMethodOfApplyingPenetrant: { kind: "select", options: DPT_APPLYING_PENETRANT_OPTIONS, placeholder: "Select application method" },
    dptMethodOfRemovingExcessPenetrant: { kind: "select", options: DPT_REMOVING_EXCESS_PENETRANT_OPTIONS, placeholder: "Select removal method" },
    dptMethodOfApplyingDeveloper: { kind: "select", options: DPT_APPLYING_DEVELOPER_OPTIONS, placeholder: "Select developer application" },
    dptPenetratingTime: { kind: "numeric", placeholder: "e.g. 10", unit: "minutes" },
    dptDevelopmentTime: { kind: "numeric", placeholder: "e.g. 10", unit: "minutes" },
    dptInterpretationTime: { kind: "numeric", placeholder: "e.g. 5", unit: "minutes" },
    dptLightingEquipment: { kind: "select", options: DPT_LIGHTING_EQUIPMENT_OPTIONS, placeholder: "Select lighting equipment", unit: "Lux" },
  };"""
  assert s.count(old) == 1
  s = s.replace(old, new, 1)
  applied.append("form: widget map gains unit config (°C / minutes / Lux)")

  # 1c. UnitSuffixInput component (before DptSelectControl)
  old = """// One strict DPT dropdown (DPT redesign v2): a real <Select> the user can
  // only pick from"""
  new = """// Numeric DPT input with an automatic unit suffix (DPT redesign v3). The
  // user types just the number; the unit (mm / minutes / °C / …) is shown
  // as a non-editable suffix inside the field while the value is empty or a
  // bare number. Values that already carry text (their own unit, "Nil", …)
  // hide the suffix, so a unit can never be doubled.
  function UnitSuffixInput({
    value,
    onChange,
    placeholder,
    unit,
    inputClassName = "h-8 text-sm",
  }: {
    value: string;
    onChange: (v: string) => void;
    placeholder?: string;
    unit?: string;
    inputClassName?: string;
  }) {
    const showUnit = !!unit && (value.trim() === "" || isBareNumber(value));
    const padClass = showUnit ? (unit && unit.length > 3 ? "pr-14" : "pr-10") : "";
    return (
      <div className="relative">
        <Input
          type="text"
          inputMode="decimal"
          className={`${inputClassName} ${padClass}`}
          value={value}
          onChange={(e) => onChange(e.target.value)}
          placeholder={placeholder}
        />
        {showUnit && (
          <span className="pointer-events-none absolute right-2 top-1/2 -translate-y-1/2 text-[10px] font-medium text-muted-foreground">
            {unit}
          </span>
        )}
      </div>
    );
  }

  // One strict DPT dropdown (DPT redesign v2): a real <Select> the user can
  // only pick from"""
  assert s.count(old) == 1
  s = s.replace(old, new, 1)
  applied.append("form: UnitSuffixInput component added")

  # 1d. DptSelectControl: add compact + customUnit props
  old = """function DptSelectControl({
    value,
    onChange,
    options,
    placeholder,
  }: {
    value: string;
    onChange: (v: string) => void;
    options: string[];
    placeholder: string;
  }) {"""
  new = """function DptSelectControl({
    value,
    onChange,
    options,
    placeholder,
    compact = false,
    customUnit,
  }: {
    value: string;
    onChange: (v: string) => void;
    options: string[];
    placeholder: string;
    /** Compact styling for use inside table cells. */
    compact?: boolean;
    /** Unit shown as a suffix on the Custom entry input (e.g. "Lux"). */
    customUnit?: string;
  }) {"""
  assert s.count(old) == 1
  s = s.replace(old, new, 1)

  old = """  const dropdownKey = showCustom ? "Custom" : matchesPreset ? value : "";
    return (
      <div className="flex flex-col gap-1.5">
        <Select
          value={dropdownKey || undefined}
          onValueChange={(key) => {
            if (key === "Custom") {
              // Switch to Custom mode. If the current value is a preset
              // option, start from an empty custom entry; if a custom value
              // was already typed, keep it for editing.
              setShowCustom(true);
              if (matchesPreset) setLocalValue("");
            } else {
              // A predefined option was picked — hide the custom input and
              // store the option text itself.
              setShowCustom(false);
              setLocalValue(key);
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
            onChange={(e) => setLocalValue(e.target.value)}
            placeholder="Enter custom value"
          />
        )}
      </div>
    );
  }"""
  new = """  const dropdownKey = showCustom ? "Custom" : matchesPreset ? value : "";
    const controlClass = compact ? "h-8 text-xs" : "h-8 text-sm";
    const showCustomUnit = !!customUnit && (value.trim() === "" || isBareNumber(value));
    return (
      <div className={compact ? "flex flex-col gap-1" : "flex flex-col gap-1.5"}>
        <Select
          value={dropdownKey || undefined}
          onValueChange={(key) => {
            if (key === "Custom") {
              // Switch to Custom mode. If the current value is a preset
              // option, start from an empty custom entry; if a custom value
              // was already typed, keep it for editing.
              setShowCustom(true);
              if (matchesPreset) setLocalValue("");
            } else {
              // A predefined option was picked — hide the custom input and
              // store the option text itself.
              setShowCustom(false);
              setLocalValue(key);
            }
          }}
        >
          <SelectTrigger className={controlClass}>
            <SelectValue placeholder={placeholder || "Select"} />
          </SelectTrigger>
          <SelectContent>
            {opts.map((o) => (
              <SelectItem key={o} value={o}>{o}</SelectItem>
            ))}
          </SelectContent>
        </Select>
        {showCustom && (
          <div className="relative">
            <Input
              className={`${controlClass} ${showCustomUnit ? "pr-10" : ""}`}
              value={value}
              onChange={(e) => setLocalValue(e.target.value)}
              placeholder="Enter custom value"
            />
            {showCustomUnit && (
              <span className="pointer-events-none absolute right-2 top-1/2 -translate-y-1/2 text-[10px] font-medium text-muted-foreground">
                {customUnit}
              </span>
            )}
          </div>
        )}
      </div>
    );
  }"""
  assert s.count(old) == 1
  s = s.replace(old, new, 1)
  applied.append("form: DptSelectControl compact + customUnit support")

  # 1e. DptParamControl: numeric branch → UnitSuffixInput; select branch → customUnit
  old = """  if (widget?.kind === "numeric") {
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
    }"""
  new = """  if (widget?.kind === "numeric") {
      return (
        <UnitSuffixInput
          value={value}
          onChange={onChange}
          placeholder={widget.placeholder}
          unit={widget.unit}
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
          customUnit={widget.unit}
        />
      );
    }"""
  assert s.count(old) == 1
  s = s.replace(old, new, 1)
  applied.append("form: numeric params get unit suffix; select gets customUnit")

  # 1f. Type of Indication → strict dropdown (piping + vessel share one code)
  old = """                      <Input
                          className="h-8 text-xs"
                          list="dpt-indication-type-options"
                          value={row.indicationType}
                          onChange={(e) => updateDptObservation(idx, { indicationType: e.target.value })}
                          placeholder="Select or type"
                        />"""
  new = """                      <DptSelectControl
                          compact
                          value={row.indicationType}
                          onChange={(v) => updateDptObservation(idx, { indicationType: v })}
                          options={DPT_INDICATION_TYPE_OPTIONS}
                          placeholder="Select indication type"
                        />"""
  assert s.count(old) == 2
  s = s.replace(old, new, 2)

  old = """                      <Input
                          className="h-8 text-xs"
                          list="dpt-indication-type-options"
                          value={row.indicationType}
                          onChange={(e) => updateTdptRow(idx, { indicationType: e.target.value })}
                          placeholder="Select or type"
                        />"""
  new = """                      <DptSelectControl
                          compact
                          value={row.indicationType}
                          onChange={(v) => updateTdptRow(idx, { indicationType: v })}
                          options={DPT_INDICATION_TYPE_OPTIONS}
                          placeholder="Select indication type"
                        />"""
  assert s.count(old) == 1
  s = s.replace(old, new, 1)
  applied.append("form: Type of Indication → strict dropdown ×3 (options + Custom)")

  # 1g. Size of Indication → UnitSuffixInput with mm
  old = """                      <Input
                          type="text"
                          inputMode="decimal"
                          className="h-8 text-xs text-center"
                          value={row.indicationSize}
                          onChange={(e) => updateDptObservation(idx, { indicationSize: e.target.value })}
                          placeholder="e.g. Nil"
                        />"""
  new = """                      <UnitSuffixInput
                          unit="mm"
                          inputClassName="h-8 text-xs text-center"
                          value={row.indicationSize}
                          onChange={(v) => updateDptObservation(idx, { indicationSize: v })}
                          placeholder="e.g. Nil"
                        />"""
  assert s.count(old) == 2
  s = s.replace(old, new, 2)

  old = """                      <Input
                          type="text"
                          inputMode="decimal"
                          className="h-8 text-xs text-center"
                          value={row.indicationSize}
                          onChange={(e) => updateTdptRow(idx, { indicationSize: e.target.value })}
                          placeholder="e.g. Nil"
                        />"""
  new = """                      <UnitSuffixInput
                          unit="mm"
                          inputClassName="h-8 text-xs text-center"
                          value={row.indicationSize}
                          onChange={(v) => updateTdptRow(idx, { indicationSize: v })}
                          placeholder="e.g. Nil"
                        />"""
  assert s.count(old) == 1
  s = s.replace(old, new, 1)
  applied.append("form: Size of Indication → mm suffix input ×3")

  # 1h. remove the three shared datalist blocks (comment + element)
  old = """            {/* Shared suggestion list for the Type of Indication cells —
                  every row's input references this one datalist. Typing a
                  custom value is always allowed. */}
              <datalist id="dpt-indication-type-options">
                {DPT_INDICATION_TYPE_OPTIONS.map((t) => (
                  <option key={t} value={t} />
                ))}
              </datalist>
  """
  assert s.count(old) == 3
  s = s.replace(old, "", 3)
  applied.append("form: 3 indication datalists removed")

open(P, "w", encoding="utf-8").write(s)

# ────────────────────────────────────────────────────────────────────
# 2. Detail view — format values in the three previews
# ────────────────────────────────────────────────────────────────────
P2 = "src/components/views/pipeline-report-detail-view.tsx"
s2 = open(P2, encoding="utf-8").read()

old = 'import { Button } from "@/components/ui/button";'
assert s2.count(old) == 1
s2 = s2.replace(old, 'import { formatWithUnit } from "@/lib/dpt-units";\nimport { Button } from "@/components/ui/button";', 1)

# (label, raw value expr, unit) — piping (20-space) and vessel (22-space)
# previews share the same dpt fields but differ in indentation; tank rows
# use tdpt fields (16-space).
def wrap(label, expr, unit, indent):
    raw = f'{indent}["{label}", {expr}],\n'
    fmt = f'{indent}["{label}", formatWithUnit({expr}, "{unit}")],\n'
    return raw, fmt

def labelToField(label: str) -> str:
    """'Drying Time After Pre-cleaning' → 'DryingTimeAfterPreCleaning'."""
    parts = re.split(r"[ \-]+", label)
    return "".join(p[0].upper() + p[1:] for p in parts)


pairs = [
    ("Surface Temperature", "°C"),
    ("Drying Time After Pre-cleaning", "minutes"),
    ("Penetrating Time", "minutes"),
    ("Development Time", "minutes"),
    ("Interpretation Time", "minutes"),
    ("Lighting Equipment", "Lux"),
]
count_repl = 0
for label, unit in pairs:
    for expr in (f"report.dpt{labelToField(label)}", f"report.tdpt{labelToField(label)}"):
        for indent in ("                    ", "                      ", "                "):
            raw, fmt = wrap(label, expr, unit, indent)
            c = s2.count(raw)
            if c:
                s2 = s2.replace(raw, fmt)
                count_repl += c
applied.append(f"detail view: {count_repl} parameter rows formatted with units")

# results tables: Size of Indication cells (piping obs / vessel obs / tank)
# Tank DPT cell: scoped by its unique Type-of-Indication neighbour (the
# Tank MPT table has the identical size cell but a different column order).
old_frag = '''<td className="border border-zinc-300 px-2 py-1 text-center">{row.indicationType || "—"}</td>
                            <td className="border border-zinc-300 px-2 py-1 text-center">{row.indicationSize || "—"}</td>'''
new_frag = '''<td className="border border-zinc-300 px-2 py-1 text-center">{row.indicationType || "—"}</td>
                            <td className="border border-zinc-300 px-2 py-1 text-center">{formatWithUnit(row.indicationSize, "mm") || "—"}</td>'''
c = s2.count(old_frag)
assert c == 1, f"tdpt size cell: expected 1, found {c}"
s2 = s2.replace(old_frag, new_frag, 1)
# piping + vessel DPT observation cells
old_frag = '<td className="border border-zinc-300 px-2 py-1 text-center">{obs.indicationSize ?? "—"}</td>'
new_frag = '<td className="border border-zinc-300 px-2 py-1 text-center">{formatWithUnit(obs.indicationSize, "mm") ?? "—"}</td>'
c = s2.count(old_frag)
assert c == 3, f"obs size cells: expected 3, found {c}"
s2 = s2.replace(old_frag, new_frag)
applied.append("detail view: Size of Indication cells formatted (4 DPT tables incl. 2nd obs table)")

open(P2, "w", encoding="utf-8").write(s2)

# ────────────────────────────────────────────────────────────────────
# 3. PDF — format procedure rows and results size values
# ────────────────────────────────────────────────────────────────────
P3 = "src/lib/pdf/pipeline-report.ts"
s3 = open(P3, encoding="utf-8").read()

old = 'import PDFDocument from "pdfkit";'
assert s3.count(old) == 1
s3 = s3.replace(old, 'import { formatWithUnit } from "../dpt-units";\nimport PDFDocument from "pdfkit";', 1)

# procedure rows ×3 branches (dpt / vdpt / tdpt)
count_pdf = 0
for var in ("dptReport.dpt", "vdptReport.dpt", "tdptReport.tdpt"):
    for label, unit in pairs:
        raw = f'["{label}", {var}{labelToField(label)}],\n'
        fmt = f'["{label}", formatWithUnit({var}{labelToField(label)}, "{unit}")],\n'
        c = s3.count(raw)
        assert c == 1, f"pdf: expected 1, found {c} of {raw!r}"
        s3 = s3.replace(raw, fmt)
        count_pdf += 1
applied.append(f"pdf: {count_pdf} procedure rows formatted with units")

# results size values ×3 map sites
old = 'size: String(o.indicationSize ?? ""),'
assert s3.count(old) == 3
s3 = s3.replace(old, 'size: formatWithUnit(o.indicationSize, "mm"),', 3)
applied.append("pdf: Size of Indication values formatted ×3")

open(P3, "w", encoding="utf-8").write(s3)

print("OK —", len(applied), "edit groups applied")
for a in applied:
    print("  ✓", a)
