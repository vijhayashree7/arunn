#!/usr/bin/env python3
"""Round 13 — Weld Scan (P/V/T): Machine Make restricted to Olympus/Modsonic/
Other-Custom; Model = the four reference models + Other-Custom; both use the
existing ConsumableSelector (dropdown + revealed custom text input)."""
P = "src/components/views/pipeline-report-form-view.tsx"
s = open(P).read()


def rep(old, new, count=1):
    global s
    n = s.count(old)
    assert n == count, f"expected {count}, found {n}: {old[:90]!r}"
    s = s.replace(old, new)


# 1. Machine Make — only Olympus + Modsonic (+ built-in Other / Custom).
rep('''                          <Select value={row.machineMake ?? ""} onValueChange={(v) => { const n = [...rows]; n[idx] = { ...row, machineMake: v }; setHeader((h) => ({ ...h, wsInstrumentRows: JSON.stringify(n) })); }}>
                            <SelectTrigger className="h-8 text-xs"><SelectValue placeholder="Select" /></SelectTrigger>
                            <SelectContent>
                              {["Olympus", "Krautkramer", "GE", "Sonatest", "Other / Custom"].map((m) => <SelectItem key={m} value={m}>{m}</SelectItem>)}
                            </SelectContent>
                          </Select>''',
    '''                          <ConsumableSelector
                            value={row.machineMake ?? ""}
                            onChange={(v) => { const n = [...rows]; n[idx] = { ...row, machineMake: v }; setHeader((h) => ({ ...h, wsInstrumentRows: JSON.stringify(n) })); }}
                            options={[{ value: "Olympus", label: "Olympus" }, { value: "Modsonic", label: "Modsonic" }]}
                            placeholder="Select"
                            customPrompt="Enter machine make"
                          />''')

# 2. Model — the four reference models (exact names/spelling from the
#    screenshot) + built-in Other / Custom. No other options.
rep('''                          <Select value={row.model ?? ""} onValueChange={(v) => { const n = [...rows]; n[idx] = { ...row, model: v }; setHeader((h) => ({ ...h, wsInstrumentRows: JSON.stringify(n) })); }}>
                            <SelectTrigger className="h-8 text-xs"><SelectValue placeholder="Select" /></SelectTrigger>
                            <SelectContent>
                              {["Epoch 600", "Epoch 650", "USM Go", "MasterScan", "Other / Custom"].map((m) => <SelectItem key={m} value={m}>{m}</SelectItem>)}
                            </SelectContent>
                          </Select>''',
    '''                          <ConsumableSelector
                            value={row.model ?? ""}
                            onChange={(v) => { const n = [...rows]; n[idx] = { ...row, model: v }; setHeader((h) => ({ ...h, wsInstrumentRows: JSON.stringify(n) })); }}
                            options={[{ value: "Epoch 600", label: "Epoch 600" }, { value: "Epoch 650", label: "Epoch 650" }, { value: "USM Go", label: "USM Go" }, { value: "MasterScan", label: "MasterScan" }]}
                            placeholder="Select"
                            customPrompt="Enter model"
                          />''')

# 3. Exact custom-option label per spec ("Other / Custom", no ellipsis).
rep('''            Other / Custom…''', '''            Other / Custom''')

open(P, "w").write(s)
print("Weld Scan make/model selectors done")
