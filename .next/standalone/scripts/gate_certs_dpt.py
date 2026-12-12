#!/usr/bin/env python3
"""Gate the new continuous certificate layout to DPT reports only.

- pipeline-report.ts: inside `if (certificates.length > 0)`, DPT reports
  (PIPELINE_DPT / VESSEL_DPT / TANK_DPT) use the NEW continuous flow; all
  other report types keep the PREVIOUS rendering, restored verbatim from
  git HEAD (if/else — never an early return, doc.end() must still run).
- pipeline-report-detail-view.tsx: same gate for the Review preview —
  DPT reports show the new two-per-page continuous preview; other report
  types keep the previous grid sections (restored from git HEAD).
"""
import subprocess

PDF = "/home/z/my-project/src/lib/pdf/pipeline-report.ts"
VIEW = "/home/z/my-project/src/components/views/pipeline-report-detail-view.tsx"

old_pdf = subprocess.run(["git", "show", "HEAD:src/lib/pdf/pipeline-report.ts"],
                         capture_output=True, text=True, cwd="/home/z/my-project").stdout.split("\n")
old_view = subprocess.run(
    ["git", "show", "HEAD:src/components/views/pipeline-report-detail-view.tsx"],
    capture_output=True, text=True, cwd="/home/z/my-project").stdout.split("\n")

# ── 1. OLD PDF cert inner block (inside its `if (certificates.length > 0)`) ──
s = next(i for i, l in enumerate(old_pdf) if "8. CERTIFICATION SECTION" in l)
e = next(i for i, l in enumerate(old_pdf) if "── OVERRIDE NOTE ──" in l)
old_block = old_pdf[s:e]
iif = next(i for i, l in enumerate(old_block) if l.strip() == "if (certificates.length > 0) {")
# tail: [..., "    y = pageMaxY;", "  }", ""]
assert old_block[-2].strip() == "}" and old_block[-3].strip() == "y = pageMaxY;", old_block[-4:]
old_inner = old_block[iif + 1:-3]
assert any("equipCerts" in l for l in old_inner[:3])

# ── 2. OLD view cert JSX (the two grid sections) ──
vs = next(i for i, l in enumerate(old_view) if "{/* Instrument Calibration */}" in l)
ve = next(i for i, l in enumerate(old_view) if "{/* Summary Of Site Observations */}" in l)
old_view_block = old_view[vs:ve]
while old_view_block and old_view_block[-1].strip() == "":
    old_view_block.pop()
assert "Instrument Calibration (" in "\n".join(old_view_block[:6]) and old_view_block[-1].strip() == "})()}"

# ── 3. CURRENT PDF builder → if (isDptCertFlow) {new} else {legacy} ──
cur = open(PDF).read().split("\n")
cs = next(i for i, l in enumerate(cur) if "8. CERTIFICATION SECTION" in l)
iif_cur = next(i for i, l in enumerate(cur) if i > cs and l.strip() == "if (certificates.length > 0) {")
itail = next(i for i, l in enumerate(cur) if i > cs and "After certificates, set y to pageMaxY" in l)

gate_open = [
    "    const isDptCertFlow =",
    '      reportType === "PIPELINE_DPT" || reportType === "VESSEL_DPT" || reportType === "TANK_DPT";',
    "    // DPT reports use the continuous two-per-page flow below; ALL other",
    "    // report types keep the previous per-category rendering, unchanged.",
    "    if (isDptCertFlow) {",
]
out = (cur[:iif_cur + 1] + gate_open + cur[iif_cur + 1:itail]
       + ["    } else {",
          "    // ── LEGACY (non-DPT) certificate rendering — preserved verbatim ──"]
       + old_inner
       + ["    }"]
       + cur[itail:])
open(PDF, "w").write("\n".join(out))
print(f"PDF gated: new flow {itail - iif_cur - 1} lines, legacy {len(old_inner)} lines restored")

# ── 4. CURRENT detail view → conditional legacy/new preview ──
cur = open(VIEW).read().split("\n")
vstart = next(i for i, l in enumerate(cur) if l.strip().startswith("{/* Certification — mirrors"))
vend = next(i for i, l in enumerate(cur) if "{/* Summary Of Site Observations */}" in l)
new_block = cur[vstart:vend]
while new_block and new_block[-1].strip() == "":
    new_block.pop()
# body between `{report.certificates && ... (() => {` and final `})()}`
iwrap = next(i for i, l in enumerate(new_block) if l.lstrip().startswith("{report.certificates &&"))
assert new_block[-1].strip() == "})()}", new_block[-1]
new_body = new_block[iwrap + 1:-1]

gate_view = (
    ["        {/* Certification — DPT reports (Piping / Vessel / Tank DPT) mirror the",
     "            downloaded PDF: ONE continuous sequence of Equipment/Instrument",
     "            certificates followed by Personnel/Inspector certificates in upload",
     "            order, TWO per page (upper half + lower half, category changes never",
     "            start a new page, odd total leaves the lower half empty). Each",
     "            certificate shows its OWN heading immediately above it (never",
     "            merged or reused), the optional manual caption under it (blank",
     "            stays blank — never the filename), and the image centred with its",
     "            aspect ratio preserved. No bracketed numbering. Non-DPT report",
     "            types keep the previous grid preview, unchanged. */}",
     "        {(() => {",
     '          const isDptCertFlow = ["PIPELINE_DPT", "VESSEL_DPT", "TANK_DPT"].includes(report.reportType);',
     "          if (!isDptCertFlow) {",
     "            // Legacy preview — the previous grid sections, unchanged.",
     "            return (",
     "              <>"]
    + old_view_block +
    ["              </>",
     "            );",
     "          }"]
    + new_body +
    ["        })()}", ""]
)
out = cur[:vstart] + gate_view + cur[vend:]
open(VIEW, "w").write("\n".join(out))
print(f"VIEW gated: new preview {len(new_body)} lines, legacy {len(old_view_block)} lines restored")
