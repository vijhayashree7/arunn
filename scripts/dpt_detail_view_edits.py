#!/usr/bin/env python3
"""DPT redesign phase 3 — pipeline-report-detail-view.tsx (report preview).

New table columns + 10pt fonts for all DPT sections (Piping / Vessel / Tank).
Anchors are asserted-unique so MPT / UT / Weld Scan / Metro sections stay untouched.
"""
P = "src/components/views/pipeline-report-detail-view.tsx"
s = open(P, encoding="utf-8").read()
orig_len = len(s)
applied = []

def rep(old, new, label, count=1):
    global s
    c = s.count(old)
    assert c == count, f"{label}: expected {count}, found {c}"
    s = s.replace(old, new, count)
    applied.append(label)

def rep_scoped(region_anchor, old, new, label, search_before=12000):
    """Replace first `old` within `search_before` chars after region_anchor."""
    global s
    i = s.find(region_anchor)
    assert i != -1, f"region anchor missing: {label}"
    j = s.find(old, i, i + search_before)
    assert j != -1, f"old not found in region: {label}"
    s = s[:j] + new + s[j + len(old):]
    applied.append(label)

# ── 1. Type def: new observation fields ──
rep("""  dptObservations?: Array<{
    id: string;
    serialNo: number;
    sortOrder: number;
    description: string | null;
    weldType: string | null;
    indicationSize: string | null;
    result: string;
    remarks: string | null;
    customColumnValues: string | null;
  }>;""",
"""  dptObservations?: Array<{
    id: string;
    serialNo: number;
    sortOrder: number;
    description: string | null;
    weldType: string | null;
    weldDimension: string | null;
    indicationType: string | null;
    indicationSize: string | null;
    result: string;
    remarks: string | null;
    observationResult: string | null;
    customColumnValues: string | null;
  }>;""",
    "detail-view dptObservations type")

# ── 2. Piping preview: parameter table → 10pt ──
rep_scoped("{/* 3. Dye Penetrant Procedure */}",
           '<table className="w-full border-collapse text-xs">',
           '<table className="w-full border-collapse text-[10pt]">',
           "piping preview params 10pt")

# ── 3. Piping preview: consumable rows → 3-col split fields ──
rep("""              <table className="w-full border-collapse text-xs">
                <tbody>
                  {([
                    ["Solvent", report.dptSolventCleaner],
                    ["Penetrant", report.dptPenetrant],
                    ["Developer", report.dptDeveloper],
                  ] as Array<[string, string | null | undefined]>).map(([label, value], idx) => (
                    <tr key={idx} className="border-b border-zinc-200">
                      <td className="bg-purple-50 border-r border-zinc-200 px-3 py-1.5 font-medium text-zinc-700 w-1/3">
                        {label}
                      </td>
                      <td className="px-3 py-1.5">
                        {value && value.trim() ? value : <span className="text-muted-foreground">—</span>}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>""",
"""              <table className="w-full border-collapse text-[10pt]">
                <thead>
                  <tr className="bg-purple-800 text-white">
                    <th className="border border-purple-900 px-2 py-2 text-center w-1/4">Consumable</th>
                    <th className="border border-purple-900 px-2 py-2 text-center">Type / Make</th>
                    <th className="border border-purple-900 px-2 py-2 text-center">Product / Description</th>
                  </tr>
                </thead>
                <tbody>
                  {([
                    ["Solvent", report.dptSolventMake, report.dptSolventProduct ?? report.dptSolventCleaner],
                    ["Penetrant", report.dptPenetrantMake, report.dptPenetrantProduct ?? report.dptPenetrant],
                    ["Developer", report.dptDeveloperMake, report.dptDeveloperProduct ?? report.dptDeveloper],
                  ] as Array<[string, string | null | undefined, string | null | undefined]>).map(([label, make, product], idx) => (
                    <tr key={idx} className="hover:bg-muted/30">
                      <td className="bg-purple-50 border border-zinc-300 px-3 py-1.5 font-medium text-zinc-700">{label}</td>
                      <td className="border border-zinc-300 px-3 py-1.5">{make && make.trim() ? make : <span className="text-muted-foreground">—</span>}</td>
                      <td className="border border-zinc-300 px-3 py-1.5">{product && product.trim() ? product : <span className="text-muted-foreground">—</span>}</td>
                    </tr>
                  ))}
                </tbody>
              </table>""",
    "piping preview consumables → Type/Make + Product/Description")

# ── 4. Vessel preview: parameter table → 10pt ──
rep_scoped("{/* 3. Dye Penetrant Testing Parameters */}",
           '<table className="w-full border-collapse text-xs">',
           '<table className="w-full border-collapse text-[10pt]">',
           "vessel preview params 10pt")

# ── 5. Vessel preview: consumables → 3 columns ──
rep("""                  <thead>
                    <tr className="bg-purple-800 text-white">
                      <th className="border border-purple-900 px-2 py-2 text-center">Consumable</th>
                      <th className="border border-purple-900 px-2 py-2 text-center">Make</th>
                      <th className="border border-purple-900 px-2 py-2 text-center">Product / Description</th>
                      <th className="border border-purple-900 px-2 py-2 text-center">Batch Number</th>
                      <th className="border border-purple-900 px-2 py-2 text-center">Expiry Date</th>
                    </tr>
                  </thead>
                  <tbody>
                    {([
                      ["Solvent", report.vdptSolventMake, report.vdptSolventProduct, report.vdptSolventBatchNo, report.vdptSolventExpiry],
                      ["Penetrant", report.vdptPenetrantMake, report.vdptPenetrantProduct, report.vdptPenetrantBatchNo, report.vdptPenetrantExpiry],
                      ["Developer", report.vdptDeveloperMake, report.vdptDeveloperProduct, report.vdptDeveloperBatchNo, report.vdptDeveloperExpiry],
                    ] as Array<[string, string | null | undefined, string | null | undefined, string | null | undefined, string | null | undefined]>).map(([label, make, product, batchNo, expiry], idx) => (
                      <tr key={idx} className="hover:bg-muted/30">
                        <td className="bg-purple-50 border border-zinc-300 px-3 py-1.5 font-medium text-zinc-700">{label}</td>
                        <td className="border border-zinc-300 px-3 py-1.5">{make && make.trim() ? make : <span className="text-muted-foreground">—</span>}</td>
                        <td className="border border-zinc-300 px-3 py-1.5">{product && product.trim() ? product : <span className="text-muted-foreground">—</span>}</td>
                        <td className="border border-zinc-300 px-3 py-1.5">{batchNo && batchNo.trim() ? batchNo : <span className="text-muted-foreground">—</span>}</td>
                        <td className="border border-zinc-300 px-3 py-1.5">{expiry && expiry.trim() ? expiry : <span className="text-muted-foreground">—</span>}</td>
                      </tr>
                    ))}
                  </tbody>""",
"""                  <thead>
                    <tr className="bg-purple-800 text-white">
                      <th className="border border-purple-900 px-2 py-2 text-center">Consumable</th>
                      <th className="border border-purple-900 px-2 py-2 text-center">Type / Make</th>
                      <th className="border border-purple-900 px-2 py-2 text-center">Product / Description</th>
                    </tr>
                  </thead>
                  <tbody>
                    {([
                      ["Solvent", report.vdptSolventMake, report.vdptSolventProduct],
                      ["Penetrant", report.vdptPenetrantMake, report.vdptPenetrantProduct],
                      ["Developer", report.vdptDeveloperMake, report.vdptDeveloperProduct],
                    ] as Array<[string, string | null | undefined, string | null | undefined]>).map(([label, make, product], idx) => (
                      <tr key={idx} className="hover:bg-muted/30">
                        <td className="bg-purple-50 border border-zinc-300 px-3 py-1.5 font-medium text-zinc-700">{label}</td>
                        <td className="border border-zinc-300 px-3 py-1.5">{make && make.trim() ? make : <span className="text-muted-foreground">—</span>}</td>
                        <td className="border border-zinc-300 px-3 py-1.5">{product && product.trim() ? product : <span className="text-muted-foreground">—</span>}</td>
                      </tr>
                    ))}
                  </tbody>""",
    "vessel preview consumables → 3 columns")
# vessel consumable table font
rep_scoped("report.vdptSolventMake",
           '<table className="w-full border-collapse text-xs">',
           '<table className="w-full border-collapse text-[10pt]">',
           "vessel preview consumables 10pt")

# ── 6. Tank preview: parameter table → 10pt ──
rep_scoped("{/* 3. Dye Penetrant Testing Parameters — grouped two-column table */}",
           '<table className="w-full border-collapse text-xs">',
           '<table className="w-full border-collapse text-[10pt]">',
           "tank preview params 10pt")

# ── 7. Tank preview: consumables → 3 columns ──
rep("""                      <tr className="bg-fuchsia-800 text-white">
                        <th className="border border-fuchsia-900 px-2 py-2 text-center">Consumable</th>
                        <th className="border border-fuchsia-900 px-2 py-2 text-center">Make</th>
                        <th className="border border-fuchsia-900 px-2 py-2 text-center">Product / Description</th>
                        <th className="border border-fuchsia-900 px-2 py-2 text-center">Batch Number</th>
                        <th className="border border-fuchsia-900 px-2 py-2 text-center">Expiry Date</th>
                      </tr>""",
"""                      <tr className="bg-fuchsia-800 text-white">
                        <th className="border border-fuchsia-900 px-2 py-2 text-center">Consumable</th>
                        <th className="border border-fuchsia-900 px-2 py-2 text-center">Type / Make</th>
                        <th className="border border-fuchsia-900 px-2 py-2 text-center">Product / Description</th>
                      </tr>""",
    "tank preview consumables thead")
rep("""                        ["Solvent", report.tdptSolventMake, report.tdptSolventProduct, report.tdptSolventBatchNo, report.tdptSolventExpiry],
                        ["Penetrant", report.tdptPenetrantMake, report.tdptPenetrantProduct, report.tdptPenetrantBatchNo, report.tdptPenetrantExpiry],
                        ["Developer", report.tdptDeveloperMake, report.tdptDeveloperProduct, report.tdptDeveloperBatchNo, report.tdptDeveloperExpiry],
                      ] as Array<[string, string | null | undefined, string | null | undefined, string | null | undefined, string | null | undefined]>).map(([label, make, product, batchNo, expiry], idx) => (
                        <tr key={idx} className="hover:bg-muted/30">
                          <td className="bg-fuchsia-50 border border-zinc-300 px-3 py-1.5 font-medium text-zinc-700">{label}</td>
                          <td className="border border-zinc-300 px-3 py-1.5">{make && make.trim() ? make : <span className="text-muted-foreground">—</span>}</td>
                          <td className="border border-zinc-300 px-3 py-1.5">{product && product.trim() ? product : <span className="text-muted-foreground">—</span>}</td>
                          <td className="border border-zinc-300 px-3 py-1.5">{batchNo && batchNo.trim() ? batchNo : <span className="text-muted-foreground">—</span>}</td>
                          <td className="border border-zinc-300 px-3 py-1.5">{expiry && expiry.trim() ? expiry : <span className="text-muted-foreground">—</span>}</td>
                        </tr>
                      ))}}""".replace("}}", "}"),
"""                        ["Solvent", report.tdptSolventMake, report.tdptSolventProduct],
                        ["Penetrant", report.tdptPenetrantMake, report.tdptPenetrantProduct],
                        ["Developer", report.tdptDeveloperMake, report.tdptDeveloperProduct],
                      ] as Array<[string, string | null | undefined, string | null | undefined]>).map(([label, make, product], idx) => (
                        <tr key={idx} className="hover:bg-muted/30">
                          <td className="bg-fuchsia-50 border border-zinc-300 px-3 py-1.5 font-medium text-zinc-700">{label}</td>
                          <td className="border border-zinc-300 px-3 py-1.5">{make && make.trim() ? make : <span className="text-muted-foreground">—</span>}</td>
                          <td className="border border-zinc-300 px-3 py-1.5">{product && product.trim() ? product : <span className="text-muted-foreground">—</span>}</td>
                        </tr>
                      ))}""",
    "tank preview consumables rows → 3 columns")
rep_scoped("report.tdptSolventMake",
           '<table className="w-full border-collapse text-xs">',
           '<table className="w-full border-collapse text-[10pt]">',
           "tank preview consumables 10pt")

# 8-10. Results tables (region-based: heading anchor → first </table>)
def replace_table_region(heading_anchor, new_table, label):
    global s
    i = s.find(heading_anchor)
    assert i != -1, f"heading missing: {label}"
    t = s.find('<table className="w-full border-collapse text-xs">', i)
    assert t != -1, f"table not found: {label}"
    e = s.find("</table>", t)
    assert e != -1
    e += len("</table>")
    s = s[:t] + new_table + s[e:]
    applied.append(label)

# 8. Tank preview results
replace_table_region("Dye Penetrant Testing Details ({tdptRows.length})", """<table className="w-full border-collapse text-[10pt]">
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
                    </table>""", "tank preview results → new columns + 10pt")

# 9. Piping preview results
replace_table_region("DPT Inspection Results ({report.dptObservations.length})", """<table className="w-full border-collapse text-[10pt]">
                  <thead>
                    <tr className="bg-purple-800 text-white">
                      <th className="border border-purple-900 px-2 py-2 text-center">Sl. No.</th>
                      <th className="border border-purple-900 px-2 py-2 text-center">Part Details</th>
                      <th className="border border-purple-900 px-2 py-2 text-center">Type of Weld</th>
                      <th className="border border-purple-900 px-2 py-2 text-center">Weld Dimension</th>
                      <th className="border border-purple-900 px-2 py-2 text-center">Type of Indication</th>
                      <th className="border border-purple-900 px-2 py-2 text-center">Size of Indication (mm)</th>
                      <th className="border border-purple-900 px-2 py-2 text-center">Observation &amp; Result</th>
                    </tr>
                  </thead>
                  <tbody>
                    {report.dptObservations.map((obs) => (
                      <tr key={obs.id} className="hover:bg-muted/30">
                        <td className="border border-zinc-300 px-2 py-1 text-center font-mono">{obs.serialNo}</td>
                        <td className="border border-zinc-300 px-2 py-1">{obs.description ?? "—"}</td>
                        <td className="border border-zinc-300 px-2 py-1 text-center">{obs.weldType ?? "—"}</td>
                        <td className="border border-zinc-300 px-2 py-1">{obs.weldDimension ?? "—"}</td>
                        <td className="border border-zinc-300 px-2 py-1 text-center">{obs.indicationType ?? "—"}</td>
                        <td className="border border-zinc-300 px-2 py-1 text-center">{obs.indicationSize ?? "—"}</td>
                        <td className="border border-zinc-300 px-2 py-1">{obs.observationResult || obs.remarks || obs.result || "—"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>""", "piping preview results → new columns + 10pt")

# 10. Vessel preview results
replace_table_region("Dye Penetrant Testing Details ({report.dptObservations.length})", """<table className="w-full border-collapse text-[10pt]">
                <thead>
                  <tr className="bg-purple-800 text-white">
                    <th className="border border-purple-900 px-2 py-2 text-center">Sl. No.</th>
                    <th className="border border-purple-900 px-2 py-2 text-center">Part Details</th>
                    <th className="border border-purple-900 px-2 py-2 text-center">Type of Weld</th>
                    <th className="border border-purple-900 px-2 py-2 text-center">Weld Dimension</th>
                    <th className="border border-purple-900 px-2 py-2 text-center">Type of Indication</th>
                    <th className="border border-purple-900 px-2 py-2 text-center">Size of Indication (mm)</th>
                    <th className="border border-purple-900 px-2 py-2 text-center">Observation &amp; Result</th>
                  </tr>
                </thead>
                <tbody>
                  {report.dptObservations.map((obs) => (
                    <tr key={obs.id} className="hover:bg-muted/30">
                      <td className="border border-zinc-300 px-2 py-1 text-center font-mono">{obs.serialNo}</td>
                      <td className="border border-zinc-300 px-2 py-1">{obs.description ?? "—"}</td>
                      <td className="border border-zinc-300 px-2 py-1 text-center">{obs.weldType ?? "—"}</td>
                      <td className="border border-zinc-300 px-2 py-1">{obs.weldDimension ?? "—"}</td>
                      <td className="border border-zinc-300 px-2 py-1 text-center">{obs.indicationType ?? "—"}</td>
                      <td className="border border-zinc-300 px-2 py-1 text-center">{obs.indicationSize ?? "—"}</td>
                      <td className="border border-zinc-300 px-2 py-1">{obs.observationResult || obs.remarks || obs.result || "—"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>""", "vessel preview results → new columns + 10pt")

open(P, "w", encoding="utf-8").write(s)
print("PHASE 3 OK —", len(applied), "edits applied")
for a in applied:
    print("  ✓", a)
print(f"size {orig_len} → {len(s)}")
