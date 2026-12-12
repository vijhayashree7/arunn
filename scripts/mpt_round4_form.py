#!/usr/bin/env python3
"""Round-4 MPT overhaul — form UI surgery.

1. Adds the shared MPT option constants + MptParamRows component (one source
   for Piping / Vessel / Tank parameter rows: dropdowns with "Custom / Other",
   numeric inputs with units, conditional Yoke Lifting Capacity, "Not
   Applicable" auto-suggest for Permanent Magnet Yoke).
2. Replaces the three hand-written parameter blocks (VESSEL_MPT, TANK_MPT,
   PIPELINE_MPT) with the shared helper.
3. Consumables: drops Lot Number / Expiry Date everywhere, renames the second
   row to "Wet Magnetic Particle Ink / Suspension", and splits the piping
   single-text consumables into the Make / Product table.
"""
import sys

FORM = "src/components/views/pipeline-report-form-view.tsx"
s = open(FORM).read()

def rep(old, new, count=1):
    global s
    n = s.count(old)
    if n != count:
        print(f"ANCHOR FAIL ({n}x, want {count}): {old[:90]!r}")
        sys.exit(1)
    s = s.replace(old, new)

# ─── 1. Shared helper after DptParamControl ────────────────────────
HELPER_ANCHOR = "// ─── VESSEL MPT TESTING-DETAILS ROW ───"
HELPER = '''// ─── SHARED MPT PARAMETER ROWS (Piping / Vessel / Tank) ───
// Single source for all three MPT report types, so labels, dropdown options,
// units and conditional logic cannot drift apart. Piping and Vessel share the
// piping field set (prefix "mpt"); Tank uses its own set (prefix "tmpt").
// Every dropdown carries a "Custom / Other" entry whose typed value is
// stored verbatim; numeric inputs carry their unit suffix (°C / mm / minutes).
const MPT_INSTRUMENT_OPTIONS = ["Electromagnetic Yoke", "Permanent Magnet Yoke", "Magnetic Prod"];
const MPT_MAGNETIZATION_OPTIONS = ["AC", "DC", "HWDC", "Permanent Magnet"];
const MPT_YOKE_CAPACITY_OPTIONS = ["AC Yoke – 4.5 kg", "DC Yoke – 18.1 kg"];
const MPT_SURFACE_PREP_OPTIONS = ["Grinding", "Wire Brushing", "Buffing"];
const MPT_PRECLEAN_OPTIONS = ["Solvent Cleaning", "Solvent Wipe", "Degreasing"];
const MPT_POSTCLEAN_OPTIONS = ["Solvent Wipe", "Water Wash", "Dry Wipe"];
const MPT_METHOD_OPTIONS = ["Dry Method", "Wet Method", "Wet Fluorescent Method"];
const MPT_CURRENT_OPTIONS = ["AC", "DC", "HWDC", "Not Applicable"];
const MPT_CONTRAST_OPTIONS = ["White Contrast", "Black Background"];
const MPT_APPLY_CONTRAST_OPTIONS = ["Spray", "Brush"];
const MPT_MEDIUM_OPTIONS = ["Wet Magnetic Particle Suspension", "Dry Magnetic Powder", "Fluorescent Magnetic Particles"];
const MPT_APPLY_MEDIUM_OPTIONS = ["Spray", "Flow Application"];
const MPT_LIGHTING_OPTIONS = ["500 lux", "1000 lux"];

function MptParamRows({
  prefix,
  header,
  updateHeader,
}: {
  prefix: "mpt" | "tmpt";
  header: ReportHeader;
  updateHeader: (key: keyof ReportHeader, value: never) => void;
}) {
  const f = (name: string) => `${prefix}${name}` as keyof ReportHeader;
  const val = (name: string) => (header[f(name)] as string) ?? "";
  const set = (name: string) => (v: string) => updateHeader(f(name), v as never);
  const sel = (name: string, options: string[], placeholder: string) => (
    <DptSelectControl
      value={val(name)}
      onChange={set(name)}
      options={options}
      placeholder={placeholder}
      customLabel="Custom / Other"
    />
  );
  const num = (name: string, unit: string, placeholder: string) => (
    <UnitSuffixInput value={val(name)} onChange={set(name)} placeholder={placeholder} unit={unit} numericOnly />
  );
  // Yoke lifting capacity is only relevant for the electromagnetic yoke —
  // picking Permanent Magnet Yoke or Magnetic Prod removes the row (an
  // empty selection keeps it visible, as on a fresh form).
  const instrument = val("TypeOfInstrument");
  const showYoke = instrument === "" || instrument === "Electromagnetic Yoke";
  // Permanent magnets need no external current: suggest "Not Applicable"
  // (only overwrites an empty or preset value — never typed custom text).
  const setInstrument = (v: string) => {
    set("TypeOfInstrument")(v);
    if (v === "Permanent Magnet Yoke") {
      const cur = val("TypeOfCurrent");
      if (cur === "" || MPT_CURRENT_OPTIONS.includes(cur)) set("TypeOfCurrent")("Not Applicable");
    }
  };
  const subsection = (label: string) => (
    <tr className="bg-[#f1f4f9] text-[#1f2937]">
      <td colSpan={2} className="border border-[#9ca3af] px-3 py-2 font-semibold text-xs tracking-wide">
        {label}
      </td>
    </tr>
  );
  const row = (key: string, label: string, control: ReactNode) => (
    <tr key={key} className="border-b border-zinc-200">
      <td className="bg-[#f1f4f9] border-r border-zinc-200 px-3 py-2 font-medium text-zinc-700">
        {label}
      </td>
      <td className="px-2 py-1.5">{control}</td>
    </tr>
  );
  return (
    <>
      {subsection("Surface & Preparation")}
      {row(`${prefix}SurfacePreparation`, "Surface Preparation",
        sel("SurfacePreparation", MPT_SURFACE_PREP_OPTIONS, "Select surface preparation"))}
      {row(`${prefix}SurfaceTemperature`, "Surface Temperature",
        num("SurfaceTemperature", "°C", "Enter temperature"))}
      {row(`${prefix}MethodOfPreCleaning`, "Method of Pre-cleaning",
        sel("MethodOfPreCleaning", MPT_PRECLEAN_OPTIONS, "Select pre-cleaning"))}
      {row(`${prefix}PostCleaning`, "Post Cleaning",
        sel("PostCleaning", MPT_POSTCLEAN_OPTIONS, "Select post cleaning"))}
      {subsection("Equipment Details")}
      {row(`${prefix}TypeOfInstrument`, "Type of Instrument",
        <DptSelectControl
          value={instrument}
          onChange={setInstrument}
          options={MPT_INSTRUMENT_OPTIONS}
          placeholder="Select instrument"
          customLabel="Custom / Other"
        />)}
      {row(`${prefix}InstrumentSerialNo`, "Instrument Serial No.",
        <Input
          className="h-8 text-sm"
          value={val("InstrumentSerialNo")}
          onChange={(e) => set("InstrumentSerialNo")(e.target.value)}
          placeholder="e.g. AC Yoke / 201501012123"
        />)}
      {row(`${prefix}TypeOfMagnetization`, "Type of Magnetization",
        sel("TypeOfMagnetization", MPT_MAGNETIZATION_OPTIONS, "Select magnetization"))}
      {showYoke && row(`${prefix}AcYokeLiftingCapacity`, "Yoke Lifting Capacity",
        sel("AcYokeLiftingCapacity", MPT_YOKE_CAPACITY_OPTIONS, "Select yoke lifting capacity"))}
      {row(`${prefix}AcYokePoleSpacing`, "Pole Spacing",
        num("AcYokePoleSpacing", "mm", "Enter pole spacing"))}
      {subsection("Testing Method")}
      {row(`${prefix}Method`, "MPT Method",
        sel("Method", MPT_METHOD_OPTIONS, "Select MPT method"))}
      {row(`${prefix}TypeOfCurrent`, "Type of Current",
        sel("TypeOfCurrent", MPT_CURRENT_OPTIONS, "Select current"))}
      {row(`${prefix}ContrastMedium`, "Contrast Medium",
        sel("ContrastMedium", MPT_CONTRAST_OPTIONS, "Select contrast medium"))}
      {row(`${prefix}MethodOfApplyingWhiteContrast`, "Method of Applying White Contrast",
        sel("MethodOfApplyingWhiteContrast", MPT_APPLY_CONTRAST_OPTIONS, "Select application"))}
      {row(`${prefix}MagneticMedium`, "Magnetic Medium",
        sel("MagneticMedium", MPT_MEDIUM_OPTIONS, "Select magnetic medium"))}
      {row(`${prefix}MethodOfApplyingMagneticMedium`, "Method of Applying Magnetic Medium",
        sel("MethodOfApplyingMagneticMedium", MPT_APPLY_MEDIUM_OPTIONS, "Select application"))}
      {subsection("Testing Timing & Interpretation")}
      {row(`${prefix}DevelopmentTime`, "Development Time",
        num("DevelopmentTime", "minutes", "Enter development time"))}
      {row(`${prefix}InterpretationTime`, "Interpretation Time",
        num("InterpretationTime", "minutes", "Enter interpretation time"))}
      {row(`${prefix}LightingEquipment`, "Lighting Equipment",
        sel("LightingEquipment", MPT_LIGHTING_OPTIONS, "Select lighting equipment"))}
    </>
  );
}

'''
rep(HELPER_ANCHOR, HELPER + HELPER_ANCHOR)

# ReactNode import for the helper's row() signature
rep(
    'import { useEffect, useRef, useState, useCallback } from "react";',
    'import { useEffect, useRef, useState, useCallback, type ReactNode } from "react";',
)

# ─── 2. VESSEL_MPT parameter blocks → shared helper ────────────────
VESSEL_SURFACE = '''                {/* ─── Surface & Preparation ─── */}
                <tr className="bg-[#f1f4f9] text-[#1f2937]">
                  <td colSpan={2} className="border border-[#9ca3af] px-3 py-2 font-semibold text-xs tracking-wide">
                    Surface &amp; Preparation
                  </td>
                </tr>
                {([
                  ["Surface Preparation", "mptSurfacePreparation", "e.g. Grinding and wire brush"],
                  ["Surface Temperature", "mptSurfaceTemperature", "e.g. 32 °C", "numeric"],
                  ["Method of Pre-cleaning", "mptMethodOfPreCleaning", "e.g. Solvent cleaning"],
                  ["Post Cleaning", "mptPostCleaning", "e.g. Solvent wipe"],
                ] as const).map(([label, fieldKey, placeholder, kind]) => (
                  <tr key={fieldKey} className="border-b border-zinc-200">
                    <td className="bg-[#f1f4f9] border-r border-zinc-200 px-3 py-2 font-medium text-zinc-700">
                      {label}
                    </td>
                    <td className="px-2 py-1.5">
                      {kind === "numeric" ? (
                        <NumericTextInput
                          value={header[fieldKey]}
                          onChange={(v) => updateHeader(fieldKey, v)}
                        />
                      ) : (
                        <Input
                          className="h-8 text-sm"
                          value={header[fieldKey]}
                          onChange={(e) => updateHeader(fieldKey, e.target.value)}
                          placeholder={placeholder}
                        />
                      )}
                    </td>
                  </tr>
                ))}
'''
VESSEL_EQUIPMENT = '''                {/* ─── Equipment Details ─── */}
                <tr className="bg-[#f1f4f9] text-[#1f2937]">
                  <td colSpan={2} className="border border-[#9ca3af] px-3 py-2 font-semibold text-xs tracking-wide">
                    Equipment Details
                  </td>
                </tr>
                {([
                  ["Type of Instrument / Sl. No.", "mptInstrumentSerialNo", "e.g. AC Yoke / 201501012123"],
                  ["AC Yoke Lifting Capacity", "mptAcYokeLiftingCapacity", "e.g. 5 kg / 50 N"],
                  ["AC Yoke Pole Spacing", "mptAcYokePoleSpacing", "e.g. 150 mm", "numeric"],
                ] as const).map(([label, fieldKey, placeholder, kind]) => (
                  <tr key={fieldKey} className="border-b border-zinc-200">
                    <td className="bg-[#f1f4f9] border-r border-zinc-200 px-3 py-2 font-medium text-zinc-700">
                      {label}
                    </td>
                    <td className="px-2 py-1.5">
                      {kind === "numeric" ? (
                        <NumericTextInput
                          value={header[fieldKey]}
                          onChange={(v) => updateHeader(fieldKey, v)}
                        />
                      ) : (
                        <Input
                          className="h-8 text-sm"
                          value={header[fieldKey]}
                          onChange={(e) => updateHeader(fieldKey, e.target.value)}
                          placeholder={placeholder}
                        />
                      )}
                    </td>
                  </tr>
                ))}
'''
VESSEL_METHOD = '''                {/* ─── Testing Method ─── */}
                <tr className="bg-[#f1f4f9] text-[#1f2937]">
                  <td colSpan={2} className="border border-[#9ca3af] px-3 py-2 font-semibold text-xs tracking-wide">
                    Testing Method
                  </td>
                </tr>
                {([
                  ["MPT Method", "mptMethod", "e.g. Wet Continuous"],
                  ["Type of Current", "mptTypeOfCurrent", "e.g. AC"],
                  ["Contrast Medium", "mptContrastMedium", "e.g. White contrast"],
                  ["Method of Applying White Contrast", "mptMethodOfApplyingWhiteContrast", "e.g. Spray"],
                  ["Magnetic Medium", "mptMagneticMedium", "e.g. Wet particle iron ink"],
                  ["Method of Applying Magnetic Medium", "mptMethodOfApplyingMagneticMedium", "e.g. Spray"],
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
                ))}
'''
rep(VESSEL_SURFACE + VESSEL_EQUIPMENT + VESSEL_METHOD,
    '''                {/* Shared parameter rows — Surface & Preparation / Equipment
                    Details / Testing Method / Testing Timing (one source for
                    all three MPT report types). */}
                <MptParamRows prefix="mpt" header={header} updateHeader={updateHeader} />
''')

# ─── 3. TANK_MPT parameter blocks → shared helper ──────────────────
TANK_SURFACE = VESSEL_SURFACE.replace("mpt", "tmpt")
TANK_EQUIPMENT = VESSEL_EQUIPMENT.replace("mpt", "tmpt")
TANK_METHOD = VESSEL_METHOD.replace("mpt", "tmpt")
TANK_TIMING = '''                {/* ─── Testing Timing & Interpretation ─── */}
                <tr className="bg-[#f1f4f9] text-[#1f2937]">
                  <td colSpan={2} className="border border-[#9ca3af] px-3 py-2 font-semibold text-xs tracking-wide">
                    Testing Timing &amp; Interpretation
                  </td>
                </tr>
                {([
                  ["Development Time", "tmptDevelopmentTime", "e.g. 5 minutes", "numeric"],
                  ["Interpretation Time", "tmptInterpretationTime", "e.g. 10 minutes", "numeric"],
                  ["Lighting Equipment", "tmptLightingEquipment", "e.g. LED torch ≥ 1000 lux"],
                ] as const).map(([label, fieldKey, placeholder, kind]) => (
                  <tr key={fieldKey} className="border-b border-zinc-200">
                    <td className="bg-[#f1f4f9] border-r border-zinc-200 px-3 py-2 font-medium text-zinc-700">
                      {label}
                    </td>
                    <td className="px-2 py-1.5">
                      {kind === "numeric" ? (
                        <NumericTextInput
                          value={header[fieldKey]}
                          onChange={(v) => updateHeader(fieldKey, v)}
                        />
                      ) : (
                        <Input
                          className="h-8 text-sm"
                          value={header[fieldKey]}
                          onChange={(e) => updateHeader(fieldKey, e.target.value)}
                          placeholder={placeholder}
                        />
                      )}
                    </td>
                  </tr>
                ))}
'''
rep(TANK_SURFACE + TANK_EQUIPMENT + TANK_METHOD + TANK_TIMING,
    '''                {/* Shared parameter rows — Surface & Preparation / Equipment
                    Details / Testing Method / Testing Timing (one source for
                    all three MPT report types). */}
                <MptParamRows prefix="tmpt" header={header} updateHeader={updateHeader} />
''')

# ─── 4. PIPELINE_MPT flat block → subsectioned helper ──────────────
PIPE_HEADER_ROWS = '''                {([
                  ["Testing Standard", "mptTestingStandard", "e.g. ASME Section V Article 7"],
                  ["Acceptance Criteria", "mptAcceptanceCriteria", "e.g. ASME Section VIII Div 1 Appendix 6"],
                  ["Surface preparation", "mptSurfacePreparation", "e.g. Cleaned with solvent, wire brushed"],
                  ["Surface temperature", "mptSurfaceTemperature", "e.g. 28 °C"],
                  ["Type of Instrument / SI.No", "mptInstrumentSerialNo", "e.g. SIMS / MPT – AC Yoke / 201501012123"],
                ] as const).map(([label, fieldKey, placeholder]) => (
                  <tr key={fieldKey} className="border-b border-zinc-200">
                    <td className="bg-[#f1f4f9] border-r border-zinc-200 px-3 py-2 font-medium text-zinc-700">
                      {label}
                    </td>
                    <td className="px-2 py-1.5">
                      <Input className="h-8 text-sm"
                        value={header[fieldKey]}
                        onChange={(e) => updateHeader(fieldKey, e.target.value)}
                        placeholder={placeholder}
                      />
                    </td>
                  </tr>
                ))}
'''
rep(PIPE_HEADER_ROWS,
    '''                {([
                  ["Testing Standard", "mptTestingStandard", "e.g. ASME Section V Article 7"],
                  ["Acceptance Criteria", "mptAcceptanceCriteria", "e.g. ASME Section VIII Div 1 Appendix 6"],
                ] as const).map(([label, fieldKey, placeholder]) => (
                  <tr key={fieldKey} className="border-b border-zinc-200">
                    <td className="bg-[#f1f4f9] border-r border-zinc-200 px-3 py-2 font-medium text-zinc-700">
                      {label}
                    </td>
                    <td className="px-2 py-1.5">
                      <Input className="h-8 text-sm"
                        value={header[fieldKey]}
                        onChange={(e) => updateHeader(fieldKey, e.target.value)}
                        placeholder={placeholder}
                      />
                    </td>
                  </tr>
                ))}
''')

PIPE_FLAT = '''                {/* More typeable text fields */}
                {([
                  ["MPT Method", "mptMethod", "e.g. Wet Continuous"],
                  ["Type of Current", "mptTypeOfCurrent", "e.g. AC"],
                  ["AC Yoke Lifting Capacity", "mptAcYokeLiftingCapacity", "e.g. 5 kg / 50 N"],
                  ["Contrast Medium", "mptContrastMedium", "e.g. White contrast"],
                  ["Method of Pre cleaning", "mptMethodOfPreCleaning", "e.g. Solvent wiping"],
                  ["Method of applying White Contrast", "mptMethodOfApplyingWhiteContrast", "e.g. Spray"],
                  ["AC Yoke Pole Spacing", "mptAcYokePoleSpacing", "e.g. 150 mm"],
                  ["Magnetic Medium", "mptMagneticMedium", "e.g. Wet particle iron ink"],
                  ["Method of applying Magnetic Medium", "mptMethodOfApplyingMagneticMedium", "e.g. Spray"],
                  ["Development time", "mptDevelopmentTime", "e.g. 5 minutes"],
                  ["Interpretation time", "mptInterpretationTime", "e.g. 10 minutes"],
                  ["Lightning Equipment", "mptLightingEquipment", "e.g. LED torch ≥ 1000 lux"],
                  ["Post cleaning", "mptPostCleaning", "e.g. Solvent wipe"],
                ] as const).map(([label, fieldKey, placeholder]) => (
                  <tr key={fieldKey} className="border-b border-zinc-200">
                    <td className="bg-[#f1f4f9] border-r border-zinc-200 px-3 py-2 font-medium text-zinc-700">
                      {label}
                    </td>
                    <td className="px-2 py-1.5">
                      <Input className="h-8 text-sm"
                        value={header[fieldKey]}
                        onChange={(e) => updateHeader(fieldKey, e.target.value)}
                        placeholder={placeholder}
                      />
                    </td>
                  </tr>
                ))}
'''
rep(PIPE_FLAT,
    '''                {/* Shared parameter rows — Surface & Preparation / Equipment
                    Details / Testing Method / Testing Timing (one source for
                    all three MPT report types). */}
                <MptParamRows prefix="mpt" header={header} updateHeader={updateHeader} />
''')

# ─── 5. Consumables: vessel + tank — drop Lot/Expiry, rename row ───
rep('''                  <th className="border border-[#9ca3af] px-2 py-2 text-center">Product / Description</th>
                  <th className="border border-[#9ca3af] px-2 py-2 text-center">Lot Number</th>
                  <th className="border border-[#9ca3af] px-2 py-2 text-center">Expiry Date</th>
''',
    '''                  <th className="border border-[#9ca3af] px-2 py-2 text-center">Product / Description</th>
''', count=2)

LOT_EXPIRY_TD = '''                    <td className="px-2 py-1.5">
                      <Input
                        className="h-8 text-sm"
                        value={header[`${prefix}LotNo` as keyof ReportHeader] as string}
                        onChange={(e) => updateHeader(`${prefix}LotNo` as keyof ReportHeader, e.target.value as never)}
                        placeholder="Lot number"
                      />
                    </td>
                    <td className="px-2 py-1.5">
                      <Input
                        className="h-8 text-sm"
                        value={header[`${prefix}Expiry` as keyof ReportHeader] as string}
                        onChange={(e) => updateHeader(`${prefix}Expiry` as keyof ReportHeader, e.target.value as never)}
                        placeholder="e.g. Nov-2027"
                      />
                    </td>
'''
rep(LOT_EXPIRY_TD, "", count=2)

rep('["Wet Particle Iron Ink", "vmptInk"],',
    '["Wet Magnetic Particle Ink / Suspension", "vmptInk"],')
rep('["Wet Particle Iron Ink", "tmptInk"],',
    '["Wet Magnetic Particle Ink / Suspension", "tmptInk"],')
rep('''          Separate Make / Product / Lot Number / Expiry Date entry for each
          of the two consumables (White Contrast, Wet Particle Iron Ink).
          All values are typeable — nothing is hardcoded from any sample. */}''',
    '''          Make / Product / Description entry for each of the two consumables
          (White Contrast, Wet Magnetic Particle Ink / Suspension). Lot Number
          and Expiry Date were removed from the form and the PDF (the DB keeps
          the legacy columns for old records). */}''', count=2)

# ─── 6. Piping consumables: single text → Make / Product table ─────
PIPE_CONSUMABLES = '''              <tbody>
                {([
                  ["White Contrast", "mptWhiteContrast", "e.g. Make – ORION WCM-1"],
                  ["Wet Particle Iron Ink", "mptWetParticleIronInk", "e.g. Make – ORION MPI-14"],
                ] as const).map(([label, fieldKey, placeholder]) => (
                  <tr key={fieldKey} className="border-b border-zinc-200">
                    <td className="bg-[#f1f4f9] border-r border-zinc-200 px-3 py-2 font-medium text-zinc-700 w-1/3">
                      {label}
                    </td>
                    <td className="px-2 py-1.5">
                      <Input className="h-8 text-sm"
                        value={header[fieldKey]}
                        onChange={(e) => updateHeader(fieldKey, e.target.value)}
                        placeholder={placeholder}
                      />
                    </td>
                  </tr>
                ))}
              </tbody>
'''
PIPE_CONSUMABLES_NEW = '''              <thead>
                <tr className="bg-[#f1f4f9] text-[#1f2937]">
                  <th className="border border-[#9ca3af] px-2 py-2 text-center w-1/5">Consumable</th>
                  <th className="border border-[#9ca3af] px-2 py-2 text-center">Make</th>
                  <th className="border border-[#9ca3af] px-2 py-2 text-center">Product / Description</th>
                </tr>
              </thead>
              <tbody>
                {([
                  ["White Contrast", "mptWhiteContrast"],
                  ["Wet Magnetic Particle Ink / Suspension", "mptInk"],
                ] as const).map(([label, prefix]) => (
                  <tr key={prefix} className="border-b border-zinc-200">
                    <td className="bg-[#f1f4f9] border-r border-zinc-200 px-3 py-2 font-medium text-zinc-700">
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
                        placeholder="Product / description"
                      />
                    </td>
                  </tr>
                ))}
              </tbody>
'''
rep(PIPE_CONSUMABLES, PIPE_CONSUMABLES_NEW)

open(FORM, "w").write(s)
print("FORM SURGERY OK — all anchors matched")
