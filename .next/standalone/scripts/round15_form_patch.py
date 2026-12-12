#!/usr/bin/env python3
"""Round 15 — form-side patches (Weld Scan dropdowns shared with Metro UT,
monospace removed from report form fields)."""
P = "src/components/views/pipeline-report-form-view.tsx"
s = open(P).read()


def rep(old, new, count=1):
    global s
    n = s.count(old)
    assert n == count, f"expected {count}, found {n}: {old[:80]!r}"
    s = s.replace(old, new)


# Export the selector + shared option lists (single source of truth for
# every Weld Scan instrument table: Piping rows, Vessel, Tank and Metro UT).
rep("function ConsumableSelector({", """// Restricted Weld Scan instrument option lists (reference layout):
//   Machine Make — Olympus / Modsonic (+ Other / Custom free text)
//   Model       — the four predefined models (+ Other / Custom free text)
export const WS_MACHINE_MAKES = [
  { value: "Olympus", label: "Olympus" },
  { value: "Modsonic", label: "Modsonic" },
];
export const WS_MACHINE_MODELS = [
  { value: "Epoch 600", label: "Epoch 600" },
  { value: "Epoch 650", label: "Epoch 650" },
  { value: "USM Go", label: "USM Go" },
  { value: "MasterScan", label: "MasterScan" },
];

export function ConsumableSelector({""")

make_lit = '[{ value: "Olympus", label: "Olympus" }, { value: "Modsonic", label: "Modsonic" }]'
model_lit = '[{ value: "Epoch 600", label: "Epoch 600" }, { value: "Epoch 650", label: "Epoch 650" }, { value: "USM Go", label: "USM Go" }, { value: "MasterScan", label: "MasterScan" }]'
rep(make_lit, "WS_MACHINE_MAKES", count=3)
rep(model_lit, "WS_MACHINE_MODELS", count=3)

# One font family for all report form data (reference: Geist Sans) — drop
# the monospace styling from report inputs and table cells.
n = s.count(" font-mono")
s = s.replace(" font-mono", "")
print(f"  removed {n} font-mono usages")
open(P, "w").write(s)
print(f"patched {P}")

# ── Metro form: UT UFD machine make/model use the same dropdowns ──
P2 = "src/components/views/metro-report-form-view.tsx"
s = open(P2).read()
old = 'import { Badge } from "@/components/ui/badge";'
assert s.count(old) == 1
s = s.replace(old, old + '\nimport { ConsumableSelector, WS_MACHINE_MAKES, WS_MACHINE_MODELS } from "./pipeline-report-form-view";')

old = '''          <FieldInput label="Machine Make" value={String(ufd.machineMake ?? "")} onChange={(v) => setNested("ufd", "machineMake", v)} />
          <FieldInput label="Model" value={String(ufd.model ?? "")} onChange={(v) => setNested("ufd", "model", v)} />'''
assert s.count(old) == 1
s = s.replace(old, '''          {/* Machine Make / Model: the same restricted dropdowns as the
             Weld Scan instrument tables (Olympus / Modsonic + the four
             predefined models), with Other / Custom free text when the
             instrument is not on the list. Existing saved values that are
             not on the list keep rendering as the current custom value. */}
          <ConsumableSelector
            value={String(ufd.machineMake ?? "")}
            onChange={(v) => setNested("ufd", "machineMake", v)}
            options={WS_MACHINE_MAKES}
            placeholder="Select"
            customPrompt="Enter machine make"
          />
          <ConsumableSelector
            value={String(ufd.model ?? "")}
            onChange={(v) => setNested("ufd", "model", v)}
            options={WS_MACHINE_MODELS}
            placeholder="Select"
            customPrompt="Enter model"
          />''')
open(P2, "w").write(s)
print(f"patched {P2}")
