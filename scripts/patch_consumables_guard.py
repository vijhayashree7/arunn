#!/usr/bin/env python3
"""Move the three Consumable Details heading blocks to measure-first form."""

P = "/home/z/my-project/src/lib/pdf/pipeline-report.ts"
s = open(P).read()

REPL_A = '''      const consUsable = pageW - 2 * MARGIN;
      const consColWidths = orientation === "landscape"
        ? [110, 160, Math.max(160, consUsable - 110 - 160)]
        : [90, 110, Math.max(120, consUsable - 90 - 110)];
      const consHeaders = ["Consumable", "Make", "Product / Description"];
      // Measure the REAL wrapped header height BEFORE the heading so the
      // heading + header + first row always travel together (no orphaned
      // headings at the bottom of a page).
      const realConsHeaderH = gridHeaderHeight(doc, consHeaders, consColWidths);
      if (y + 24 + realConsHeaderH + 22 > pageMaxY) { y = addNewPage(); }
      y += 4;
'''

OLD_A = '''      const consHeaderH = 36;
      if (y + 24 + consHeaderH + 18 > pageMaxY) { y = addNewPage(); }
      y += 4;
'''

OLD_B_TAIL = '''      const consUsable = pageW - 2 * MARGIN;
      const consColWidths = orientation === "landscape"
        ? [110, 160, Math.max(160, consUsable - 110 - 160)]
        : [90, 110, Math.max(120, consUsable - 90 - 110)];
      const consHeaders = ["Consumable", "Make", "Product / Description"];

      const realConsHeaderH = gridHeaderHeight(doc, consHeaders, consColWidths);
      drawDptTableHeader(doc, consHeaders, consColWidths, y, pageW, TABLE_BODY_FONT, realConsHeaderH);
'''

NEW_B_TAIL = '''      drawDptTableHeader(doc, consHeaders, consColWidths, y, pageW, TABLE_BODY_FONT, realConsHeaderH);
'''

count = 0
while OLD_A in s:
    s = s.replace(OLD_A, REPL_A, 1)
    count += 1
b_count = s.count(OLD_B_TAIL)
s = s.replace(OLD_B_TAIL, NEW_B_TAIL)

open(P, "w").write(s)
print("A replacements:", count, "| B removals:", b_count)
print("remaining estimate guards:", s.count("const consHeaderH = 36"))
