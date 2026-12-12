#!/usr/bin/env python3
"""DPT fixes: No. of Joints (numeric-only, no text placeholder, API guard),
Weld Dimension mm consistency (form suffix + PDF header/value), and the
Vessel/Tank DPT conditional front-page layout (4-col with photos / 2-col
without). MPT / UT / Weld Scan / Metro paths are NOT touched.
"""
import sys

def patch(path, replacements, label):
    s = open(path).read()
    for i, (old, new, cnt) in enumerate(replacements):
        n = s.count(old)
        if n != cnt:
            print(f"[{label}] anchor #{i}: found {n}x, want {cnt}: {old[:80]!r}")
            sys.exit(1)
        s = s.replace(old, new)
    open(path, "w").write(s)
    print(f"[{label}] {len(replacements)} edits applied")

FORM = "src/components/views/pipeline-report-form-view.tsx"
JOINT_CELL = '''                      <NumericTextInput
                        inputClassName="h-8 text-xs text-center"
                        value={row.noOfJoints}
                        onChange={(v) => %s(idx, { noOfJoints: v })}
                        placeholder="e.g. 12"
                        ariaLabel="No. of Joints"
                      />
'''
JOINT_CELL_NEW = '''                      <NumericTextInput
                        inputClassName="h-8 text-xs text-center"
                        value={row.noOfJoints}
                        onChange={(v) => %s(idx, { noOfJoints: v })}
                        ariaLabel="No. of Joints"
                      />
'''
form_edits = [
    # No. of Joints (DPT only): remove the text placeholder — numeric-only
    # entry, no example text. Piping + Vessel share the identical cell.
    (JOINT_CELL % "updateDptObservation", JOINT_CELL_NEW % "updateDptObservation", 2),
    (JOINT_CELL % "updateTdptRow", JOINT_CELL_NEW % "updateTdptRow", 1),
    # Vessel DPT Weld Dimension: free text ("e.g. 150 mm dia") → numeric
    # input with the mm suffix, matching the Piping table.
    ('''                    <td className="border border-zinc-300 p-1">
                      <Input
                        className="h-8 text-xs"
                        value={row.weldDimension}
                        onChange={(e) => updateDptObservation(idx, { weldDimension: e.target.value })}
                        placeholder="e.g. 150 mm dia"
                      />
                    </td>''',
     '''                    <td className="border border-zinc-300 p-1">
                      <UnitSuffixInput
                        unit="mm"
                        inputClassName="h-8 text-xs text-center"
                        value={row.weldDimension}
                        onChange={(v) => updateDptObservation(idx, { weldDimension: v })}
                        placeholder="e.g. 150"
                      />
                    </td>''', 1),
    # Tank DPT Weld Dimension: same treatment.
    ('''                    <td className="border border-zinc-300 p-1">
                      <Input
                        className="h-8 text-xs"
                        value={row.weldDimension}
                        onChange={(e) => updateTdptRow(idx, { weldDimension: e.target.value })}
                        placeholder="e.g. 12 mm thk"
                      />
                    </td>''',
     '''                    <td className="border border-zinc-300 p-1">
                      <UnitSuffixInput
                        unit="mm"
                        inputClassName="h-8 text-xs text-center"
                        value={row.weldDimension}
                        onChange={(v) => updateTdptRow(idx, { weldDimension: v })}
                        placeholder="e.g. 150"
                      />
                    </td>''', 1),
]
patch(FORM, form_edits, "form")

PDF = "src/lib/pdf/pipeline-report.ts"
pdf_edits = [
    # Shared DPT results table: Weld Dimension column header carries the
    # unit — same pattern as "Size of Indication (mm)" in the same table.
    ('  const headers = ["Sl.\\nNo.", "Part\\nDetails", "Type of\\nWeld", "Weld\\nDimension", "No. of\\nJoints", "Type of\\nIndication", "Size of\\nIndication\\n(mm)", "Observation &\\nResult"];',
     '  const headers = ["Sl.\\nNo.", "Part\\nDetails", "Type of\\nWeld", "Weld\\nDimension\\n(mm)", "No. of\\nJoints", "Type of\\nIndication", "Size of\\nIndication\\n(mm)", "Observation &\\nResult"];', 1),
    # Piping: value carried "150 mm" via formatWithUnit while the header now
    # shows the unit — print the bare number instead (legacy entries that
    # already contain "mm" are stripped, never doubled).
    ('        dim: formatWithUnit(String(o.weldDimension ?? ""), "mm"),',
     '        dim: stripMmSuffix(String(o.weldDimension ?? "")),', 1),
    # Vessel + Tank: raw values (formerly free text) → same stripping.
    ('        dim: String(o.weldDimension ?? ""),',
     '        dim: stripMmSuffix(String(o.weldDimension ?? "")),', 2),
    # Helper above drawDptResultsTable.
    ('// so no value is ever truncated or clipped. Shared by the three DPT\n// branches.\nfunction drawDptResultsTable(',
     '''// Weld Dimension prints under a "(mm)" column header — strip any trailing
// "mm" a legacy free-text entry may carry so the unit never doubles up
// ("Weld Dimension (mm): 150 mm").
function stripMmSuffix(value: string): string {
  return String(value ?? "").trim().replace(/\\s*mm\\s*$/i, "").trim();
}

// so no value is ever truncated or clipped. Shared by the three DPT
// branches.
function drawDptResultsTable(''', 1),
]
patch(PDF, pdf_edits, "pdf")

# ─── Front page: conditional 4-col / 2-col for VESSEL_DPT / TANK_DPT ──
pdf_edits2 = [
    # Flag + includeEmptyRows: DPT Tank/Vessel always show EVERY field
    # (both layouts), so switching layouts never loses information.
    ('''  const infoRows = buildFrontPageInfoRows(
    { ...(report as unknown as Record<string, unknown>), clientDetails } as unknown as FrontPageInfoReport,
    { includeEmptyRows: !hasPrimaryPhoto },
  );''',
     '''  // VESSEL_DPT / TANK_DPT: the first-page details table switches layout
  // with the photo — WITH inspection photos a 4-column key-value grid
  // (Label | Value | Label | Value), WITHOUT them the vertically arranged
  // two-column table. Both layouts render EVERY report field (empty ones
  // as "—"), so no information is lost when the layout switches.
  const isDptFrontPage = reportType === "VESSEL_DPT" || reportType === "TANK_DPT";
  const dptFourCol = isDptFrontPage && hasPrimaryPhoto;
  const infoRows = buildFrontPageInfoRows(
    { ...(report as unknown as Record<string, unknown>), clientDetails } as unknown as FrontPageInfoReport,
    { includeEmptyRows: isDptFrontPage ? true : !hasPrimaryPhoto },
  );''', 1),
    # With-photo Tank/Vessel branch: DPT goes to the two-pairs grid below;
    # MPT / UTM / Weld Scan keep the established two-column table.
    ('  } else if (isTankOrVesselLayout) {\n    const tvLabelW = orientation === "landscape" ? 190 : 150;',
     '  } else if (isTankOrVesselLayout && !dptFourCol) {\n    const tvLabelW = orientation === "landscape" ? 190 : 150;', 1),
    # Two-pairs grid gate: Piping (unchanged) + Vessel/Tank DPT with photos.
    ('  if (!isTankOrVesselLayout && hasPrimaryPhoto)\n  for (let i = 0; i < infoRows.length; i += 2) {',
     '  if ((!isTankOrVesselLayout || dptFourCol) && hasPrimaryPhoto)\n  for (let i = 0; i < infoRows.length; i += 2) {', 1),
]
patch(PDF, pdf_edits2, "pdf-frontpage")

# ─── API: numeric-only guard for No. of Joints ─────────────────────
POST = "src/app/api/pipeline-inspections/[id]/dpt-observations/route.ts"
PUT = "src/app/api/pipeline-inspections/[id]/dpt-observations/[oid]/route.ts"
HELPER = '''
// No. of Joints is numeric-only: anything that is not a plain number
// (e.g. "12 joints", "abc") is rejected to null rather than saved.
function normalizeJoints(v: unknown): string | null {
  const s = String(v ?? "").trim();
  return /^[0-9]+(\\.[0-9]+)?$/.test(s) ? s : null;
}
'''
def insert_helper_after_imports(s: str) -> str:
    marker = 'import { recordAudit } from "@/lib/audit";\n'
    assert marker in s, "import marker"
    return s.replace(marker, marker + HELPER, 1)

patch(POST, [
    ('import { recordAudit } from "@/lib/audit";\n', 'import { recordAudit } from "@/lib/audit";\n' + HELPER, 1),
    ('      noOfJoints: body.noOfJoints?.trim() || null,',
     '      noOfJoints: normalizeJoints(body.noOfJoints),', 1),
], "api-post")

s = open(PUT).read()
assert 'noOfJoints: body.noOfJoints !== undefined ? (body.noOfJoints?.trim() || null) : undefined,' in s
s = s.replace('import { recordAudit } from "@/lib/audit";\n', 'import { recordAudit } from "@/lib/audit";\n' + HELPER, 1)
s = s.replace('noOfJoints: body.noOfJoints !== undefined ? (body.noOfJoints?.trim() || null) : undefined,',
              'noOfJoints: body.noOfJoints !== undefined ? normalizeJoints(body.noOfJoints) : undefined,')
open(PUT, "w").write(s)
print("[api-put] edits applied")
print("ALL DPT PATCHES OK")
