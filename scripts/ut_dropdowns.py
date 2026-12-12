#!/usr/bin/env python3
"""UT form dropdowns (round 33): reuse existing option lists + the Piping
dropdown design in the Vessel UT and Tank UT sections.

Mapping (field → existing source list, all already in the software):
- Equipment Make / Model → WS_MACHINE_MAKES / WS_MACHINE_MODELS (Piping Weld
  Scan instrument table; the same ConsumableSelector Vessel/Tank Weld Scan
  already use) — Other / Custom free text retained.
- Type of Crystal → VUTM_CRYSTAL_SUGGESTIONS (existing UT list).
- Method → VUTM_METHOD_SUGGESTIONS (existing UT list).
- Couplant → VUTM_COUPLANT_SUGGESTIONS (existing UT list; superset of the
  metrology UT_COUPLANTS).
- Surface Preparation → DPT_SURFACE_PREPARATION_OPTIONS (Piping DPT/MPT —
  Grinding / Buffing / Wire Brushing).
- Calibration Block Dimension / MOC → CALIBRATION_BLOCK_OPTIONS (the same
  five canonical blocks the Piping Weld Scan field selects from), stored
  legacy free-text stays selectable.
- Probe grid Frequency → UT_FREQUENCIES (metrology UT probe table), stored
  free-text stays selectable.
- Unchanged free text (no list exists anywhere / numeric semantics):
  Equipment Serial Number, Testing Standard, Acceptance Criteria, UT
  Procedure, Cable Length and Type, Surface Finish, Surface Temperature,
  probe Size (mm Ø element diameter — metro UT_PROBE_SIZES is crystal
  dimensions, a different meaning), probe S.No.

Editor-only change: PDF rendering and all stored values untouched."""

FAIL = []

def rep(src, old, new, count, tag):
    n = src.count(old)
    if n != count:
        FAIL.append(f"{tag}: expected {count}, found {n}")
        return src
    return src.replace(old, new)

F = "src/components/views/pipeline-report-form-view.tsx"
s = open(F).read()

# ── 0. import UT_FREQUENCIES from the metrology form library ──
s = rep(s, '''import {
  vutmMinOfSpots,''', '''import { UT_FREQUENCIES } from "@/lib/metro-form";
import {
  vutmMinOfSpots,''', 1, "metro-form import")

# ── 1. ConsumableSelector: accept plain-string option lists too ──
s = rep(s, """: {
  value: string;
  onChange: (v: string) => void;
  options: ConsumableOption[];
  placeholder: string;
  customPrompt: string;
}) {
  // Determine whether the current value is a preset option or a custom value.
  const matchesPreset = options.some((o) => o.value === value);""",
""": {
  value: string;
  onChange: (v: string) => void;
  options: ReadonlyArray<string | ConsumableOption>;
  placeholder: string;
  customPrompt: string;
}) {
  // Options may be plain strings (suggestion lists) or {value,label}
  // objects (machine make/model lists) — normalize to one shape.
  const opts: ConsumableOption[] = options.map((o) =>
    typeof o === "string" ? { value: o, label: o } : o,
  );
  // Determine whether the current value is a preset option or a custom value.
  const matchesPreset = opts.some((o) => o.value === value);""", 1, "selector options union")

s = rep(s, """  useEffect(() => {
    setShowCustom(value !== "" && !options.some((o) => o.value === value));
  }, [value, options]);""",
"""  useEffect(() => {
    setShowCustom(value !== "" && !opts.some((o) => o.value === value));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [value, options]);""", 1, "selector effect")

s = rep(s, """          {/* Preset options */}
          {options.map((o) => (
            <SelectItem key={o.value} value={o.value}>{o.label}</SelectItem>
          ))}""",
"""          {/* Preset options */}
          {opts.map((o) => (
            <SelectItem key={o.value} value={o.value}>{o.label}</SelectItem>
          ))}""", 1, "selector preset render")

# ── 2. VESSEL UT: equipment Make / Model / Serial rows ──
s = rep(s, """                  {([
                    ["Equipment Make", "vutmEquipmentMake", "e.g. Olympus / Krautkramer / Sonatest"],
                    ["Equipment Model", "vutmEquipmentModel", "e.g. EPOCH 650 / USM Go"],
                    ["Equipment Serial Number", "vutmEquipmentSerialNo", "Instrument serial number"],
                  ] as const).map(([label, fieldKey, placeholder]) => (
                    <tr key={fieldKey} className="border-b border-zinc-200">
                      <td className="bg-[#f1f4f9] border-r border-zinc-200 px-3 py-2 font-medium text-zinc-700">
                        {label}
                      </td>
                      <td className="px-2 py-1.5">
                        <Input
                          className="h-8 text-sm"
                          value={header[fieldKey]}
                          onChange={(e) => updateHeader(fieldKey, e.target.value)}
                          placeholder={placeholder}
                        />
                      </td>
                    </tr>
                  ))}""",
"""                  {([
                    ["Equipment Make", "vutmEquipmentMake"],
                    ["Equipment Model", "vutmEquipmentModel"],
                    ["Equipment Serial Number", "vutmEquipmentSerialNo"],
                  ] as const).map(([label, fieldKey]) => (
                    <tr key={fieldKey} className="border-b border-zinc-200">
                      <td className="bg-[#f1f4f9] border-r border-zinc-200 px-3 py-2 font-medium text-zinc-700">
                        {label}
                      </td>
                      <td className="px-2 py-1.5">
                        {/* Make / Model: the Piping Weld Scan instrument
                            dropdowns (shared WS_MACHINE_MAKES / WS_MACHINE_
                            MODELS lists) with an Other / Custom free-text
                            entry; Serial Number stays free text. */}
                        {fieldKey === "vutmEquipmentMake" || fieldKey === "vutmEquipmentModel" ? (
                          <ConsumableSelector
                            value={header[fieldKey]}
                            onChange={(v) => updateHeader(fieldKey, v)}
                            options={fieldKey === "vutmEquipmentMake" ? WS_MACHINE_MAKES : WS_MACHINE_MODELS}
                            placeholder="Select"
                            customPrompt={fieldKey === "vutmEquipmentMake" ? "Enter machine make" : "Enter model"}
                          />
                        ) : (
                          <Input
                            className="h-8 text-sm"
                            value={header[fieldKey]}
                            onChange={(e) => updateHeader(fieldKey, e.target.value)}
                            placeholder="Instrument serial number"
                          />
                        )}
                      </td>
                    </tr>
                  ))}""", 1, "vessel equipment rows")

# ── 3. VESSEL UT: Type of Crystal ──
s = rep(s, """                      <Input
                        className="h-8 text-sm"
                        list="vutm-crystal-suggestions"
                        value={header.vutmTypeOfCrystal}
                        onChange={(e) => updateHeader("vutmTypeOfCrystal", e.target.value)}
                        placeholder="Select or type — e.g. Dual Element"
                      />
                      <datalist id="vutm-crystal-suggestions">
                        {VUTM_CRYSTAL_SUGGESTIONS.map((s) => <option key={s} value={s} />)}
                      </datalist>""",
"""                      <ConsumableSelector
                        value={header.vutmTypeOfCrystal}
                        onChange={(v) => updateHeader("vutmTypeOfCrystal", v)}
                        options={VUTM_CRYSTAL_SUGGESTIONS}
                        placeholder="Select"
                        customPrompt="Enter crystal type"
                      />""", 1, "vessel crystal")

# ── 4. VESSEL UT: Calibration Block ──
s = rep(s, """                      <Input
                        className="h-8 text-sm"
                        value={header.vutmCalibrationBlock}
                        onChange={(e) => updateHeader("vutmCalibrationBlock", e.target.value)}
                        placeholder="e.g. 12.5 mm step wedge, Carbon Steel (V1 block)"
                      />""",
"""                      {/* The same five canonical calibration blocks the
                          Piping Weld Scan "Calibration Block (DAC Block)"
                          field selects from; a stored legacy free-text
                          value stays selectable so old records never
                          change on save. */}
                      <Select
                        value={header.vutmCalibrationBlock}
                        onValueChange={(v) => updateHeader("vutmCalibrationBlock", v)}
                      >
                        <SelectTrigger className="h-8 text-sm"><SelectValue placeholder="Select" /></SelectTrigger>
                        <SelectContent>
                          {calibrationBlockOptionsWithLegacy(header.vutmCalibrationBlock).map((m) => (
                            <SelectItem key={m} value={m}>{m}</SelectItem>
                          ))}
                        </SelectContent>
                      </Select>""", 1, "vessel calibration block")

# ── 5. VESSEL UT: Method / Couplant ──
s = rep(s, """                  {([
                    ["Method", "vutmMethod", "vutm-method-suggestions", VUTM_METHOD_SUGGESTIONS, "e.g. Contact Pulse Echo"],
                    ["Couplant", "vutmCouplant", "vutm-couplant-suggestions", VUTM_COUPLANT_SUGGESTIONS, "e.g. Gel / oil / glycerine"],
                  ] as const).map(([label, fieldKey, listId, suggestions, placeholder]) => (
                    <tr key={fieldKey} className="border-b border-zinc-200">
                      <td className="bg-[#f1f4f9] border-r border-zinc-200 px-3 py-2 font-medium text-zinc-700">
                        {label}
                      </td>
                      <td className="px-2 py-1.5">
                        <Input
                          className="h-8 text-sm"
                          list={listId}
                          value={header[fieldKey]}
                          onChange={(e) => updateHeader(fieldKey, e.target.value)}
                          placeholder={placeholder}
                        />
                        <datalist id={listId}>
                          {suggestions.map((s) => <option key={s} value={s} />)}
                        </datalist>
                      </td>
                    </tr>
                  ))}""",
"""                  {([
                    ["Method", "vutmMethod", VUTM_METHOD_SUGGESTIONS, "Enter method"],
                    ["Couplant", "vutmCouplant", VUTM_COUPLANT_SUGGESTIONS, "Enter couplant"],
                  ] as const).map(([label, fieldKey, suggestions, customPrompt]) => (
                    <tr key={fieldKey} className="border-b border-zinc-200">
                      <td className="bg-[#f1f4f9] border-r border-zinc-200 px-3 py-2 font-medium text-zinc-700">
                        {label}
                      </td>
                      <td className="px-2 py-1.5">
                        <ConsumableSelector
                          value={header[fieldKey]}
                          onChange={(v) => updateHeader(fieldKey, v)}
                          options={suggestions}
                          placeholder="Select"
                          customPrompt={customPrompt}
                        />
                      </td>
                    </tr>
                  ))}""", 1, "vessel method/couplant")

# ── 6. VESSEL UT: Surface Preparation (dropdown) / Surface Finish (free text) ──
s = rep(s, """                  {([
                    ["Surface Preparation", "vutmSurfacePreparation", "e.g. Grinding / wire brush"],
                    ["Surface Finish", "vutmSurfaceFinish", "e.g. Smooth / machined / as welded"],
                  ] as const).map(([label, fieldKey, placeholder]) => (
                    <tr key={fieldKey} className="border-b border-zinc-200">
                      <td className="bg-[#f1f4f9] border-r border-zinc-200 px-3 py-2 font-medium text-zinc-700">
                        {label}
                      </td>
                      <td className="px-2 py-1.5">
                        <Input
                          className="h-8 text-sm"
                          value={header[fieldKey]}
                          onChange={(e) => updateHeader(fieldKey, e.target.value)}
                          placeholder={placeholder}
                        />
                      </td>
                    </tr>
                  ))}""",
"""                  <tr className="border-b border-zinc-200">
                    <td className="bg-[#f1f4f9] border-r border-zinc-200 px-3 py-2 font-medium text-zinc-700">
                      Surface Preparation
                    </td>
                    <td className="px-2 py-1.5">
                      {/* Same options as the Piping DPT / MPT Surface
                          Preparation fields, with Other / Custom free text
                          retained. */}
                      <ConsumableSelector
                        value={header.vutmSurfacePreparation}
                        onChange={(v) => updateHeader("vutmSurfacePreparation", v)}
                        options={DPT_SURFACE_PREPARATION_OPTIONS}
                        placeholder="Select"
                        customPrompt="Enter surface preparation"
                      />
                    </td>
                  </tr>
                  <tr className="border-b border-zinc-200">
                    <td className="bg-[#f1f4f9] border-r border-zinc-200 px-3 py-2 font-medium text-zinc-700">
                      Surface Finish
                    </td>
                    <td className="px-2 py-1.5">
                      <Input
                        className="h-8 text-sm"
                        value={header.vutmSurfaceFinish}
                        onChange={(e) => updateHeader("vutmSurfaceFinish", e.target.value)}
                        placeholder="e.g. Smooth / machined / as welded"
                      />
                    </td>
                  </tr>""", 1, "vessel surface prep/finish")

# ── 7. VESSEL UT probe grid: Frequency dropdown ──
s = rep(s, """                        <td className="border border-zinc-300 p-1">
                          <Input
                            className="h-8 text-xs"
                            value={probe.frequency}
                            onChange={(e) => updateVutmLwProbe(idx, { frequency: e.target.value })}
                            placeholder="e.g. 2 MHz / 4 MHz"
                          />
                        </td>""",
"""                        <td className="border border-zinc-300 p-1">
                          {/* Frequency options shared with the metrology UT
                              probe table; a stored free-text value stays
                              selectable so old rows never change on save. */}
                          <Select
                            value={probe.frequency}
                            onValueChange={(v) => updateVutmLwProbe(idx, { frequency: v })}
                          >
                            <SelectTrigger className="h-8 text-xs"><SelectValue placeholder="Select" /></SelectTrigger>
                            <SelectContent>
                              {(UT_FREQUENCIES.includes(probe.frequency) || probe.frequency === ""
                                ? UT_FREQUENCIES
                                : [...UT_FREQUENCIES, probe.frequency]).map((m) => (
                                <SelectItem key={m} value={m}>{m}</SelectItem>
                              ))}
                            </SelectContent>
                          </Select>
                        </td>""", 1, "vessel probe frequency")

# ── 8-13. TANK UT: the same six changes with tutm* keys ──
s = rep(s, """                  {([
                    ["Equipment Make", "tutmEquipmentMake", "e.g. Olympus / Krautkramer / Sonatest"],
                    ["Equipment Model", "tutmEquipmentModel", "e.g. EPOCH 650 / USM Go"],
                    ["Equipment Serial Number", "tutmEquipmentSerialNo", "Instrument serial number"],
                  ] as const).map(([label, fieldKey, placeholder]) => (
                    <tr key={fieldKey} className="border-b border-zinc-200">
                      <td className="bg-[#f1f4f9] border-r border-zinc-200 px-3 py-2 font-medium text-zinc-700">
                        {label}
                      </td>
                      <td className="px-2 py-1.5">
                        <Input
                          className="h-8 text-sm"
                          value={header[fieldKey]}
                          onChange={(e) => updateHeader(fieldKey, e.target.value)}
                          placeholder={placeholder}
                        />
                      </td>
                    </tr>
                  ))}""",
"""                  {([
                    ["Equipment Make", "tutmEquipmentMake"],
                    ["Equipment Model", "tutmEquipmentModel"],
                    ["Equipment Serial Number", "tutmEquipmentSerialNo"],
                  ] as const).map(([label, fieldKey]) => (
                    <tr key={fieldKey} className="border-b border-zinc-200">
                      <td className="bg-[#f1f4f9] border-r border-zinc-200 px-3 py-2 font-medium text-zinc-700">
                        {label}
                      </td>
                      <td className="px-2 py-1.5">
                        {/* Make / Model: the Piping Weld Scan instrument
                            dropdowns (shared WS_MACHINE_MAKES / WS_MACHINE_
                            MODELS lists) with an Other / Custom free-text
                            entry; Serial Number stays free text. */}
                        {fieldKey === "tutmEquipmentMake" || fieldKey === "tutmEquipmentModel" ? (
                          <ConsumableSelector
                            value={header[fieldKey]}
                            onChange={(v) => updateHeader(fieldKey, v)}
                            options={fieldKey === "tutmEquipmentMake" ? WS_MACHINE_MAKES : WS_MACHINE_MODELS}
                            placeholder="Select"
                            customPrompt={fieldKey === "tutmEquipmentMake" ? "Enter machine make" : "Enter model"}
                          />
                        ) : (
                          <Input
                            className="h-8 text-sm"
                            value={header[fieldKey]}
                            onChange={(e) => updateHeader(fieldKey, e.target.value)}
                            placeholder="Instrument serial number"
                          />
                        )}
                      </td>
                    </tr>
                  ))}""", 1, "tank equipment rows")

s = rep(s, """                      <Input
                        className="h-8 text-sm"
                        list="tutm-crystal-suggestions"
                        value={header.tutmTypeOfCrystal}
                        onChange={(e) => updateHeader("tutmTypeOfCrystal", e.target.value)}
                        placeholder="Select or type — e.g. Dual Element"
                      />
                      <datalist id="tutm-crystal-suggestions">
                        {VUTM_CRYSTAL_SUGGESTIONS.map((s) => <option key={s} value={s} />)}
                      </datalist>""",
"""                      <ConsumableSelector
                        value={header.tutmTypeOfCrystal}
                        onChange={(v) => updateHeader("tutmTypeOfCrystal", v)}
                        options={VUTM_CRYSTAL_SUGGESTIONS}
                        placeholder="Select"
                        customPrompt="Enter crystal type"
                      />""", 1, "tank crystal")

s = rep(s, """                      <Input
                        className="h-8 text-sm"
                        value={header.tutmCalibrationBlock}
                        onChange={(e) => updateHeader("tutmCalibrationBlock", e.target.value)}
                        placeholder="e.g. 12.5 mm step wedge, Carbon Steel (V1 block)"
                      />""",
"""                      {/* The same five canonical calibration blocks the
                          Piping Weld Scan "Calibration Block (DAC Block)"
                          field selects from; a stored legacy free-text
                          value stays selectable so old records never
                          change on save. */}
                      <Select
                        value={header.tutmCalibrationBlock}
                        onValueChange={(v) => updateHeader("tutmCalibrationBlock", v)}
                      >
                        <SelectTrigger className="h-8 text-sm"><SelectValue placeholder="Select" /></SelectTrigger>
                        <SelectContent>
                          {calibrationBlockOptionsWithLegacy(header.tutmCalibrationBlock).map((m) => (
                            <SelectItem key={m} value={m}>{m}</SelectItem>
                          ))}
                        </SelectContent>
                      </Select>""", 1, "tank calibration block")

s = rep(s, """                  {([
                    ["Method", "tutmMethod", "tutm-method-suggestions", VUTM_METHOD_SUGGESTIONS, "e.g. Contact Pulse Echo"],
                    ["Couplant", "tutmCouplant", "tutm-couplant-suggestions", VUTM_COUPLANT_SUGGESTIONS, "e.g. Gel / oil / glycerine"],
                  ] as const).map(([label, fieldKey, listId, suggestions, placeholder]) => (
                    <tr key={fieldKey} className="border-b border-zinc-200">
                      <td className="bg-[#f1f4f9] border-r border-zinc-200 px-3 py-2 font-medium text-zinc-700">
                        {label}
                      </td>
                      <td className="px-2 py-1.5">
                        <Input
                          className="h-8 text-sm"
                          list={listId}
                          value={header[fieldKey]}
                          onChange={(e) => updateHeader(fieldKey, e.target.value)}
                          placeholder={placeholder}
                        />
                        <datalist id={listId}>
                          {suggestions.map((s) => <option key={s} value={s} />)}
                        </datalist>
                      </td>
                    </tr>
                  ))}""",
"""                  {([
                    ["Method", "tutmMethod", VUTM_METHOD_SUGGESTIONS, "Enter method"],
                    ["Couplant", "tutmCouplant", VUTM_COUPLANT_SUGGESTIONS, "Enter couplant"],
                  ] as const).map(([label, fieldKey, suggestions, customPrompt]) => (
                    <tr key={fieldKey} className="border-b border-zinc-200">
                      <td className="bg-[#f1f4f9] border-r border-zinc-200 px-3 py-2 font-medium text-zinc-700">
                        {label}
                      </td>
                      <td className="px-2 py-1.5">
                        <ConsumableSelector
                          value={header[fieldKey]}
                          onChange={(v) => updateHeader(fieldKey, v)}
                          options={suggestions}
                          placeholder="Select"
                          customPrompt={customPrompt}
                        />
                      </td>
                    </tr>
                  ))}""", 1, "tank method/couplant")

s = rep(s, """                  {([
                    ["Surface Preparation", "tutmSurfacePreparation", "e.g. Grinding / wire brush"],
                    ["Surface Finish", "tutmSurfaceFinish", "e.g. Smooth / machined / as welded"],
                  ] as const).map(([label, fieldKey, placeholder]) => (
                    <tr key={fieldKey} className="border-b border-zinc-200">
                      <td className="bg-[#f1f4f9] border-r border-zinc-200 px-3 py-2 font-medium text-zinc-700">
                        {label}
                      </td>
                      <td className="px-2 py-1.5">
                        <Input
                          className="h-8 text-sm"
                          value={header[fieldKey]}
                          onChange={(e) => updateHeader(fieldKey, e.target.value)}
                          placeholder={placeholder}
                        />
                      </td>
                    </tr>
                  ))}""",
"""                  <tr className="border-b border-zinc-200">
                    <td className="bg-[#f1f4f9] border-r border-zinc-200 px-3 py-2 font-medium text-zinc-700">
                      Surface Preparation
                    </td>
                    <td className="px-2 py-1.5">
                      {/* Same options as the Piping DPT / MPT Surface
                          Preparation fields, with Other / Custom free text
                          retained. */}
                      <ConsumableSelector
                        value={header.tutmSurfacePreparation}
                        onChange={(v) => updateHeader("tutmSurfacePreparation", v)}
                        options={DPT_SURFACE_PREPARATION_OPTIONS}
                        placeholder="Select"
                        customPrompt="Enter surface preparation"
                      />
                    </td>
                  </tr>
                  <tr className="border-b border-zinc-200">
                    <td className="bg-[#f1f4f9] border-r border-zinc-200 px-3 py-2 font-medium text-zinc-700">
                      Surface Finish
                    </td>
                    <td className="px-2 py-1.5">
                      <Input
                        className="h-8 text-sm"
                        value={header.tutmSurfaceFinish}
                        onChange={(e) => updateHeader("tutmSurfaceFinish", e.target.value)}
                        placeholder="e.g. Smooth / machined / as welded"
                      />
                    </td>
                  </tr>""", 1, "tank surface prep/finish")

s = rep(s, """                        <td className="border border-zinc-300 p-1">
                          <Input
                            className="h-8 text-xs"
                            value={probe.frequency}
                            onChange={(e) => updateTutmLwProbe(idx, { frequency: e.target.value })}
                            placeholder="e.g. 2 MHz / 4 MHz"
                          />
                        </td>""",
"""                        <td className="border border-zinc-300 p-1">
                          {/* Frequency options shared with the metrology UT
                              probe table; a stored free-text value stays
                              selectable so old rows never change on save. */}
                          <Select
                            value={probe.frequency}
                            onValueChange={(v) => updateTutmLwProbe(idx, { frequency: v })}
                          >
                            <SelectTrigger className="h-8 text-xs"><SelectValue placeholder="Select" /></SelectTrigger>
                            <SelectContent>
                              {(UT_FREQUENCIES.includes(probe.frequency) || probe.frequency === ""
                                ? UT_FREQUENCIES
                                : [...UT_FREQUENCIES, probe.frequency]).map((m) => (
                                <SelectItem key={m} value={m}>{m}</SelectItem>
                              ))}
                            </SelectContent>
                          </Select>
                        </td>""", 1, "tank probe frequency")

open(F, "w").write(s)

if FAIL:
    print("\n".join(FAIL))
    raise SystemExit(1)
print("UT dropdowns applied OK")
