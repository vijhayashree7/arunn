#!/usr/bin/env python3
"""DPT phase-3 corrective fixes for pipeline-report-detail-view.tsx.

Repairs the three mis-targeted regions:
  1. VESSEL_MPT params table wrongly set to 10pt        → back to text-xs
  2. TANK_DPT results table has old columns             → new 7-column set
  3. TANK_MPT params table was overwritten by a stray
     copy of the new tank DPT results table             → restore amber params table
  4. Vessel + tank consumable preview tables still text-xs → 10pt (backward-search)
"""
P = "src/components/views/pipeline-report-detail-view.tsx"
s = open(P, encoding="utf-8").read()
applied = []

# ── 1. VESSEL_MPT params table back to text-xs ──
# The heading comment appears twice (VMPT then PMPT) — first occurrence is VMPT.
i = s.find('{/* 3. Magnetic Particle Testing Parameters */}')
assert i != -1
t = s.find('<table className="w-full border-collapse text-[10pt]">', i)
assert t != -1
# make sure this is the VMPT table (before the PMPT heading)
assert t < s.find('{/* 3. Magnetic Particle Testing Parameters */}', i + 10), "unexpected scope"
s = s[:t] + s[t].replace("text-[10pt]", "text-xs") + s[t + len(s[t]):]
applied.append("VESSEL_MPT params table reverted to text-xs")

# ── 2. Tank DPT results table → new columns (it already has text-[10pt]) ──
i = s.find("Dye Penetrant Testing Details ({tdptRows.length})")
assert i != -1
t = s.find("<table", i)
assert t != -1
e = s.find("</table>", t) + len("</table>")
new_tank_results = """<table className="w-full border-collapse text-[10pt]">
                      <thead>
                        <tr className="bg-fuchsia-800 text-white">
                          <th className="border border-fuchsia-900 px-2 py-2 text-center">Sl. No.</th>
                          <th className="border border-fuchsia-900 px-2 py-2 text-center">Part Details</th>
                          <th className="border border-fuchsia-900 px-2 py-2 text-center">Type of Weld</th>
                          <th className="border border-fuchsia-900 px-2 py-2 text-center">Weld Dimension</th>
                          <th className="border border-fuchsia-900 px-2 py-2 text-center">Type of Indication</th>
                          <th className="border border-fuchsia-900 px-2 py-2 text-center">Size of Indication (mm)</th>
                          <th className="border border-fuchsia-900 px-2 py-2 text-center">Observation &amp; Result</th>
                        </tr>
                      </thead>
                      <tbody>
                        {tdptRows.map((row, idx) => (
                          <tr key={idx} className="hover:bg-muted/30">
                            <td className="border border-zinc-300 px-2 py-1 text-center font-mono">{idx + 1}</td>
                            <td className="border border-zinc-300 px-2 py-1">{row.partDetails || "—"}</td>
                            <td className="border border-zinc-300 px-2 py-1 text-center">{row.weldType || "—"}</td>
                            <td className="border border-zinc-300 px-2 py-1">{row.weldDimension || "—"}</td>
                            <td className="border border-zinc-300 px-2 py-1 text-center">{row.indicationType || "—"}</td>
                            <td className="border border-zinc-300 px-2 py-1 text-center">{row.indicationSize || "—"}</td>
                            <td className="border border-zinc-300 px-2 py-1">{row.observationResult || "—"}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>"""
s = s[:t] + new_tank_results + s[e:]
applied.append("tank DPT preview results → new columns")

# ── 3. Restore the TANK_MPT params table (amber) in place of the stray table ──
i = s.find('{/* 3. Magnetic Particle Testing Parameters — grouped two-column table */}')
assert i != -1
# the stray table is the first text-[10pt] table after this heading
t = s.find('<table className="w-full border-collapse text-[10pt]">', i)
assert t != -1, "stray table not found"
e = s.find("</table>", t) + len("</table>")
tmpt_params = """<table className="w-full border-collapse text-xs">
                  <tbody>
                    {tmptParamGroups.map((group) => (
                      <Fragment key={group.title}>
                        <tr className="bg-amber-100">
                          <td colSpan={2} className="border border-zinc-300 px-3 py-1.5 font-semibold text-amber-800">
                            {group.title}
                          </td>
                        </tr>
                        {group.rows.map(([label, value, isDate], idx) => {
                          let v = value && String(value).trim() ? String(value).trim() : null;
                          if (v && isDate) {
                            try { v = new Date(v).toISOString().slice(0, 10); } catch {}
                          }
                          return (
                            <tr key={`${group.title}-${idx}`} className="border-b border-zinc-200">
                              <td className="bg-amber-50 border-r border-zinc-200 px-3 py-1.5 font-medium text-zinc-700 w-1/3">
                                {label}
                              </td>
                              <td className="px-3 py-1.5">
                                {v ? v : <span className="text-muted-foreground">—</span>}
                              </td>
                            </tr>
                          );
                        })}
                      </Fragment>
                    ))}
                  </tbody>
                </table>"""
s = s[:t] + tmpt_params + s[e:]
applied.append("TANK_MPT params table restored")

# ── 4. Vessel + tank consumable tables → 10pt (backward search from row anchors) ──
for anchor, label in [("report.vdptSolventMake", "vessel consumables 10pt"),
                      ("report.tdptSolventMake", "tank consumables 10pt")]:
    i = s.find(anchor)
    assert i != -1, label
    t = s.rfind('<table className="w-full border-collapse text-xs">', 0, i)
    assert t != -1, label
    s = s[:t] + '<table className="w-full border-collapse text-[10pt]">' + s[t + len('<table className="w-full border-collapse text-xs">'):]
    applied.append(label)

open(P, "w", encoding="utf-8").write(s)
print("CORRECTIVE OK —", len(applied), "edits applied")
for a in applied:
    print("  ✓", a)
