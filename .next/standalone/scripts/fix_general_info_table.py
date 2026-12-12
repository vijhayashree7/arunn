#!/usr/bin/env python3
"""General Information (front-page) table fix in pipeline-report.ts:

1. Every label and value renders at 10 pt (portrait was 9 pt).
2. No prominent styling: Client / Plant Name values are no longer bold or
   enlarged — every value uses the same regular 10 pt styling as the rest
   of the table (labels stay bold for row structure).
"""
P = "src/lib/pdf/pipeline-report.ts"
src = open(P).read()


def rep(old, new, count=1):
    global src
    n = src.count(old)
    assert n == count, f"expected {count} occurrence(s), found {n}: {old[:70]!r}"
    src = src.replace(old, new)


# 1. 10 pt for the whole table; drop the prominent size constant
rep(
    '  const fontSizeInfo = orientation === "landscape" ? 10 : 9;  // increased from 8 → 10\n'
    "  const fontSizeProminent = orientation === \"landscape\" ? 11 : 10; // for Client Name + Plant Name\n",
    "  // 10 pt for EVERY label and value in the front-page information table\n"
    "  const fontSizeInfo = 10;\n",
)

# 2a. measured pass (no-photo layout) + tank/vessel photo layout — identical text, 2 sites
rep(
    '      const prominent = label === "Client" || label === "Plant Name";\n'
    "      doc.font(FONT_BOLD).fontSize(fontSizeInfo);\n"
    "      const labelH = doc.heightOfString(label, { width: tvLabelW - 2 * cellPad });\n"
    "      doc.font(prominent ? FONT_BOLD : FONT_REGULAR)\n"
    "        .fontSize(prominent ? fontSizeProminent : fontSizeInfo);\n",
    "      doc.font(FONT_BOLD).fontSize(fontSizeInfo);\n"
    "      const labelH = doc.heightOfString(label, { width: tvLabelW - 2 * cellPad });\n"
    "      doc.font(FONT_REGULAR).fontSize(fontSizeInfo);\n",
    count=2,
)
rep("        prominent,\n        labelH,\n", "        labelH,\n")

# 2b. draw pass (no-photo layout)
rep(
    "      doc.font(m.prominent ? FONT_BOLD : FONT_REGULAR)\n"
    "        .fontSize(m.prominent ? fontSizeProminent : fontSizeInfo);\n",
    "      doc.font(FONT_REGULAR).fontSize(fontSizeInfo);\n",
)

# 2c. tank/vessel photo layout — draw pass only (measured pass handled above)
rep(
    "      doc.font(prominent ? FONT_BOLD : FONT_REGULAR)\n"
    "        .fontSize(prominent ? fontSizeProminent : fontSizeInfo);\n"
    "      doc.rect(MARGIN + tvLabelW, cursorY, tvValueW, rowH).stroke(\"#888\");\n",
    "      doc.font(FONT_REGULAR).fontSize(fontSizeInfo);\n"
    "      doc.rect(MARGIN + tvLabelW, cursorY, tvValueW, rowH).stroke(\"#888\");\n",
)

# 2d. piping two-pairs grid
rep(
    "    // Determine if this row contains prominent fields (Client Name, Plant Name)\n"
    '    const leftProminent = left[0] === "Client" || left[0] === "Plant Name";\n'
    '    const rightProminent = right[0] === "Client" || right[0] === "Plant Name";\n'
    "\n"
    "    // Calculate wrapped heights for each cell\n"
    "    const leftFontSize = leftProminent ? fontSizeProminent : fontSizeInfo;\n"
    "    const rightFontSize = rightProminent ? fontSizeProminent : fontSizeInfo;\n",
    "    // Calculate wrapped heights for each cell\n"
    "    const leftFontSize = fontSizeInfo;\n"
    "    const rightFontSize = fontSizeInfo;\n",
)
rep(
    "    doc.font(leftProminent ? FONT_BOLD : FONT_REGULAR).fontSize(leftFontSize);\n"
    "    const leftValStr = left[1] ?? \"—\";\n"
    "    const rightValStr = right[1] ?? \"—\";\n"
    "    const leftValH = doc.heightOfString(leftValStr, { width: valueW - 2 * cellPad });\n"
    "    doc.font(rightProminent ? FONT_BOLD : FONT_REGULAR).fontSize(rightFontSize);\n",
    "    doc.font(FONT_REGULAR).fontSize(leftFontSize);\n"
    "    const leftValStr = left[1] ?? \"—\";\n"
    "    const rightValStr = right[1] ?? \"—\";\n"
    "    const leftValH = doc.heightOfString(leftValStr, { width: valueW - 2 * cellPad });\n"
    "    doc.font(FONT_REGULAR).fontSize(rightFontSize);\n",
)
rep(
    "    // Draw left value cell — prominent fields use larger bold font\n"
    "    doc.font(leftProminent ? FONT_BOLD : FONT_REGULAR).fontSize(leftFontSize);\n",
    "    // Draw left value cell — same regular styling as every other value\n"
    "    doc.font(FONT_REGULAR).fontSize(leftFontSize);\n",
)
rep(
    "    // Draw right value cell — prominent fields use larger bold font\n"
    "    doc.font(rightProminent ? FONT_BOLD : FONT_REGULAR).fontSize(rightFontSize);\n",
    "    // Draw right value cell — same regular styling as every other value\n"
    "    doc.font(FONT_REGULAR).fontSize(rightFontSize);\n",
)

open(P, "w").write(src)
print("front-page information table: 10 pt everywhere, no prominent value styling")
# safety: nothing left behind
for probe in ("fontSizeProminent", "leftProminent", "rightProminent", "m.prominent", "? FONT_BOLD : FONT_REGULAR"):
    print(f"  leftover {probe!r}: {src.count(probe)}")
