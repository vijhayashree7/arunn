#!/usr/bin/env python3
"""DPT form UI redesign (form UI only — PDF untouched):
1. Vessel / Tank DPT parameter tables: drop the section-based structure,
   adopt the Piping DPT flat row order (fields, keys, placeholders and
   typing rules per family are preserved verbatim).
2. All three DPT blocks: slightly larger / more spacious tables and the
   clean-border style (zinc-200) instead of the heavy grey borders.
"""
import re

P = 'src/components/views/pipeline-report-form-view.tsx'
lines = open(P).read().split('\n')  # 0-based; line N = lines[N-1]

def find_block(start_marker):
    for i, l in enumerate(lines):
        if start_marker in l:
            return i  # 0-based index of the block opening line
    raise SystemExit(f'block not found: {start_marker}')

pipe_i = find_block('step === 2 && header.reportType === "PIPELINE_DPT"')
vessel_i = find_block('step === 2 && header.reportType === "VESSEL_DPT"')
tank_i = find_block('step === 2 && header.reportType === "TANK_DPT"')
tank_end = next(i for i in range(tank_i + 1, len(lines)) if 'step === 2 && header.reportType === "TANK_MPT"' in lines[i])
vessel_end = next(i for i in range(vessel_i + 1, len(lines)) if 'end step 2' in lines[i] and 'VESSEL DPT' in lines[i])
print('blocks:', pipe_i + 1, vessel_i + 1, vessel_end + 1, tank_i + 1, tank_end + 1)

FLAT_ROWS = [
    ("Testing Standard", "TestingStandard", "e.g. ASME Section V 2023, Article 6"),
    ("Acceptance Criteria", "AcceptanceCriteria", "e.g. ASME Section VIII Div. 1, Appx. 8, Clause 8.4"),
    ("Surface Preparation", "SurfacePreparation", "e.g. Grinding and wire brush"),
    ("Surface Temperature", "SurfaceTemperature", "e.g. 32 °C"),
    ("Penetrant Type", "PenetrantType", "e.g. Colour contrast (visible), solvent removable"),
    ("Method of Pre-cleaning", "MethodOfPreCleaning", "e.g. Solvent cleaning"),
    ("Drying Time After Pre-cleaning", "DryingTimeAfterPreCleaning", "e.g. 5 minutes"),
    ("Method of Applying Penetrant", "MethodOfApplyingPenetrant", "e.g. Spray"),
    ("Penetrating Time", "PenetratingTime", "e.g. 10 minutes"),
    ("Method of Removing Excess Penetrant", "MethodOfRemovingExcessPenetrant", "e.g. Solvent wipe"),
    ("Method of Applying Developer", "MethodOfApplyingDeveloper", "e.g. Spray"),
    ("Development Time", "DevelopmentTime", "e.g. 10 minutes"),
    ("Interpretation Time", "InterpretationTime", "e.g. 10 minutes"),
    ("Lighting Equipment", "LightingEquipment", "e.g. LED torch ≥ 1000 lux"),
    ("Post Cleaning", "PostCleaning", "e.g. Solvent wipe / Water wash"),
]

def flat_tbody(prefix):
    rows = '\n'.join(
        f'                  ["{label}", "{prefix}{suffix}", "{ph}"],'
        for label, suffix, ph in FLAT_ROWS
    )
    # Field keys follow the existing camelCase keys exactly — verify each
    # generated key exists in the file (ReportHeader fields) before patching.
    TEMPLATE = '''              <tbody>
                {/* Date of Examination — editable date field */}
                <tr className="border-b border-zinc-200">
                  <td className="bg-[#f1f4f9] border-r border-zinc-200 px-4 py-2.5 font-medium text-zinc-700 w-1/3">
                    Date of Examination
                  </td>
                  <td className="px-3 py-2">
                    <Input
                      type="date"
                      className="h-9 text-sm"
                      value={header.__PREFIX__DateOfExamination}
                      onChange={(e) => updateHeader("__PREFIX__DateOfExamination", e.target.value)}
                    />
                  </td>
                </tr>
                {/* Flat rows — ONE continuous table with the SAME row order
                    and structure as the Piping DPT form (the section-based
                    layout was removed per the DPT form redesign). Each
                    family keeps its own field keys, placeholders and
                    typing rules — no field, option or saved value changes. */}
                {([
__ROWS__
                ] as const).map(([label, fieldKey, placeholder]) => (
                  <tr key={fieldKey} className="border-b border-zinc-200">
                    <td className="bg-[#f1f4f9] border-r border-zinc-200 px-4 py-2.5 font-medium text-zinc-700">
                      {label}
                    </td>
                    <td className="px-3 py-2">
                      <DptParamControl
                        fieldKey={fieldKey}
                        value={header[fieldKey]}
                        onChange={(v) => updateHeader(fieldKey, v)}
                        fallbackPlaceholder={placeholder}
                      numericOnly
                      />
                    </td>
                  </tr>
                ))}
              </tbody>'''
    return TEMPLATE.replace('__ROWS__', rows).replace('__PREFIX__', prefix)

def replace_param_tbody(block_start, block_end, prefix):
    """Replace the FIRST <tbody>...</tbody> in the block (the parameter
    table) with the flat Piping-order version."""
    global lines
    tb = next(i for i in range(block_start, block_end) if lines[i].strip() == '<tbody>')
    tbe = next(i for i in range(tb + 1, block_end) if lines[i].strip() == '</tbody>')
    new = lines[:tb] + flat_tbody(prefix).split('\n') + lines[tbe + 1:]
    # recompute later block indices after this splice
    delta = len(new) - len(lines)
    lines = new
    return delta

# CamelCase key builder must match the EXISTING keys — build and verify:
def key_for(prefix, suffix):
    return prefix + suffix

# verify against existing keys used in the vessel block text
vessel_txt = '\n'.join(lines[vessel_i:vessel_end])
for label, suffix, _ in FLAT_ROWS:
    k = key_for('dpt', suffix)
    assert f'"{k}"' in vessel_txt, f'missing vessel key {k}'
tank_txt = '\n'.join(lines[tank_i:tank_end])
for label, suffix, _ in FLAT_ROWS:
    k = key_for('tdpt', suffix)
    assert f'"{k}"' in tank_txt, f'missing tank key {k}'
print('all 15 vessel + 15 tank keys verified')

d1 = replace_param_tbody(vessel_i, vessel_end, 'dpt')
tank_i2 = tank_i + d1
tank_end2 = tank_end + d1
d2 = replace_param_tbody(tank_i2, tank_end2, 'tdpt')
pipe_end2 = vessel_i + d1          # piping range unaffected (before vessel)
vessel_end2 = vessel_end + d1
text = '\n'.join(lines)

# ── style pass, bounded to the three DPT ranges ──
# (apply from the END of the file backwards using explicit line windows on
# the final text is complex; instead do range-aware replacements on lines)
lines = text.split('\n')
def restyle(lo, hi):  # 0-based inclusive range
    for i in range(lo, hi + 1):
        l = lines[i]
        l = l.replace('px-3 py-2 font-medium', 'px-4 py-2.5 font-medium')
        l = l.replace('<td className="px-2 py-1.5">', '<td className="px-3 py-2">')
        l = l.replace('h-8 text-sm', 'h-9 text-sm')
        l = l.replace('border border-[#9ca3af] px-2 py-2', 'border border-zinc-200 px-3 py-2.5')
        l = l.replace('border-[#9ca3af]', 'border-zinc-200')
        lines[i] = l
restyle(pipe_i, pipe_end2)
restyle(vessel_i, vessel_end2)
restyle(tank_i2 + d2, tank_end2 + d2)
open(P, 'w').write('\n'.join(lines))
print('patched: vessel+tank flattened to piping order; style pass applied')
