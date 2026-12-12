#!/usr/bin/env python3
"""Round 2: add the missing "Weld Dimension (mm)" header column to the five
findings tables whose rows carry a Weld Dimension cell without a <th>
(Piping/Vessel/Tank DPT + Vessel/Tank MPT — Piping MPT has no such column),
convert the Vessel/Tank MPT Weld Dimension cells to the mm-suffix numeric
input, and match the MPT PDF tables (header + stripped values)."""
import sys

def patch(path, replacements, label):
    s = open(path).read()
    for i, (old, new, cnt) in enumerate(replacements):
        n = s.count(old)
        if n != cnt:
            print(f"[{label}] anchor #{i}: found {n}x, want {cnt}: {old[:90]!r}")
            sys.exit(1)
        s = s.replace(old, new)
    open(path, "w").write(s)
    print(f"[{label}] {len(replacements)} edits applied")

FORM = "src/components/views/pipeline-report-form-view.tsx"
DPT_JOINTS_TH = '''                  <th className="border border-zinc-200 px-3 py-2.5 text-center" style={{ minWidth: 90 }}>No. of Joints</th>'''
MPT_JOINTS_TH = '''                  <th className="border border-[#9ca3af] px-2 py-2 text-center" style={{ minWidth: 90 }}>No. of Joints</th>'''
WELD_DIM = '''<th className="{cls} text-center" style={{ {{{{ minWidth: 110 }}}}>Weld Dimension (mm)</th>'''

MPT_ID_TH = '''                  <th className="border border-[#9ca3af] px-2 py-2 text-center" style={{ minWidth: 90 }}>ID</th>\n'''
MPT_WELD_TH = '''                  <th className="border border-[#9ca3af] px-2 py-2 text-center" style={{ minWidth: 110 }}>Weld Dimension (mm)</th>\n'''

patch(FORM, [
    # Piping / Vessel / Tank DPT header rows
    (DPT_JOINTS_TH,
     '''                  <th className="border border-zinc-200 px-3 py-2.5 text-center" style={{ minWidth: 110 }}>Weld Dimension (mm)</th>\n''' + DPT_JOINTS_TH, 3),
    # Vessel / Tank MPT header rows (ID → Joints pair; Piping MPT has
    # Weld Type → Joints and no Weld Dimension column — untouched)
    (MPT_ID_TH + MPT_JOINTS_TH, MPT_ID_TH + MPT_WELD_TH + MPT_JOINTS_TH, 2),
    # Vessel MPT Weld Dimension cell: free text ("e.g. 10 mm thk") → mm suffix input
    ('''                      <Input
                        className="h-8 text-xs"
                        value={row.weldDimension}
                        onChange={(e) => updateVmptRow(idx, { weldDimension: e.target.value })}
                        placeholder="e.g. 10 mm thk"
                      />''',
     '''                      <UnitSuffixInput
                        unit="mm"
                        inputClassName="h-8 text-xs text-center"
                        value={row.weldDimension}
                        onChange={(v) => updateVmptRow(idx, { weldDimension: v })}
                        placeholder="e.g. 10"
                      />''', 1),
    # Tank MPT Weld Dimension cell: same treatment
    ('''                      <Input
                        className="h-8 text-xs"
                        value={row.weldDimension}
                        onChange={(e) => updateTmptRow(idx, { weldDimension: e.target.value })}
                        placeholder="e.g. 10 mm thk"
                      />''',
     '''                      <UnitSuffixInput
                        unit="mm"
                        inputClassName="h-8 text-xs text-center"
                        value={row.weldDimension}
                        onChange={(v) => updateTmptRow(idx, { weldDimension: v })}
                        placeholder="e.g. 10"
                      />''', 1),
], "form")

PDF = "src/lib/pdf/pipeline-report.ts"
patch(PDF, [
    # Vessel + Tank MPT results table header: carry the unit (shared line, 2 sites)
    ('  const vHeaders = ["Sl.\\nNo", "Part Details", "ID", "Weld\\nDimension", "No. of\\nJoints", "Size of Indication\\nApprox. (mm)", "Observation & Result"];',
     '  const vHeaders = ["Sl.\\nNo", "Part Details", "ID", "Weld\\nDimension\\n(mm)", "No. of\\nJoints", "Size of Indication\\nApprox. (mm)", "Observation & Result"];', 2),
    # Vessel + Tank MPT weld-dim cells: strip a legacy trailing "mm" so the
    # unit never doubles under the (mm) header
    ('          obs.weldDimension ?? "—",',
     '          stripMmSuffix(String(obs.weldDimension ?? "")) || "—",', 2),
], "pdf")

print("ALL ROUND-2 PATCHES OK")
