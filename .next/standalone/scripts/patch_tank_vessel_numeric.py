#!/usr/bin/env python3
"""Tank/Vessel numeric-only form conversions (requirement 6).

All edits are applied in ONE strictly descending line order, so every
edit's line numbers refer to the pristine file and stay valid. Piping /
Metro sections are never touched.
"""
import re

P = "src/components/views/pipeline-report-form-view.tsx"
lines = open(P).read().split("\n")  # 0-based index = line no - 1

def sub_in_range(start, end, old, new):
    seg = "\n".join(lines[start - 1:end])
    if old not in seg:
        raise SystemExit(f"NOT FOUND in [{start},{end}]:\n{old[:200]}")
    lines[start - 1:end] = seg.replace(old, new, 1).split("\n")

def flag_line(ln):
    i = ln - 1
    if '"numeric"' in lines[i]:
        return
    assert lines[i].rstrip().endswith('"],'), f"unexpected flag line {ln}: {lines[i]}"
    lines[i] = lines[i].rstrip()[:-1] + ', "numeric"],'

INPUT_3 = '''<Input
                        className="h-8 text-sm"
                        value={header[fieldKey]}
                        onChange={(e) => updateHeader(fieldKey, e.target.value)}
                        placeholder={placeholder}
                      />'''
COND_3 = '''{kind === "numeric" ? (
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
                      )}'''
MAP_3 = ".map(([label, fieldKey, placeholder]) => ("
MAP_4 = ".map(([label, fieldKey, placeholder, kind]) => ("

def param_block(start, end, flag_lines):
    for ln in sorted(flag_lines, reverse=True):
        flag_line(ln)
    sub_in_range(start, end, MAP_3, MAP_4)
    sub_in_range(start, end, INPUT_3, COND_3)

def add_numeric_only(dpt_call_line):
    i = dpt_call_line - 1
    assert "<DptParamControl" in lines[i], f"no DptParamControl at {dpt_call_line}"
    j = i
    while "/>" not in lines[j] and j < i + 8:
        j += 1
    assert "/>" in lines[j], f"no close for DptParamControl at {dpt_call_line}"
    indent = re.match(r"\s*", lines[j]).group(0)
    lines.insert(j, indent + "numericOnly")

# ═══ Strictly descending edits (original line numbers) ═══

# TANK_UTM clock readings (9950-9975)
sub_in_range(9950, 9975,
  '''<Input
                                    className="h-8 flex-1 text-xs px-1 text-center"
                                    inputMode="decimal"
                                    value={reading}
                                    onChange={(e) => updateTutmClockSpot(idx, clock, ri, e.target.value)}
                                    placeholder="—"
                                    aria-label={`${VUTM_CLOCK_LABELS[clock]} — reading ${ri + 1}`}
                                  />''',
  '''<NumericTextInput
                                    inputClassName="h-8 flex-1 text-xs px-1 text-center"
                                    value={reading}
                                    onChange={(v) => updateTutmClockSpot(idx, clock, ri, v)}
                                    placeholder="—"
                                    ariaLabel={`${VUTM_CLOCK_LABELS[clock]} — reading ${ri + 1}`}
                                  />''')

# TANK_WELD_SCAN other params (9294-9327)
param_block(9294, 9327, [9297])

# TANK_MPT indicationSize (9083-9100)
sub_in_range(9083, 9100,
  '''<Input
                        type="text"
                        className="h-8 text-xs text-center"
                        value={row.indicationSize}
                        onChange={(e) => updateTmptRow(idx, { indicationSize: e.target.value })}
                        placeholder="e.g. Nil"
                      />''',
  '''<NumericTextInput
                        inputClassName="h-8 text-xs text-center"
                        value={row.indicationSize}
                        onChange={(v) => updateTmptRow(idx, { indicationSize: v })}
                        placeholder="e.g. Nil or number"
                        allowNil
                      />''')

# TANK_MPT timing / equipment / surface blocks
param_block(8919, 8941, [8922, 8923])
param_block(8868, 8892, [8871])
param_block(8841, 8865, [8844])

# TANK_DPT indicationSize (8725-8745)
sub_in_range(8725, 8745,
  '''<UnitSuffixInput
                        unit="mm"
                        inputClassName="h-8 text-xs text-center"
                        value={row.indicationSize}
                        onChange={(v) => updateTdptRow(idx, { indicationSize: v })}
                        placeholder="e.g. Nil"
                      />''',
  '''<UnitSuffixInput
                        unit="mm"
                        inputClassName="h-8 text-xs text-center"
                        value={row.indicationSize}
                        onChange={(v) => updateTdptRow(idx, { indicationSize: v })}
                        placeholder="e.g. Nil or number"
                        numericOnly
                        allowNil
                      />''')

# TANK_DPT param DptParamControl calls (bottom-up)
for ln in [8564, 8538, 8512, 8485]:
    add_numeric_only(ln)

# VESSEL_UTM clock readings (8333-8358)
sub_in_range(8333, 8358,
  '''<Input
                                    className="h-8 w-14 text-xs px-1 text-center"
                                    inputMode="decimal"
                                    value={reading}
                                    onChange={(e) => updateVutmShellClockSpot(idx, clock, ri, e.target.value)}
                                    placeholder="—"
                                    aria-label={`${VUTM_CLOCK_LABELS[clock]} — reading ${ri + 1}`}
                                  />''',
  '''<NumericTextInput
                                    inputClassName="h-8 w-14 text-xs px-1 text-center"
                                    value={reading}
                                    onChange={(v) => updateVutmShellClockSpot(idx, clock, ri, v)}
                                    placeholder="—"
                                    ariaLabel={`${VUTM_CLOCK_LABELS[clock]} — reading ${ri + 1}`}
                                  />''')

# VESSEL_UTM direction readings (7920-7945)
sub_in_range(7920, 7945,
  '''<Input
                                  className="h-8 w-14 text-xs px-1 text-center"
                                  inputMode="decimal"
                                  value={reading}
                                  onChange={(e) => updateVutmDirReading(idx, ri, e.target.value)}
                                  placeholder="—"
                                  aria-label={`${dirRow.direction || "Direction"} — reading ${ri + 1}`}
                                />''',
  '''<NumericTextInput
                                  inputClassName="h-8 w-14 text-xs px-1 text-center"
                                  value={reading}
                                  onChange={(v) => updateVutmDirReading(idx, ri, v)}
                                  placeholder="—"
                                  ariaLabel={`${dirRow.direction || "Direction"} — reading ${ri + 1}`}
                                />''')

# VESSEL_WELD_SCAN other params (6979-7012)
param_block(6979, 7012, [6982])

# VESSEL_MPT indicationSize (6730-6750)
sub_in_range(6730, 6750,
  '''<Input
                        type="text"
                        className="h-8 text-xs text-center"
                        value={row.indicationSize}
                        onChange={(e) => updateVmptRow(idx, { indicationSize: e.target.value })}
                        placeholder="e.g. Nil"
                      />''',
  '''<NumericTextInput
                        inputClassName="h-8 text-xs text-center"
                        value={row.indicationSize}
                        onChange={(v) => updateVmptRow(idx, { indicationSize: v })}
                        placeholder="e.g. Nil or number"
                        allowNil
                      />''')

# VESSEL_MPT timing / equipment / surface blocks
param_block(6570, 6592, [6572, 6573])
param_block(6518, 6542, [6521])
param_block(6491, 6515, [6494])

# VESSEL_DPT indicationSize (6360-6385)
sub_in_range(6360, 6385,
  '''<UnitSuffixInput
                        unit="mm"
                        inputClassName="h-8 text-xs text-center"
                        value={row.indicationSize}
                        onChange={(v) => updateDptObservation(idx, { indicationSize: v })}
                        placeholder="e.g. Nil"
                      />''',
  '''<UnitSuffixInput
                        unit="mm"
                        inputClassName="h-8 text-xs text-center"
                        value={row.indicationSize}
                        onChange={(v) => updateDptObservation(idx, { indicationSize: v })}
                        placeholder="e.g. Nil or number"
                        numericOnly
                        allowNil
                      />''')

# VESSEL_DPT param DptParamControl calls (bottom-up)
for ln in [6201, 6175, 6149, 6122]:
    add_numeric_only(ln)

open(P, "w").write("\n".join(lines))
print("patched OK")
