#!/usr/bin/env python3
"""Move the RLA Remanent Life Calculation block in the Word generator from
before Site Observation to after the Hardness Testing photographs gallery,
matching the client's ToC order (9. Remanent Life Calculation after 8.
Hardness Testing). Also drops the forced page break in the RLE photo
galleries so photographs begin in the remaining space of the current page."""
import re

PATH = "/home/z/my-project/src/lib/word/pipeline-report.ts"
src = open(PATH, encoding="utf-8").read()

start_marker = "    // ── 4 REMANENT LIFE CALCULATION (4.1 SHELL) — Word mirror of the PDF ──"
end_marker = "    // ── SITE OBSERVATION (auto-numbered after the calculation chapter) ──"

si = src.index(start_marker)
ei = src.index(end_marker)
block = src[si:ei]
src = src[:si] + src[ei:]

# Fix the moved block's own comment (section number now follows Hardness).
block = block.replace(
    "    // ── 4 REMANENT LIFE CALCULATION (4.1 SHELL) — Word mirror of the PDF ──",
    "    // ── REMANENT LIFE CALCULATION (9.1 SHELL) — Word mirror of the PDF:\n"
    "    //    printed AFTER the Hardness Testing photographs and BEFORE the\n"
    "    //    Certification section, per the client's ToC order (1 Result and\n"
    "    //    Conclusion, 2 Observation and Summary, 3 Site Observation, 4 UT,\n"
    "    //    5 Weld Scan, 6 MPT, 7 DPT, 8 Hardness Testing, 9 Remanent Life\n"
    "    //    Calculation, 10 Certification) ──",
)

anchor = '    await rleGallery(allPhotos.filter((pp) => pp.category === "HARDNESS"), rleHardBranch, "Photographs");\n'
if anchor not in src:
    raise SystemExit("hardness gallery anchor not found")
src = src.replace(anchor, anchor + "\n" + block, 1)

# RLE photo galleries: no forced page break — photographs begin on the
# current page whenever the previous section leaves room (Word breaks
# naturally between the cantSplit rows; a row is never split).
old_gallery = """      const num = branch.sub(heading);
      body.push(pageBreak());
      rleHeading(num + " " + heading);"""
new_gallery = """      const num = branch.sub(heading);
      // RLA (client correction): no forced page break — the gallery starts
      // on the current page when the preceding section leaves room for at
      // least one complete photograph box. Rows are cantSplit, so an
      // individual photograph box is never split across pages; Word/Writer
      // paginate between complete rows and keep the 6-per-page rhythm on
      // full pages. Heading keepNext keeps the heading with its content.
      rleHeading(num + " " + heading);"""
if old_gallery not in src:
    raise SystemExit("gallery page-break block not found")
src = src.replace(old_gallery, new_gallery, 1)

open(PATH, "w", encoding="utf-8").write(src)
print("moved OK; gallery page-break removed OK")
