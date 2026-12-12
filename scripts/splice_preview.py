#!/usr/bin/env python3
"""Replace the continuous HTML mock preview in pipeline-report-detail-view.tsx
with the page-based PdfPagePreview (real PDF pages via pdf.js)."""
PATH = "/home/z/my-project/src/components/views/pipeline-report-detail-view.tsx"
lines = open(PATH).read().split("\n")

s = next(i for i, l in enumerate(lines) if "---------- PRINTABLE REPORT ----------" in l)
e = next(i for i, l in enumerate(lines) if "---------- WORKFLOW DIALOG ----------" in l)
assert s < e

new = [
    "      {/* ---------- PRINTABLE REPORT ---------- */}",
    "      {/* The Review shows the ACTUAL downloaded PDF rendered page by page",
    "          (pdf.js) inside A4 page frames — identical page breaks, headers,",
    "          footers, margins, spacing, tables, images, colours and page breaks",
    "          as the file the reviewer downloads. Scroll vertically through the",
    "          pages one after another; click a page to enlarge it. The old",
    "          continuous HTML mock preview was removed so the Review view and",
    "          the downloaded PDF can never drift apart. */}",
    "      <PdfPagePreview report={report} />",
    "",
]
out = lines[:s] + new + lines[e:]
open(PATH, "w").write("\n".join(out))
print(f"replaced lines {s+1}..{e} ({e-s} lines) with PdfPagePreview")
