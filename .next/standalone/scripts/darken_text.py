#!/usr/bin/env python3
"""Darken report content text (round: charcoal #2B2B2B).

PDF: introduce CONTENT_TEXT constant and apply it to content-toned grays
(#333 values/captions, #444/#666 signature-block text, #374151 TOC entries,
#6b7280 empty-table notes, #444 photo-fallback text). Pure-black body text
(#000), headings (#1f2937), table-header fg, footer, placeholders and status
colors stay untouched.

Editor: pin .report-table-font content cells/inputs to #333333 (th/labels
and status spans keep their own colors).
"""

P = "src/lib/pdf/pipeline-report.ts"
s = open(P).read()

# 1. Shared constant next to the other report color constants.
anchor = 'const TABLE_HEADER_FG = "#1f2937";        // dark grey'
assert anchor in s, "anchor for constant missing"
s = s.replace(
    anchor,
    anchor
    + '\n// Body/table CONTENT text colour — dark charcoal (client request:\n'
    + '// slightly darker, near-black but not pure black). Headings, table\n'
    + '// headers, footers and status colours deliberately keep their own shades.\n'
    + 'const CONTENT_TEXT = "#2b2b2b";',
    1,
)

# 2. Replace the content-toned grays with the constant.
REPLACEMENTS = [
    # Bold table values (Vessel/Tank UT grids)
    ('doc.font(FONT_BOLD).fontSize(FONT_SIZE_BODY).fillColor("#333");',
     'doc.font(FONT_BOLD).fontSize(FONT_SIZE_BODY).fillColor(CONTENT_TEXT);'),
    # Signature blocks: label / designation / date
    ('doc.font(FONT_REGULAR).fontSize(FONT_SIZE_BODY).fillColor("#666");',
     'doc.font(FONT_REGULAR).fontSize(FONT_SIZE_BODY).fillColor(CONTENT_TEXT);'),
    ('doc.font(FONT_REGULAR).fontSize(FONT_SIZE_BODY).fillColor("#444");',
     'doc.font(FONT_REGULAR).fontSize(FONT_SIZE_BODY).fillColor(CONTENT_TEXT);'),
    ('doc.fontSize(FONT_SIZE_BODY).fillColor("#666");',
     'doc.fontSize(FONT_SIZE_BODY).fillColor(CONTENT_TEXT);'),
    # TOC index entries
    ('doc.font(TABLE_FONT_REGULAR).fontSize(FONT_SIZE_BODY).fillColor("#374151");',
     'doc.font(TABLE_FONT_REGULAR).fontSize(FONT_SIZE_BODY).fillColor(CONTENT_TEXT);'),
    # Empty-table note inside a table
    ('doc.font(TABLE_FONT_REGULAR).fontSize(TABLE_BODY_FONT).fillColor("#6b7280");',
     'doc.font(TABLE_FONT_REGULAR).fontSize(TABLE_BODY_FONT).fillColor(CONTENT_TEXT);'),
    # Photo caption helpers + fallback text
    ('doc.font(fontRegular).fontSize(opts?.captionFontSize ?? FONT_SIZE_BODY).fillColor("#333");',
     'doc.font(fontRegular).fontSize(opts?.captionFontSize ?? FONT_SIZE_BODY).fillColor(CONTENT_TEXT);'),
    ('doc.font(FONT_BOLD).fontSize(FONT_SIZE_BODY).fillColor("#333");',
     'doc.font(FONT_BOLD).fontSize(FONT_SIZE_BODY).fillColor(CONTENT_TEXT);'),
    ('doc.font(fontRegular).fontSize(FONT_SIZE_BODY).fillColor("#333");',
     'doc.font(fontRegular).fontSize(FONT_SIZE_BODY).fillColor(CONTENT_TEXT);'),
    ('doc.font(FONT_REGULAR).fontSize(8).fillColor("#444");',
     'doc.font(FONT_REGULAR).fontSize(8).fillColor(CONTENT_TEXT);'),
]
counts = []
for old, new in REPLACEMENTS:
    n = s.count(old)
    s = s.replace(old, new)
    counts.append((old.split('fillColor(')[1][:14], n))
open(P, "w").write(s)
for frag, n in counts:
    print(f"  {n:2d} × {frag}")

# 3. Editor: pin report-table content (not th/labels) to #333333.
C = "src/app/globals.css"
c = open(C).read()
old_block = """.report-table-font,
.report-table-font th,
.report-table-font td,
.report-table-font input,
.report-table-font select,
.report-table-font textarea {
  font-family: Calibri, Carlito, "Segoe UI", sans-serif;
  font-size: 12pt;
}"""
new_block = """.report-table-font,
.report-table-font th,
.report-table-font td,
.report-table-font input,
.report-table-font select,
.report-table-font textarea {
  font-family: Calibri, Carlito, "Segoe UI", sans-serif;
  font-size: 12pt;
}

/* Report CONTENT text — dark charcoal (#333333) in the editor, matching
   the exported PDFs (#2b2b2b). Applied to body cells and editable values
   only: th/labels keep their colour, and green/red status spans keep their
   own explicit colour classes. */
.report-table-font td,
.report-table-font input,
.report-table-font select,
.report-table-font textarea,
.report-table-font [data-slot="select-trigger"] span {
  color: #333333;
}"""
assert old_block in c, "globals.css block not found"
c = c.replace(old_block, new_block, 1)
open(C, "w").write(c)
print("globals.css updated")
