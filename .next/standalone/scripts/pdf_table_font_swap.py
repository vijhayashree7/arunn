#!/usr/bin/env python3
"""Swap the PDF table-text font to the Calibri-metric faces (TABLE_FONT_*).

Scope guardrails:
- Only line ranges that draw the 12 report tables (and their placeholders)
  are touched. Headings inside those ranges use FONT_SIZE_SUB/FONT_SIZE_MAIN
  and are excluded by the size guard.
- Narrative/rich-text code (drawRichBlock, pdfRtFont, drawHeadingAndBody,
  front page) is outside the ranges and stays Geist.
- After swapping, every line inside the ranges that still references
  FONT_REGULAR / FONT_BOLD is printed for manual review.
"""
import re

PATH = "src/lib/pdf/pipeline-report.ts"

# (start, end) inclusive, 1-based — pristine line numbers before this edit.
RANGES = [
    (2109, 2277),   # PIPELINE_THICKNESS section (table + placeholder)
    (2379, 3319),   # PIPELINE_DPT, VESSEL_DPT, VESSEL_MPT, PIPELINE_MPT, PIPELINE_WELD_SCAN sections
    (3330, 3840),   # VESSEL_UTM section
    (3841, 3923),   # TANK_DPT section
    (3924, 4105),   # TANK_MPT section
    (4106, 4329),   # TANK_WELD_SCAN section
    (4330, 4650),   # TANK_UTM section
    (5320, 5399),   # visual observation table helpers (legacy type, 7.5pt kept)
    (5401, 5477),   # condition assessment grid (stops before its narrative blocks)
    (5548, 5552),   # table size constants block (unchanged, kept for review marker)
    (5553, 5638),   # wrapPdfCellLines, gridHeaderHeight, gridRowMetrics, drawGridRow
    (5640, 5683),   # kvRowMetrics, drawKvRow
    (5684, 5999),   # DPT procedure/consumables/results tables + dptRow helpers
    (6006, 6107),   # drawTableHeader, measurementCells/RowHeight/drawMeasurementRow
]

# Sizes that mark TABLE text (as opposed to section headings drawn inside the
# same ranges): table body size constants, parameterised sizes, the 12pt body
# size and the legacy 7.5pt visual table.
TABLE_SIZE_RE = re.compile(
    r"fontSize\((TABLE_BODY_FONT|DPT_TABLE_FONT|fontSz|fontSize|fontSizeInfo|FONT_SIZE_BODY|12|7.5)\)"
)
# Measuring helpers that take the font as an argument.
MEASURE_FN_RE = re.compile(r"\b(wrapPdfCellLines|gridRowMetrics|kvRowMetrics|gridHeaderHeight|dptRowHeight)\(")
HEADING_SIZE_RE = re.compile(r"fontSize\((FONT_SIZE_SUB|FONT_SIZE_MAIN)\)")

src = open(PATH).read()
lines = src.split("\n")

changed = 0
for start, end in RANGES:
    for i in range(start - 1, min(end, len(lines))):
        line = lines[i]
        if "FONT_REGULAR" not in line and "FONT_BOLD" not in line:
            continue
        if "TABLE_FONT_REGULAR" in line or "TABLE_FONT_BOLD" in line:
            continue
        is_table_context = bool(TABLE_SIZE_RE.search(line)) or bool(MEASURE_FN_RE.search(line))
        if not is_table_context:
            continue
        new = line.replace("FONT_REGULAR", "TABLE_FONT_REGULAR").replace("FONT_BOLD", "TABLE_FONT_BOLD")
        if new != line:
            lines[i] = new
            changed += 1

open(PATH, "w").write("\n".join(lines))
print(f"swapped {changed} lines to TABLE_FONT_*")

print("\n── leftover FONT_REGULAR/FONT_BOLD inside ranges (manual review):")
for start, end in RANGES:
    for i in range(start - 1, min(end, len(lines))):
        line = lines[i]
        if re.search(r"(?<!TABLE_)FONT_(REGULAR|BOLD)", line):
            print(f"{i+1}: {line.strip()[:150]}")
