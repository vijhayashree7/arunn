#!/usr/bin/env python3
"""Metro PDF: 10 pt table text everywhere + Approvals footer (reference layout).

1. FONT SIZE — every table on all four Metro reports renders at 10 pt:
   cell()/cellH()/dataTable defaults, per-generator infoSize, info strips,
   note strips, UFD/probe/scanning section headings, certificate headings,
   result tables, and the column-width measurement helper (so minimum
   column widths account for the larger font and nothing breaks mid-word).
   Fixed row heights that would clip a 10 pt line are raised to 20.
   Letterhead (company name/address/report title) and the page-number footer
   are NOT table text and keep their sizes.

2. APPROVALS FOOTER — one unified bordered table for all four types,
   matching the reference image:
     Approvals | Inspected & Reviewed By | Approved By
     Organization | Arun Tech Industrial Services Pvt Ltd | client org
     Name | inspector/reviewer name | approver name
     Signature | (signing space) | (signing space)
     Date | date | date
   It replaces the three bespoke sign-off blocks (MPT/DPT two-column
   sign-off, UT INSPECTED BY row, WPQT rotated "Accepted by" block) and
   moves to a fresh page instead of overlapping content.

3. DATE DISPLAY — fields now fed by the calendar picker (DPT Date, WPQT
   Date, WPQT Date of Issue) print through fmtDate (dd.mm.yyyy) like the
   other date fields; approval dates print dd-MMM-yyyy as in the reference.
   Unparseable legacy values still print verbatim.
"""
P = "src/lib/pdf/metro-report.ts"
src = open(P).read()


def rep(old, new, count=1):
    global src
    n = src.count(old)
    assert n == count, f"expected {count}, found {n}: {old[:80]!r}"
    src = src.replace(old, new)


# ── 1. defaults: cell / cellH / dataTable ──
rep("function cell(doc: Doc, x: number, y: number, w: number, h: number, text: string, opts: CellOpts = {}) {\n  const size = opts.size ?? 8.5;",
    "function cell(doc: Doc, x: number, y: number, w: number, h: number, text: string, opts: CellOpts = {}) {\n  const size = opts.size ?? 10;")
rep("function cellH(doc: Doc, text: string, w: number, opts: CellOpts = {}): number {\n  const size = opts.size ?? 8.5;\n  return Math.max(16, textH(doc, text, w - 6, size, opts.bold ?? false) + 6);",
    "function cellH(doc: Doc, text: string, w: number, opts: CellOpts = {}): number {\n  const size = opts.size ?? 10;\n  return Math.max(20, textH(doc, text, w - 6, size, opts.bold ?? false) + 6);")
rep("  const size = opts.rowFontSize ?? 8.5;\n  const maxRowY = opts.maxRowY ?? PAGE_H - M - 20;\n  const headerH = Math.max(...cols.map((c) => cellH(doc, c.label, c.w, { bold: true, size: 8.5 })), 18);",
    "  const size = opts.rowFontSize ?? 10;\n  const maxRowY = opts.maxRowY ?? PAGE_H - M - 20;\n  const headerH = Math.max(...cols.map((c) => cellH(doc, c.label, c.w, { bold: true, size: 10 })), 20);")
rep("cell(doc, x, atY, c.w, headerH, c.label, { bold: true, size: 8.5, fill: TABLE_HEADER_BG });",
    "cell(doc, x, atY, c.w, headerH, c.label, { bold: true, size: 10, fill: TABLE_HEADER_BG });")

# ── 2. strips + per-generator infoSize ──
rep("const h = Math.max(18, cellH(doc, value, CONTENT_W - labelW - 6, { size: 8.5 }));",
    "const h = Math.max(20, cellH(doc, value, CONTENT_W - labelW - 6, { size: 10 }));")
rep('cell(doc, M, y, labelW, h, label, { bold: true, size: 8.5 });\n  cell(doc, M + labelW, y, CONTENT_W - labelW, h, value, { size: 8.5, align: "left" });',
    'cell(doc, M, y, labelW, h, label, { bold: true, size: 10 });\n  cell(doc, M + labelW, y, CONTENT_W - labelW, h, value, { size: 10, align: "left" });')
rep("function noteStrip(doc: Doc, y: number, text: string, size = 8.5, bold = false): number {",
    "function noteStrip(doc: Doc, y: number, text: string, size = 10, bold = false): number {")
rep("const infoSize = 8.5;", "const infoSize = 10;", count=4)

# UT column-width measurement must use the 10 pt font
rep("  const fontW = (s: string, bold: boolean) => {\n    setFont(doc, bold, 8.5);",
    "  const fontW = (s: string, bold: boolean) => {\n    setFont(doc, bold, 10);")

def rep_all(old, new):
    global src
    n = src.count(old)
    assert n >= 1, f"none found: {old[:80]!r}"
    src = src.replace(old, new)
    print(f"  rep_all ({n}x): {old[:40]!r}")


# ── 3. remaining explicit table sizes → 10 ──
rep_all("size: 8.5", "size: 10")        # every remaining table cell
rep_all("size: 9.5", "size: 10")        # section heading strips (DPT / WPQT)
rep_all(", 9, true)", ", 10, true)")    # positional noteStrip headings
rep_all("size: 9,", "size: 10,")        # certificate statement cell
rep_all("size: 9 }", "size: 10 }")      # certificate statement height calc

# ── 4. fixed heights that would clip a 10 pt line ──
rep_all("Math.max(17,", "Math.max(20,")
rep_all("Math.max(18,", "Math.max(20,")
rep_all("const hProc = 17;", "const hProc = 20;")
rep_all("const hAcc = 17;", "const hAcc = 20;")
rep_all("const ivValH = 18;", "const ivValH = 20;")
rep_all("const headH = 18;", "const headH = 20;")
rep_all("const wdHeadH = 18;", "const wdHeadH = 20;")
rep_all("const ndtHeadH = 18;", "const ndtHeadH = 20;")
rep_all("const ivHeadH = 18;", "const ivHeadH = 20;")
rep_all("const certHeadH = 18;", "const certHeadH = 20;")

# ── 5. date fields now fed by the calendar picker print via fmtDate ──
rep('cell(doc, M + halfW + 62, y, halfW - 62, r2, S(state, "date"), { size: infoSize });',
    'cell(doc, M + halfW + 62, y, halfW - 62, r2, fmtDate(S(state, "date")), { size: infoSize });')
rep('["Company", S(state, "company"), "Date", S(state, "date")],',
    '["Company", S(state, "company"), "Date", fmtDate(S(state, "date"))],')
rep("cell(doc, M, y, ivW, ivValH, S(state, \"dateOfIssue\"), { size: infoSize });",
    "cell(doc, M, y, ivW, ivValH, fmtDate(S(state, \"dateOfIssue\")), { size: infoSize });")

# ── 6. unified Approvals footer replaces drawSignOff ──
rep('''// ─── Two-column sign-off block (MPT) ──────────────────────────────────

function drawSignOff(
  doc: Doc,
  y: number,
  o: { leftHeading: string; rightHeading: string; inspectedName: string; inspectedDate: string; approvedName: string; approvedDate: string },
): number {
  const headH = 20;
  const rowH = 24;
  const colW = (CONTENT_W - 90) / 2;
  const maxRowY = PAGE_H - M - 20;
  const totalH = headH + rowH * 3 + 4;
  if (y + totalH > maxRowY) {
    doc.addPage();
    y = M;
  }
  cell(doc, M, y, 90, headH, "", { size: 8 });
  cell(doc, M + 90, y, colW, headH, o.leftHeading, { bold: true, size: 10 });
  cell(doc, M + 90 + colW, y, colW, headH, o.rightHeading, { bold: true, size: 10 });
  cell(doc, M, y + headH, 90, rowH, "Name", { bold: true, size: 10 });
  cell(doc, M + 90, y + headH, colW, rowH, o.inspectedName, { size: 10, align: "left", valign: "center" });
  cell(doc, M + 90 + colW, y + headH, colW, rowH, o.approvedName, { size: 10, align: "left", valign: "center" });
  cell(doc, M, y + headH + rowH, 90, rowH, "Signature", { bold: true, size: 10 });
  cell(doc, M + 90, y + headH + rowH, colW, rowH, "", {});
  cell(doc, M + 90 + colW, y + headH + rowH, colW, rowH, "", {});
  cell(doc, M, y + headH + rowH * 2, 90, rowH, "Date", { bold: true, size: 10 });
  cell(doc, M + 90, y + headH + rowH * 2, colW, rowH, o.inspectedDate, { size: 10 });
  cell(doc, M + 90 + colW, y + headH + rowH * 2, colW, rowH, o.approvedDate, { size: 10 });
  return y + totalH;
}''',
    '''// ─── Approvals footer (all four Metro reports) ────────────────────────
// Reference layout: a bordered three-column table — a label column
// (Approvals / Organization / Name / Signature / Date) plus the
// "Inspected & Reviewed By" and "Approved By" approval columns, with a
// tall Signature row. Placed at the bottom of the report; when the report
// content would overlap it, the whole footer moves to a fresh page.

function fmtDateHuman(v: string): string {
  if (!v) return "";
  const d = new Date(v);
  if (isNaN(d.getTime())) return v;
  return `${String(d.getDate()).padStart(2, "0")}-` +
    `${d.toLocaleString("en-GB", { month: "short" })}-${d.getFullYear()}`;
}

function drawApprovalsFooter(
  doc: Doc,
  y: number,
  o: {
    inspectedOrg: string;
    approvedOrg: string;
    inspectedName: string;
    approvedName: string;
    inspectedDate: string;
    approvedDate: string;
  },
): number {
  const size = 10;
  const headH = 22;
  const rowH = 24;
  const sigH = 48;
  const labelW = 95;
  const colW = (CONTENT_W - labelW) / 2;
  const maxRowY = PAGE_H - M - 20;
  const totalH = headH + rowH + rowH + sigH + rowH;
  let yy = y;
  if (yy + totalH > maxRowY) {
    doc.addPage();
    yy = M;
  }
  cell(doc, M, yy, labelW, headH, "Approvals", { bold: true, size, fill: TABLE_HEADER_BG });
  cell(doc, M + labelW, yy, colW, headH, "Inspected & Reviewed By", { bold: true, size, fill: TABLE_HEADER_BG });
  cell(doc, M + labelW + colW, yy, colW, headH, "Approved By", { bold: true, size, fill: TABLE_HEADER_BG });
  yy += headH;
  cell(doc, M, yy, labelW, rowH, "Organization", { bold: true, size });
  cell(doc, M + labelW, yy, colW, rowH, o.inspectedOrg, { size, align: "left" });
  cell(doc, M + labelW + colW, yy, colW, rowH, o.approvedOrg, { size, align: "left" });
  yy += rowH;
  cell(doc, M, yy, labelW, rowH, "Name", { bold: true, size });
  cell(doc, M + labelW, yy, colW, rowH, o.inspectedName, { size, align: "left" });
  cell(doc, M + labelW + colW, yy, colW, rowH, o.approvedName, { size, align: "left" });
  yy += rowH;
  cell(doc, M, yy, labelW, sigH, "Signature", { bold: true, size });
  cell(doc, M + labelW, yy, colW, sigH, "", { size });
  cell(doc, M + labelW + colW, yy, colW, sigH, "", { size });
  yy += sigH;
  cell(doc, M, yy, labelW, rowH, "Date", { bold: true, size });
  cell(doc, M + labelW, yy, colW, rowH, o.inspectedDate, { size });
  cell(doc, M + labelW + colW, yy, colW, rowH, o.approvedDate, { size });
  return yy + totalH;
}''')

# ── 7. MPT call site ──
rep('''  // Sign-off block (Inspected by Arun Tech | Reviewed by <client>)
  drawSignOff(doc, y + 4, {
    leftHeading: "Inspected by Arun Tech",
    rightHeading: S(state, "signOff.approvedByHeading") || `Reviewed by ${clientName}`,
    inspectedName: S(state, "signOff.inspectedName"),
    inspectedDate: S(state, "signOff.inspectedDate"),
    approvedName: S(state, "signOff.approvedName"),
    approvedDate: S(state, "signOff.approvedDate"),
  });''',
    '''  // Approvals footer (reference layout)
  drawApprovalsFooter(doc, y + 4, {
    inspectedOrg: "Arun Tech Industrial Services Pvt Ltd",
    approvedOrg: clientName,
    inspectedName: S(state, "signOff.inspectedName"),
    approvedName: S(state, "signOff.approvedName"),
    inspectedDate: fmtDateHuman(S(state, "signOff.inspectedDate")),
    approvedDate: fmtDateHuman(S(state, "signOff.approvedDate")),
  });''')

# ── 8. DPT call site ──
rep('''  // Approvals block
  y = drawSignOff(doc, y + 4, {
    leftHeading: S(state, "inspectedByHeading") || "Inspected & Reviewed by Arun Tech Industrial Services Pvt Ltd",
    rightHeading: S(state, "approvedByHeading") || `Approved by ${clientName}`,
    inspectedName: S(state, "inspectedName"),
    inspectedDate: S(state, "approvalDate"),
    approvedName: S(state, "approvedName"),
    approvedDate: S(state, "approvalDate"),
  });''',
    '''  // Approvals footer (reference layout)
  y = drawApprovalsFooter(doc, y + 4, {
    inspectedOrg: "Arun Tech Industrial Services Pvt Ltd",
    approvedOrg: clientName,
    inspectedName: S(state, "inspectedName"),
    approvedName: S(state, "approvedName"),
    inspectedDate: fmtDateHuman(S(state, "approvalDate")),
    approvedDate: fmtDateHuman(S(state, "approvalDate")),
  });''')

# ── 9. UT: replace the INSPECTED BY block ──
rep('''  // INSPECTED BY block
  const insHeadH = 18;
  const insRowH = 40;
  const maxRowY = PAGE_H - M - 20;
  if (y + insHeadH + insRowH > maxRowY) {
    doc.addPage();
    y = M;
  }
  const insColW = (CONTENT_W - 110) / 3;
  cell(doc, M, y, 110, insHeadH, "INSPECTED BY", { bold: true, size: 10 });
  cell(doc, M + 110, y, insColW, insHeadH, "NAME", { bold: true, size: 10 });
  cell(doc, M + 110 + insColW, y, insColW, insHeadH, "SIGNATURE", { bold: true, size: 10 });
  cell(doc, M + 110 + insColW * 2, y, insColW, insHeadH, "DATE", { bold: true, size: 10 });
  cell(doc, M, y + insHeadH, 110, insRowH, "ARUNTECH INDUSTRIAL SERVICES PRIVATE LIMITED", { size: 7.5, bold: true });
  cell(doc, M + 110, y + insHeadH, insColW, insRowH, S(state, "inspectedName"), { size: infoSize, valign: "center" });
  cell(doc, M + 110 + insColW, y + insHeadH, insColW, insRowH, "", {});
  cell(doc, M + 110 + insColW * 2, y + insHeadH, insColW, insRowH, S(state, "inspectedDate"), { size: infoSize, valign: "center" });
  y += insHeadH + insRowH;''',
    '''  // Approvals footer (reference layout)
  const utClientName = String(((report.client as Rec | undefined) ?? {}).name ?? "");
  y = drawApprovalsFooter(doc, y + 6, {
    inspectedOrg: "Arun Tech Industrial Services Pvt Ltd",
    approvedOrg: utClientName,
    inspectedName: S(state, "inspectedName"),
    approvedName: "",
    inspectedDate: fmtDateHuman(S(state, "inspectedDate")),
    approvedDate: "",
  });''')

# ── 10. WPQT: replace the rotated "Accepted by" block ──
rep('''  // Accepted by (vertical label) | Date | Name | Signature
  const accHeadH = 18;
  const accRowH = 34;
  const maxRowY = PAGE_H - M - 20;
  if (y + accHeadH + accRowH > maxRowY) {
    doc.addPage();
    y = M;
  }
  const accW = (CONTENT_W - 34) / 3;
  setFont(doc, true, 8);
  doc.save().translate(M + 17, y + (accHeadH + accRowH) / 2).rotate(-90).fillColor("#000");
  doc.text("Accepted by", -24, -6, { lineBreak: false, width: 80, align: "center" });
  doc.restore();
  cell(doc, M, y, 34, accHeadH + accRowH, "", { fill: TABLE_HEADER_BG });
  cell(doc, M + 34, y, accW, accHeadH, "Date", { bold: true, size: 10, fill: TABLE_HEADER_BG });
  cell(doc, M + 34 + accW, y, accW, accHeadH, "Name", { bold: true, size: 10, fill: TABLE_HEADER_BG });
  cell(doc, M + 34 + accW * 2, y, accW, accHeadH, "Signature", { bold: true, size: 10, fill: TABLE_HEADER_BG });
  cell(doc, M + 34, y + accHeadH, accW, accRowH, S(state, "acceptedDate"), { size: infoSize, valign: "center" });
  cell(doc, M + 34 + accW, y + accHeadH, accW, accRowH, S(state, "acceptedName"), { size: infoSize, valign: "center" });
  cell(doc, M + 34 + accW * 2, y + accHeadH, accW, accRowH, "", {});''',
    '''  // Approvals footer (reference layout)
  const wpqtClientName = String(((report.client as Rec | undefined) ?? {}).name ?? "");
  drawApprovalsFooter(doc, y + 6, {
    inspectedOrg: "Arun Tech Industrial Services Pvt Ltd",
    approvedOrg: wpqtClientName,
    inspectedName: String(((report.inspector as Rec | undefined) ?? {}).name ?? ""),
    approvedName: S(state, "acceptedName"),
    inspectedDate: "",
    approvedDate: fmtDateHuman(S(state, "acceptedDate")),
  });''')

open(P, "w").write(src)
print("metro-report.ts updated")
import re
sizes = re.findall(r"size: (\d+(?:\.\d+)?)", src)
from collections import Counter
print("size histogram:", Counter(sizes))
print("drawSignOff refs left:", src.count("drawSignOff"))
print("drawApprovalsFooter refs:", src.count("drawApprovalsFooter"))
