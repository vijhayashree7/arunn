#!/usr/bin/env python3
"""Editor-side Observation/Result split (7 table sites) + shared
ResultSelectCell dropdown (Accepted/Rejected with green/red styling)."""

PATH = "src/components/views/pipeline-report-form-view.tsx"
src = open(PATH).read()

def rep(old, new, count):
    n = src.count(old)
    assert n == count, f"expected {count}, found {n}:\n{old[:140]}"
    return src.replace(old, new)

# ── 1. Shared ResultSelectCell component + option constants ──
rep_insert = """// ─── Result dropdown (Accepted / Rejected) ───
// Shared by every Observation + Result table pair. Exactly two options; the
// selected value renders in green/red text on a light green/red highlight in
// the editor, the saved report and the exported PDF.
const RESULT_STATUS_OPTIONS = ["Accepted", "Rejected"] as const;
type ResultStatus = (typeof RESULT_STATUS_OPTIONS)[number];
const RESULT_STATUS_CLASS: Record<ResultStatus, string> = {
  Accepted: "text-emerald-700 bg-emerald-50 border-emerald-200",
  Rejected: "text-red-700 bg-red-50 border-red-200",
};
function isResultStatus(v: unknown): v is ResultStatus {
  return v === "Accepted" || v === "Rejected";
}
function ResultSelectCell({
  value,
  onChange,
  ariaLabel,
}: {
  value: string;
  onChange: (v: ResultStatus) => void;
  ariaLabel?: string;
}) {
  return (
    <Select value={isResultStatus(value) ? value : ""} onValueChange={(v) => onChange(v as ResultStatus)}>
      <SelectTrigger
        aria-label={ariaLabel}
        className={`h-8 w-full min-w-[104px] text-xs font-medium ${isResultStatus(value) ? RESULT_STATUS_CLASS[value] : ""}`}
      >
        <SelectValue placeholder="Select" />
      </SelectTrigger>
      <SelectContent>
        {RESULT_STATUS_OPTIONS.map((o) => (
          <SelectItem key={o} value={o} className={`text-xs font-medium ${RESULT_STATUS_CLASS[o]}`}>
            {o}
          </SelectItem>
        ))}
      </SelectContent>
    </Select>
  );
}
const WELD_TYPE_OPTIONS = ["Butt Weld", "Fillet Weld"];"""
src = rep("const WELD_TYPE_OPTIONS = [\"Butt Weld\", \"Fillet Weld\"];", rep_insert, 1)

# ── 2. Row interfaces + EMPTY rows + parsers ──
src = rep(
    '  result: "Accept" | "Reject";',
    """  result: "Accept" | "Reject";
  /** Result dropdown for the redesigned tables: "Accepted" | "Rejected" | "" (not selected). */
  resultStatus: string;""",
    1,
)
src = rep(
    "  observationResult: string;\n}",
    """  observationResult: string;
  /** Result dropdown: "Accepted" | "Rejected" | "" (not selected). */
  result: string;
}""",
    4,
)
src = rep(
    '  observationResult: "",\n};',
    """  observationResult: "",
  result: "",
};""",
    4,
)
src = rep(
    'observationResult: String(r.observationResult ?? ""),',
    'observationResult: String(r.observationResult ?? ""),\n        result: r.result === "Accepted" || r.result === "Rejected" ? String(r.result) : "",',
    4,
)
src = rep(
    '          observationResult: "",\n          customColumnValues: "{}",',
    """          observationResult: "",
          resultStatus: "",
          customColumnValues: "{}",""",
    1,
)
src = rep(
    '            observationResult: o.observationResult ?? o.remarks ?? "",',
    """            observationResult: o.observationResult ?? o.remarks ?? "",
            resultStatus: isResultStatus(o.resultStatus) ? o.resultStatus : "",""",
    1,
)

# ── 3. Header cells: split the combined th (3 style families) ──
src = rep(
    '<th className="border border-zinc-200 px-3 py-2.5 text-center" style={{ minWidth: 200 }}>Observation &amp; Result</th>',
    """<th className="border border-zinc-200 px-3 py-2.5 text-center" style={{ minWidth: 200 }}>Observation</th>
                  <th className="border border-zinc-200 px-3 py-2.5 text-center" style={{ minWidth: 110 }}>Result</th>""",
    3,
)
src = rep(
    '<th className="border border-[#9ca3af] px-2 py-2 text-center" style={{ minWidth: 200 }}>Observation &amp; Result</th>',
    """<th className="border border-[#9ca3af] px-2 py-2 text-center" style={{ minWidth: 200 }}>Observation</th>
                  <th className="border border-[#9ca3af] px-2 py-2 text-center" style={{ minWidth: 110 }}>Result</th>""",
    2,
)
src = rep(
    '<th className="border border-[#9ca3af] px-2 py-2 text-center" style={{ minWidth: 220 }}>Observation &amp; Result</th>',
    """<th className="border border-[#9ca3af] px-2 py-2 text-center" style={{ minWidth: 220 }}>Observation</th>
                  <th className="border border-[#9ca3af] px-2 py-2 text-center" style={{ minWidth: 110 }}>Result</th>""",
    2,
)

# ── 4. Row cells: Result cell after each Observation cell ──
SITES = [
    ("updateDptObservation", "row.resultStatus", 2),  # PIPELINE_DPT + VESSEL_DPT
    ("updateVmptRow", "row.result", 1),
    ("updateVwsRow", "row.result", 1),
    ("updateTdptRow", "row.result", 1),
    ("updateTmptRow", "row.result", 1),
    ("updateTwsRow", "row.result", 1),
]
for fn, field, count in SITES:
    anchor = f'onChange={{(e) => {fn}(idx, {{ observationResult: e.target.value }})}}'
    n = src.count(anchor)
    assert n == count, f"{fn}: expected {count}, found {n}"
    # find the </td> that closes this Observation cell and insert the Result cell after it
    parts = src.split(anchor)
    out = parts[0]
    for i, part in enumerate(parts[1:], 1):
        close = part.find("</td>")
        assert close >= 0, f"{fn}: no </td> after anchor"
        insert_at = close + len("</td>")
        cell = (
            "\n                    <td className=\"border border-zinc-300 p-1 align-middle\">\n"
            f"                      <ResultSelectCell\n"
            f"                        value={{{field}}}\n"
            f"                        onChange={{(v) => {fn}(idx, {{ {field.replace('row.', '')}: v }})}}\n"
            f"                        ariaLabel={{`Result row ${{idx + 1}}`}}\n"
            f"                      />\n"
            "                    </td>"
        )
        part = part[:insert_at] + cell + part[insert_at:]
        out += anchor + part
        if i < len(parts) - 1:
            pass
    src = out

# ── 5. colSpan updates (empty-state rows gain one column) ──
# Context-anchored: only the 7 affected tables (TANK_UTM's colSpan={9} row
# must NOT change).
src = rep(
    """{dptObservations.length === 0 && (
                  <tr>
                    <td colSpan={9}""",
    """{dptObservations.length === 0 && (
                  <tr>
                    <td colSpan={10}""",
    2,
)
src = rep(
    """{tdptRows.length === 0 && (
                  <tr>
                    <td colSpan={9}""",
    """{tdptRows.length === 0 && (
                  <tr>
                    <td colSpan={10}""",
    1,
)
src = rep(
    """{dptObservations.length > 0 && dptCustomColumns.length > 0 && (
                  <tr>
                    <td colSpan={9}""",
    """{dptObservations.length > 0 && dptCustomColumns.length > 0 && (
                  <tr>
                    <td colSpan={10}""",
    1,
)
src = rep('                    <td colSpan={8} className="text-center py-6 text-muted-foreground border border-zinc-300">',
          '                    <td colSpan={9} className="text-center py-6 text-muted-foreground border border-zinc-300">', 4)

open(PATH, "w").write(src)
print("editor edits applied OK")
