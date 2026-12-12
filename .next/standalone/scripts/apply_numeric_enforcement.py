#!/usr/bin/env python3
"""Numeric enforcement across all report types (req 1 + 4):

- Single-number measurement fields switch to NumericTextInput /
  UnitSuffixInput(numericOnly) — typing AND paste are filtered to digits
  and one decimal separator; the fixed unit is a non-editable suffix.
- Compound-format fields (e.g. "10 mm × 10 mm", "L600 × T24", "2/4 MHz",
  user-defined custom columns) intentionally stay free text: they are not
  single numbers, and a digits-only field would corrupt legitimate data.
- PDF display wraps formatWithUnit(value, unit) so new bare numbers print
  WITH their unit while legacy text values print unchanged.
- NumericTextInput gains a forwarded `disabled` prop (UT rows need it).
- Metro FieldInput / CellInput gain numericOnly.
- saveHeader numeric check now also covers PIPING DPT + the newly
  converted cable-length / UTM surface-temperature fields.
"""
import re

PF = "src/components/views/pipeline-report-form-view.tsx"
MU = "src/components/views/metro-report-form-ui.tsx"
MV = "src/components/views/metro-report-form-view.tsx"
PD = "src/lib/pdf/pipeline-report.ts"


def rep(path, old, new, count=1):
    src = open(path).read()
    n = src.count(old)
    assert n == count, f"[{path}] expected {count}, found {n}: {old[:80]!r}"
    src = src.replace(old, new)
    open(path, "w").write(src)


# ═══ 1. NumericTextInput: forward `disabled` ═══
rep(PF, """function NumericTextInput({
  value,
  onChange,
  placeholder,
  inputClassName = "h-8 text-sm",
  allowNil = false,
  ariaLabel,
}: {
  value: string;
  onChange: (v: string) => void;
  placeholder?: string;
  inputClassName?: string;
  allowNil?: boolean;
  ariaLabel?: string;
}) {
  return (
    <Input
      type="text"
      inputMode="decimal"
      className={inputClassName}
      value={value}
      onChange={(e) => onChange(sanitizeNumericInput(e.target.value, allowNil))}
      placeholder={placeholder}
      aria-label={ariaLabel}
    />
  );
}""", """function NumericTextInput({
  value,
  onChange,
  placeholder,
  inputClassName = "h-8 text-sm",
  allowNil = false,
  ariaLabel,
  disabled = false,
}: {
  value: string;
  onChange: (v: string) => void;
  placeholder?: string;
  inputClassName?: string;
  allowNil?: boolean;
  ariaLabel?: string;
  disabled?: boolean;
}) {
  return (
    <Input
      type="text"
      inputMode="decimal"
      className={inputClassName}
      value={value}
      onChange={(e) => onChange(sanitizeNumericInput(e.target.value, allowNil))}
      placeholder={placeholder}
      aria-label={ariaLabel}
      disabled={disabled}
    />
  );
}""")

# ═══ 2. UT thickness readings N/E/S/W (mm) ═══
rep(PF, """                              <Input
                                type="number"
                                step="any"
                                className={`h-8 text-xs text-center ${row[stKey] === "Measured" ? "" : "bg-zinc-100"}`}
                                value={row[mmKey] as string}
                                onChange={(e) => updateRow(idx, { [mmKey]: e.target.value } as Partial<MeasurementRow>)}
                                disabled={row[stKey] !== "Measured"}
                              />""", """                              <NumericTextInput
                                inputClassName={`h-8 text-xs text-center ${row[stKey] === "Measured" ? "" : "bg-zinc-100"}`}
                                value={row[mmKey] as string}
                                onChange={(v) => updateRow(idx, { [mmKey]: v } as Partial<MeasurementRow>)}
                                disabled={row[stKey] !== "Measured"}
                                ariaLabel="Thickness reading in millimeters"
                              />""")

# ═══ 3. Pipeline age (years) ═══
rep(PF, """            <Input
              type="number"
              step="any"
              value={header.pipelineAgeYears}
              onChange={(e) => updateHeader("pipelineAgeYears", e.target.value)}
              placeholder="e.g. 12"
            />""", """            <NumericTextInput
              value={header.pipelineAgeYears}
              onChange={(v) => updateHeader("pipelineAgeYears", v)}
              placeholder="e.g. 12"
              ariaLabel="Pipeline age in years"
            />""")

# ═══ 4. Piping DPT params: numericOnly ═══
rep(PF, """                      <DptParamControl
                        fieldKey={fieldKey}
                        value={header[fieldKey]}
                        onChange={(v) => updateHeader(fieldKey, v)}
                        fallbackPlaceholder={placeholder}
                      />""", """                      <DptParamControl
                        fieldKey={fieldKey}
                        value={header[fieldKey]}
                        onChange={(v) => updateHeader(fieldKey, v)}
                        fallbackPlaceholder={placeholder}
                        numericOnly
                      />""")

# ═══ 5. DPT weld dimension: piping + vessel (identical blocks) ═══
rep(PF, """                      <UnitSuffixInput
                        unit="mm"
                        inputClassName="h-8 text-xs text-center"
                        value={row.weldDimension}
                        onChange={(v) => updateDptObservation(idx, { weldDimension: v })}
                        placeholder="e.g. 150"
                      />""", """                      <UnitSuffixInput
                        unit="mm"
                        numericOnly
                        inputClassName="h-8 text-xs text-center"
                        value={row.weldDimension}
                        onChange={(v) => updateDptObservation(idx, { weldDimension: v })}
                        placeholder="e.g. 150"
                      />""", count=2)

# ═══ 6. Piping DPT indication size (mm, "Nil" allowed) ═══
rep(PF, """                      <UnitSuffixInput
                        unit="mm"
                        inputClassName="h-8 text-xs text-center"
                        value={row.indicationSize}
                        onChange={(v) => updateDptObservation(idx, { indicationSize: v })}
                        placeholder="e.g. Nil"
                      />""", """                      <UnitSuffixInput
                        unit="mm"
                        numericOnly
                        allowNil
                        inputClassName="h-8 text-xs text-center"
                        value={row.indicationSize}
                        onChange={(v) => updateDptObservation(idx, { indicationSize: v })}
                        placeholder="e.g. Nil"
                      />""")

# ═══ 7. Tank DPT weld dimension ═══
rep(PF, """                      <UnitSuffixInput
                        unit="mm"
                        inputClassName="h-8 text-xs text-center"
                        value={row.weldDimension}
                        onChange={(v) => updateTdptRow(idx, { weldDimension: v })}
                        placeholder="e.g. 150"
                      />""", """                      <UnitSuffixInput
                        unit="mm"
                        numericOnly
                        inputClassName="h-8 text-xs text-center"
                        value={row.weldDimension}
                        onChange={(v) => updateTdptRow(idx, { weldDimension: v })}
                        placeholder="e.g. 150"
                      />""")

# ═══ 8. VWS / TWS cable length (numeric metres; cable type stays text) ═══
for key, updater in (("vws", "updateHeader"), ("tws", "updateHeader")):
    rep(PF, f"""                {{([
                  ["Cable Length", "{key}CableLength", "e.g. 2.0 meters"],
                  ["Cable Type", "{key}CableType", "e.g. Coaxial"],
                ] as const).map(([label, fieldKey, placeholder]) => (
                  <tr key={{fieldKey}} className="border-b border-zinc-200">
                    <td className="bg-[#f1f4f9] border-r border-zinc-200 px-3 py-2 font-medium text-zinc-700">
                      {{label}}
                    </td>
                    <td className="px-2 py-1.5">
                      <Input
                        className="h-8 text-sm"
                        value={{header[fieldKey]}}
                        onChange={{(e) => {updater}(fieldKey, e.target.value)}}
                        placeholder={{placeholder}}
                      />
                    </td>
                  </tr>
                ))}}""", f"""                {{([
                  ["Cable Length", "{key}CableLength", "e.g. 2.0"],
                  ["Cable Type", "{key}CableType", "e.g. Coaxial"],
                ] as const).map(([label, fieldKey, placeholder]) => (
                  <tr key={{fieldKey}} className="border-b border-zinc-200">
                    <td className="bg-[#f1f4f9] border-r border-zinc-200 px-3 py-2 font-medium text-zinc-700">
                      {{label}}
                    </td>
                    <td className="px-2 py-1.5">
                      {{fieldKey === "{key}CableLength" ? (
                        <UnitSuffixInput
                          unit="m"
                          numericOnly
                          inputClassName="h-8 text-sm"
                          value={{header[fieldKey]}}
                          onChange={{(v) => {updater}(fieldKey, v)}}
                          placeholder={{placeholder}}
                        />
                      ) : (
                        <Input
                          className="h-8 text-sm"
                          value={{header[fieldKey]}}
                          onChange={{(e) => {updater}(fieldKey, e.target.value)}}
                          placeholder={{placeholder}}
                        />
                      )}}
                    </td>
                  </tr>
                ))}}""")

# ═══ 9. Probe frequency cells (VWS / TWS probe grid) ═══
for key, updater in (("Vws", "updateVwsProbe"), ("Tws", "updateTwsProbe")):
    rep(PF, f"""                        <Input
                          className="h-8 text-xs"
                          value={{probe.frequency}}
                          onChange={{(e) => {updater}(idx, {{ frequency: e.target.value }})}}
                          placeholder="e.g. 4 MHz"
                        />""", f"""                        <UnitSuffixInput
                          unit="MHz"
                          numericOnly
                          inputClassName="h-8 text-xs"
                          value={{probe.frequency}}
                          onChange={{(v) => {updater}(idx, {{ frequency: v }})}}
                          placeholder="e.g. 4"
                        />""")

# ═══ 10. Result-row probe frequency (VWS / TWS; datalist removed — it held
#         unit-bearing suggestions incompatible with numeric entry) ═══
for key, updater, sug in (("vws", "updateVwsRow", "VWS_PROBE_FREQUENCY_SUGGESTIONS"),
                          ("tws", "updateTwsRow", "TWS_PROBE_FREQUENCY_SUGGESTIONS")):
    rep(PF, f"""                      <Input
                        className="h-8 text-xs"
                        list={{`{key}-frequency-suggestions-${{idx}}`}}
                        value={{row.probeFrequency}}
                        onChange={{(e) => {updater}(idx, {{ probeFrequency: e.target.value }})}}
                        placeholder="e.g. 4 MHz"
                      />
                      <datalist id={{`{key}-frequency-suggestions-${{idx}}`}}>
                        {{{sug}.map((s) => <option key={{s}} value={{s}} />)}}
                      </datalist>""", f"""                      <UnitSuffixInput
                        unit="MHz"
                        numericOnly
                        inputClassName="h-8 text-xs"
                        value={{row.probeFrequency}}
                        onChange={{(v) => {updater}(idx, {{ probeFrequency: v }})}}
                        placeholder="e.g. 4"
                      />""")
    rep(PF, f'const {sug} = ["1 MHz", "2 MHz", "2.5 MHz", "4 MHz", "5 MHz", "7.5 MHz", "10 MHz"];\n', "")

# ═══ 11. VUTM / TUTM surface temperature (°C span stays beside) ═══
for key in ("vutm", "tutm"):
    rep(PF, f"""                        <Input
                          className="h-8 text-sm w-32"
                          inputMode="decimal"
                          value={{header.{key}SurfaceTemperature}}
                          onChange={{(e) => updateHeader("{key}SurfaceTemperature", e.target.value)}}
                          placeholder="e.g. 32"
                        />""", f"""                        <NumericTextInput
                          inputClassName="h-8 text-sm w-32"
                          value={{header.{key}SurfaceTemperature}}
                          onChange={{(v) => updateHeader("{key}SurfaceTemperature", v)}}
                          placeholder="e.g. 32"
                          ariaLabel="Surface temperature in degrees Celsius"
                        />""")

# ═══ 12. VUTM nominal thickness (vertical dirRow + horizontal row) ═══
rep(PF, """                              <Input
                                className="h-8 text-xs"
                                inputMode="decimal"
                                value={dirRow.nominalThickness}
                                onChange={(e) => updateVutmShellRow(idx, { nominalThickness: e.target.value })}
                                placeholder="mm"
                              />""", """                              <NumericTextInput
                                inputClassName="h-8 text-xs"
                                value={dirRow.nominalThickness}
                                onChange={(v) => updateVutmShellRow(idx, { nominalThickness: v })}
                                placeholder="e.g. 12"
                                ariaLabel="Nominal thickness in millimeters"
                              />""")
rep(PF, """                              <Input
                                className="h-8 text-xs"
                                inputMode="decimal"
                                value={row.nominalThickness}
                                onChange={(e) => updateVutmShellRow(idx, { nominalThickness: e.target.value })}
                                placeholder="mm"
                              />""", """                              <NumericTextInput
                                inputClassName="h-8 text-xs"
                                value={row.nominalThickness}
                                onChange={(v) => updateVutmShellRow(idx, { nominalThickness: v })}
                                placeholder="e.g. 12"
                                ariaLabel="Nominal thickness in millimeters"
                              />""")

# ═══ 13. TUTM nominal thickness ═══
rep(PF, """                          <Input
                            className="h-8 text-xs"
                            inputMode="decimal"
                            value={row.nominalThickness}
                            onChange={(e) => updateTutmRow(idx, { nominalThickness: e.target.value })}
                            placeholder="mm"
                          />""", """                          <NumericTextInput
                            inputClassName="h-8 text-xs"
                            value={row.nominalThickness}
                            onChange={(v) => updateTutmRow(idx, { nominalThickness: v })}
                            placeholder="e.g. 12"
                            ariaLabel="Nominal thickness in millimeters"
                          />""")

# ═══ 14. VUTM / TUTM LW probe size ("mm Ø" fixed suffix) ═══
for key, updater in (("Vutm", "updateVutmLwProbe"), ("Tutm", "updateTutmLwProbe")):
    rep(PF, f"""                          <Input
                            className="h-8 text-xs"
                            value={{probe.probeSize}}
                            onChange={{(e) => {updater}(idx, {{ probeSize: e.target.value }})}}
                            placeholder="e.g. 10 mm Ø"
                          />""", f"""                          <UnitSuffixInput
                            unit="mm Ø"
                            numericOnly
                            inputClassName="h-8 text-xs"
                            value={{probe.probeSize}}
                            onChange={{(v) => {updater}(idx, {{ probeSize: v }})}}
                            placeholder="e.g. 10"
                          />""")

# ═══ 15. saveHeader: piping DPT was gated out; add it + new header fields ═══
rep(PF, """      if (header.reportType === "VESSEL_DPT" || header.reportType === "PIPELINE_DPT") {
        if (IS_VESSEL_REPORT) {
          check("Surface Temperature", header.dptSurfaceTemperature);
          check("Drying Time After Pre-cleaning", header.dptDryingTimeAfterPreCleaning);
          check("Penetrating Time", header.dptPenetratingTime);
          check("Development Time", header.dptDevelopmentTime);
          check("Interpretation Time", header.dptInterpretationTime);
          dptObservations.forEach((r, i) => check(`Photograph/observation row ${i + 1} — Size of Indication`, r.indicationSize, true));
        }
      }""", """      if (header.reportType === "VESSEL_DPT" || header.reportType === "PIPELINE_DPT") {
        check("Surface Temperature", header.dptSurfaceTemperature);
        check("Drying Time After Pre-cleaning", header.dptDryingTimeAfterPreCleaning);
        check("Penetrating Time", header.dptPenetratingTime);
        check("Development Time", header.dptDevelopmentTime);
        check("Interpretation Time", header.dptInterpretationTime);
        dptObservations.forEach((r, i) => check(`Photograph/observation row ${i + 1} — Size of Indication`, r.indicationSize, true));
      }""")

# ═══ 16. Metro UI: numericOnly for FieldInput (+ shared sanitizer) ═══
rep(MU, """export function FieldInput({
  label,
  value,
  onChange,
  placeholder,
  className,
  type = "text",
  readOnly = false,
}: {
  label: string;
  value: string;
  onChange?: (v: string) => void;
  placeholder?: string;
  className?: string;
  type?: string;
  // Fixed / auto-filled field (e.g. the synchronized Report Header values in
  // General Report Information) — displayed like a field but not editable.
  readOnly?: boolean;
}) {
  return (
    <div className={`space-y-1 ${className ?? ""}`}>
      <Label className="text-xs font-semibold text-zinc-700">{label}</Label>
      <Input
        type={type}
        value={value}
        placeholder={placeholder}
        onChange={(e) => onChange?.(e.target.value)}
        readOnly={readOnly}
        className={`h-8 text-sm ${readOnly ? "cursor-not-allowed bg-zinc-50 text-zinc-600" : ""}`}
      />
    </div>
  );
}""", """// Digits-and-one-decimal filter for numeric measurement fields — applied
// to typed AND pasted text (paste is just an onChange event). Legacy saved
// values still display as loaded; only new input is restricted.
export function sanitizeNumericInput(value: string): string {
  const firstDot = value.indexOf(".");
  const whole = value.slice(0, firstDot < 0 ? value.length : firstDot + 1).replace(/[^0-9]/g, "");
  const rest = firstDot < 0 ? "" : value.slice(firstDot + 1).replace(/[^0-9]/g, "");
  return whole + (firstDot < 0 ? "" : "." + rest);
}

export function FieldInput({
  label,
  value,
  onChange,
  placeholder,
  className,
  type = "text",
  readOnly = false,
  numericOnly = false,
}: {
  label: string;
  value: string;
  onChange?: (v: string) => void;
  placeholder?: string;
  className?: string;
  type?: string;
  // Fixed / auto-filled field (e.g. the synchronized Report Header values in
  // General Report Information) — displayed like a field but not editable.
  readOnly?: boolean;
  // Strict numeric field: rejects letters / text while typing or pasting.
  numericOnly?: boolean;
}) {
  return (
    <div className={`space-y-1 ${className ?? ""}`}>
      <Label className="text-xs font-semibold text-zinc-700">{label}</Label>
      <Input
        type={type}
        inputMode={numericOnly ? "decimal" : undefined}
        value={value}
        placeholder={placeholder}
        onChange={(e) => onChange?.(numericOnly ? sanitizeNumericInput(e.target.value) : e.target.value)}
        readOnly={readOnly}
        className={`h-8 text-sm ${readOnly ? "cursor-not-allowed bg-zinc-50 text-zinc-600" : ""}`}
      />
    </div>
  );
}""")

# ═══ 17. Metro view: CellInput numericOnly + apply to numeric cells ═══
rep(MV, """function CellInput({ value, onChange, placeholder }: { value: string; onChange: (v: string) => void; placeholder?: string }) {
  return <Input value={value} placeholder={placeholder} onChange={(e) => onChange(e.target.value)} className="h-7 text-xs" />;
}""", """function CellInput({ value, onChange, placeholder, numericOnly = false }: { value: string; onChange: (v: string) => void; placeholder?: string; numericOnly?: boolean }) {
  return <Input value={value} placeholder={placeholder} inputMode={numericOnly ? "decimal" : undefined} onChange={(e) => onChange(numericOnly ? sanitizeNumericInput(e.target.value) : e.target.value)} className="h-7 text-xs" />;
}""")
rep(MV, """import {
  FieldInput,
  FieldSelect,""", """import {
  FieldInput,
  FieldSelect,
  sanitizeNumericInput,""")

rep(MV, 'case "joint": return <CellInput value={String(r.joint ?? "")} onChange={(v) => updateRow(String(r.id), "joint", v)} placeholder="No. of joints" />;',
        'case "joint": return <CellInput numericOnly value={String(r.joint ?? "")} onChange={(v) => updateRow(String(r.id), "joint", v)} placeholder="No. of joints" />;')
rep(MV, 'case "meter": return <CellInput value={String(r.meter ?? "")} onChange={(v) => updateRow(String(r.id), "meter", v)} placeholder="No. of meters" />;',
        'case "meter": return <CellInput numericOnly value={String(r.meter ?? "")} onChange={(v) => updateRow(String(r.id), "meter", v)} placeholder="No. of meters" />;')
rep(MV, 'case "qty": return <CellInput value={String(r.qty ?? "")} onChange={(v) => updateRow(String(r.id), "qty", v)} />;',
        'case "qty": return <CellInput numericOnly value={String(r.qty ?? "")} onChange={(v) => updateRow(String(r.id), "qty", v)} />;')
rep(MV, '<FieldInput label="Penetrant Time" value={String(state.penetrantTime ?? "")} onChange={(v) => set("penetrantTime", v)} />',
        '<FieldInput label="Penetrant Time" numericOnly value={String(state.penetrantTime ?? "")} onChange={(v) => set("penetrantTime", v)} placeholder="e.g. 10" />')
rep(MV, '<FieldInput label="Developing Time" value={String(state.developingTime ?? "")} onChange={(v) => set("developingTime", v)} />',
        '<FieldInput label="Developing Time" numericOnly value={String(state.developingTime ?? "")} onChange={(v) => set("developingTime", v)} placeholder="e.g. 10" />')
rep(MV, '<FieldInput label="Surface Temperature" value={String(state.surfaceTemperature ?? "")} onChange={(v) => set("surfaceTemperature", v)} />',
        '<FieldInput label="Surface Temperature" numericOnly value={String(state.surfaceTemperature ?? "")} onChange={(v) => set("surfaceTemperature", v)} placeholder="e.g. 32" />')
rep(MV, '<td className="border p-1"><CellInput value={String(p.referenceDb ?? "")} onChange={(v) => updateProbe(String(p.id), "referenceDb", v)} /></td>',
        '<td className="border p-1"><CellInput numericOnly value={String(p.referenceDb ?? "")} onChange={(v) => updateProbe(String(p.id), "referenceDb", v)} /></td>')
rep(MV, '<td className="border p-1"><CellInput value={String(p.scanningDb ?? "")} onChange={(v) => updateProbe(String(p.id), "scanningDb", v)} /></td>',
        '<td className="border p-1"><CellInput numericOnly value={String(p.scanningDb ?? "")} onChange={(v) => updateProbe(String(p.id), "scanningDb", v)} /></td>')
rep(MV, '<td className="border p-1"><CellInput value={String(r.numberOfJoints ?? "")} onChange={(v) => updateRow(String(r.id), "numberOfJoints", v)} /></td>',
        '<td className="border p-1"><CellInput numericOnly value={String(r.numberOfJoints ?? "")} onChange={(v) => updateRow(String(r.id), "numberOfJoints", v)} /></td>')
rep(MV, '<td className="border p-1"><CellInput value={String(r.totalMeter ?? "")} onChange={(v) => updateRow(String(r.id), "totalMeter", v)} placeholder="e.g. 8 M" /></td>',
        '<td className="border p-1"><CellInput numericOnly value={String(r.totalMeter ?? "")} onChange={(v) => updateRow(String(r.id), "totalMeter", v)} placeholder="e.g. 8" /></td>')

# ═══ 18. PDF: print the fixed unit for newly numeric fields ═══
rep(PD, 'drawVwsParamRow("Cable Length", vwsReport.vwsCableLength);',
        'drawVwsParamRow("Cable Length", formatWithUnit(vwsReport.vwsCableLength, "m"));')
rep(PD, 'drawTwsParamRow("Cable Length", twsReport.twsCableLength);',
        'drawTwsParamRow("Cable Length", formatWithUnit(twsReport.twsCableLength, "m"));')
rep(PD, 'drawUtmParamRow("Surface Temperature", utmReport.vutmSurfaceTemperature);',
        'drawUtmParamRow("Surface Temperature", formatWithUnit(utmReport.vutmSurfaceTemperature, "°C"));')
rep(PD, 'drawTutmParamRow("Surface Temperature", tutmReport.tutmSurfaceTemperature);',
        'drawTutmParamRow("Surface Temperature", formatWithUnit(tutmReport.tutmSurfaceTemperature, "°C"));')
rep(PD, '          probe.frequency ?? "",\n', '          formatWithUnit(probe.frequency ?? "", "MHz"),\n', count=2)
rep(PD, '          String(probe.probeSize ?? ""),\n', '          formatWithUnit(String(probe.probeSize ?? ""), "mm Ø"),\n', count=2)
rep(PD, '          obs.probeFrequency ?? "",\n', '          formatWithUnit(obs.probeFrequency ?? "", "MHz"),\n', count=2)

print("numeric enforcement applied across pipeline + metro forms and PDF display")
