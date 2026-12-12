#!/usr/bin/env python3
"""Revert the accidental 10pt consumables edits inside the TANK_MPT branch
(run-3 occurrence drift) — vessel/tank must stay untouched. The piping MPT
edits (earlier in the file) are kept."""
import sys

P = "src/lib/pdf/pipeline-report.ts"
s = open(P).read()

start = s.index('reportType === "TANK_MPT"')
# the consumables block sits before the next branch
end = s.index('reportType === "TANK_WELD_SCAN"')
region = s[start:end]

pairs = [
    ('''      doc.font(FONT_BOLD).fontSize(10);
      const consRowHs = consumableRows.map(([label]) => {''',
     '''      doc.font(FONT_BOLD).fontSize(8);
      const consRowHs = consumableRows.map(([label]) => {'''),
    ('''        return Math.max(20, lines * 13 + 8);''',
     '''        return Math.max(18, lines * 11 + 7);'''),
    ('''      drawDptTableHeader(doc, consHeaders, consColWidths, y, pageW, DPT_TABLE_FONT);''',
     '''      drawDptTableHeader(doc, consHeaders, consColWidths, y, pageW);'''),
    ('''          drawDptTableHeader(doc, consHeaders, consColWidths, contentTopY, pageW, DPT_TABLE_FONT);''',
     '''          drawDptTableHeader(doc, consHeaders, consColWidths, contentTopY, pageW);'''),
    ('''          doc.font(i === 0 ? FONT_BOLD : FONT_REGULAR).fontSize(10).fillColor("#000");''',
     '''          doc.font(i === 0 ? FONT_BOLD : FONT_REGULAR).fontSize(8).fillColor("#000");'''),
    ('''          shown.forEach((ln, li) => doc.text(ln, cx + 4, y + 5 + li * 12.5, { width: maxW, align: "left" }));''',
     '''          shown.forEach((ln, li) => doc.text(ln, cx + 4, y + 5 + li * 10, { width: maxW, align: "left" }));'''),
]
n_applied = 0
for old, new in pairs:
    c = region.count(old)
    if c == 1:
        region = region.replace(old, new)
        n_applied += 1
    elif c == 0 and region.count(new) == 1:
        pass  # already reverted
    else:
        print(f"unexpected count {c} for: {old[:70]!r}")
        sys.exit(1)
s = s[:start] + region + s[end:]
open(P, "w").write(s)
print(f"tank MPT consumables reverted ({n_applied} edits)")
