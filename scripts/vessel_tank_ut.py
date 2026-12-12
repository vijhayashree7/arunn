#!/usr/bin/env python3
"""Vessel UT / Tank UT corrections:
1. Remove placeholder/empty rows ("No ... recorded.") from report tables —
   tables end after the last real data row; data rows untouched.
2. Enable Engineering Drawings upload for VESSEL_UTM + TANK_UTM in the
   editor and the PDF drawing-pages section (reuses the Piping flow:
   one page per drawing, centered, aspect ratio preserved)."""

FAIL = []

def rep(src, old, new, count, tag):
    n = src.count(old)
    if n != count:
        FAIL.append(f"{tag}: expected {count}, found {n}")
        return src
    return src.replace(old, new)

P = "src/lib/pdf/pipeline-report.ts"
s = open(P).read()

# ── 1a. drawDptResultsTable: no placeholder row (the screenshot's row) ──
s = rep(s, """  if (rows.length === 0) {
    const rowH = minRowH;
    doc.font(TABLE_FONT_REGULAR).fontSize(fontSz).fillColor("#666");
    doc.rect(MARGIN, y, usable, rowH).stroke("#bbb");
    doc.text(emptyText, MARGIN + 4, y + 7, { width: usable - 8, align: "center" });
    doc.fillColor("#000");
    y += rowH;
  }
  return y + 10;""",
"""  // No placeholder row: the table ends directly after the last actual
  // data row (an empty table shows just its header). emptyText is kept in
  // the signature for call-site compatibility but is never drawn.
  return y + 10;""", 1, "dpt results placeholder")

# ── 1b. visual observations (pipeline visual report) ──
s = rep(s, """    // If no observations, emit a placeholder row
    if (visualObservations.length === 0) {
      doc.font(FONT_REGULAR).fontSize(FONT_SIZE_BODY).fillColor("#666");
      doc.rect(MARGIN, y, pageW - 2 * MARGIN, rowH2).stroke("#bbb");
      doc.text("No visual observations recorded.", MARGIN + 4, y + 6, {
        width: pageW - 2 * MARGIN - 8, align: "center",
      });
      doc.fillColor("#000");
      y += rowH2;
    }
""", "", 1, "visual obs placeholder")

# ── 1c. vessel MPT details ──
s = rep(s, """      if (vmptObs.length === 0) {
        doc.font(TABLE_FONT_REGULAR).fontSize(TABLE_BODY_FONT).fillColor("#666");
        doc.rect(MARGIN, y, vUsable, vRowH).stroke("#bbb");
        doc.text("No MPT details recorded.", MARGIN + 4, y + 9, { width: vUsable - 8, align: "center" });
        doc.fillColor("#000");
        y += vRowH;
      }
""", "", 1, "vmpt placeholder")

# ── 1d. pipeline MPT observations ──
s = rep(s, """      if (mptObs.length === 0) {
        doc.font(TABLE_FONT_REGULAR).fontSize(FONT_SIZE_BODY).fillColor("#666");
        doc.rect(MARGIN, y, pageW - 2 * MARGIN, rowH).stroke("#bbb");
        doc.text("No MPT observations recorded.", MARGIN + 4, y + 6, { width: pageW - 2 * MARGIN - 8, align: "center" });
        doc.fillColor("#000");
        y += rowH;
      }
""", "", 1, "pmpt placeholder")

# ── 1e. tank MPT details ──
s = rep(s, """      if (tmptObs.length === 0) {
        doc.font(TABLE_FONT_REGULAR).fontSize(TABLE_BODY_FONT).fillColor("#666");
        doc.rect(MARGIN, y, vUsable, vRowH).stroke("#bbb");
        doc.text("No MPT details recorded.", MARGIN + 4, y + 9, { width: vUsable - 8, align: "center" });
        doc.fillColor("#000");
        y += vRowH;
      }
""", "", 1, "tmpt placeholder")

# ── 1f. weld scan details (vessel + tank — identical blocks) ──
s = rep(s, """      if (vwsObs.length === 0) {
        doc.font(TABLE_FONT_REGULAR).fontSize(TABLE_BODY_FONT).fillColor("#6b7280");
        doc.text("No weld scan testing details recorded.", MARGIN, y + 4);
        doc.fillColor("#000");
        y += 20;
      }
""", "", 1, "vws placeholder")
s = rep(s, """      if (twsObs.length === 0) {
        doc.font(TABLE_FONT_REGULAR).fontSize(TABLE_BODY_FONT).fillColor("#6b7280");
        doc.text("No weld scan testing details recorded.", MARGIN, y + 4);
        doc.fillColor("#000");
        y += 20;
      }
""", "", 1, "tws placeholder")

# ── 1g. component measurement rows (×2 identical blocks) ──
s = rep(s, """        if (utmRows.length === 0) {
          doc.font(TABLE_FONT_REGULAR).fontSize(TABLE_BODY_FONT).fillColor("#6b7280");
          doc.text("No component measurement rows recorded.", MARGIN, y + 4);
          doc.fillColor("#000");
          y += 18;
        }
""", "", 2, "utm component placeholders")

# ── 1h. tank UTM course/plate rows ──
s = rep(s, """      if (tutmRows.length === 0) {
        doc.font(TABLE_FONT_REGULAR).fontSize(TABLE_BODY_FONT).fillColor("#6b7280");
        doc.text("No course / plate measurement rows recorded.", MARGIN, y + 4);
        doc.fillColor("#000");
        y += 18;
      }
""", "", 1, "tutm placeholder")

# ── 2a. PDF: drawings now included for Vessel UT + Tank UT ──
s = rep(s, """  "VESSEL_UTM",
""", "", 1, "NO_DRAWINGS VESSEL_UTM")
s = rep(s, """  "TANK_UTM",
""", "", 1, "NO_DRAWINGS TANK_UTM")
s = rep(s, """const NO_DRAWINGS_REPORT_TYPES: ReportType[] = [
  "PIPELINE_DPT",
  "PIPELINE_MPT",
  "PIPELINE_WELD_SCAN",
  "PIPELINE_CONDITION",
  "VESSEL_DPT",
  "VESSEL_MPT",
  "VESSEL_WELD_SCAN",
  "TANK_DPT",
  "TANK_MPT",
  "TANK_WELD_SCAN",
];""",
"""// VESSEL_UTM and TANK_UTM were removed from this list: Vessel UT and
// Tank UT reports now carry Engineering Drawings like Piping UT Thickness
// (one page per drawing in the PDF, centered, aspect ratio preserved).
const NO_DRAWINGS_REPORT_TYPES: ReportType[] = [
  "PIPELINE_DPT",
  "PIPELINE_MPT",
  "PIPELINE_WELD_SCAN",
  "PIPELINE_CONDITION",
  "VESSEL_DPT",
  "VESSEL_MPT",
  "VESSEL_WELD_SCAN",
  "TANK_DPT",
  "TANK_MPT",
  "TANK_WELD_SCAN",
];""", 1, "NO_DRAWINGS comment")

open(P, "w").write(s)

# ── 2b. editor: Drawings card on Step 1 for Vessel UT + Tank UT ──
F = "src/components/views/pipeline-report-form-view.tsx"
f = open(F).read()
f = rep(f, """  const INCLUDES_DRAWINGS: boolean =
    header.reportType === "PIPELINE_THICKNESS" ||
    header.reportType === "PIPELINE_VISUAL" ||
    header.reportType === "PIPELINE_CONDITION";""",
"""  const INCLUDES_DRAWINGS: boolean =
    header.reportType === "PIPELINE_THICKNESS" ||
    header.reportType === "PIPELINE_VISUAL" ||
    header.reportType === "PIPELINE_CONDITION" ||
    // Vessel UT and Tank UT carry Engineering Drawings like Piping UT
    // Thickness (same upload UI, one PDF page per drawing).
    header.reportType === "VESSEL_UTM" ||
    header.reportType === "TANK_UTM";""", 1, "INCLUDES_DRAWINGS")
f = rep(f, """      {/* ═══ ENGINEERING DRAWINGS (part of Step 1 for report types that use them) ═══
          Shown on Step 1 for Thickness / Visual / Condition reports.
          DPT / MPT / Weld Scan do NOT have engineering drawings.""",
"""      {/* ═══ ENGINEERING DRAWINGS (part of Step 1 for report types that use them) ═══
          Shown on Step 1 for Piping Thickness / Visual / Condition and
          Vessel UT / Tank UT reports.
          DPT / MPT / Weld Scan do NOT have engineering drawings.""", 1, "editor comment")

open(F, "w").write(f)

if FAIL:
    print("\n".join(FAIL))
    raise SystemExit(1)
print("all Vessel/Tank UT edits applied OK")
