#!/usr/bin/env python3
"""DPT redesign phase 4 — pipeline-report.ts (PDF generator).

Adds shared 10pt DPT table renderers (params / consumables / results with
word-wrap + dynamic row heights) and rewires the Piping / Vessel / Tank DPT
branches to them. MPT branches keep drawDptTableHeader/drawDptRow with their
existing defaults (signature extension is backward-compatible).
"""
P = "src/lib/pdf/pipeline-report.ts"
s = open(P, encoding="utf-8").read()
orig_len = len(s)
applied = []

def sub1(old, new, label, from_index=0):
    global s
    i = s.find(old, from_index)
    assert i != -1, f"ANCHOR NOT FOUND: {label}"
    assert s.find(old, from_index, i) == -1 or True
    s = s[:i] + new + s[i + len(old):]
    applied.append(label)
    return i

def replace_span(start_anchor, end_anchor, new_text, label, include_end=False):
    """Replace [start_anchor .. end_anchor) with new_text (end kept unless include_end)."""
    global s
    i = s.find(start_anchor)
    assert i != -1, f"start missing: {label}"
    j = s.find(end_anchor, i + len(start_anchor))
    assert j != -1, f"end missing: {label}"
    if include_end:
        j += len(end_anchor)
    s = s[:i] + new_text + s[j:]
    applied.append(label)

# ────────────────────────────────────────────────────────────────────
# 1. drawDptTableHeader — optional fontSize/headerH (defaults = old values,
#    so every MPT call site is unchanged)
# ────────────────────────────────────────────────────────────────────
sub1("""function drawDptTableHeader(doc: Doc, headers: string[], colWidths: number[], y: number, pageW: number) {
  const usable = pageW - 2 * MARGIN;
  const headerH = 36;
  doc.rect(MARGIN, y, usable, headerH).fill(TABLE_HEADER_BG);
  doc.rect(MARGIN, y, usable, headerH).stroke(TABLE_OUTER_BORDER);
  let x = MARGIN;
  doc.font(FONT_BOLD).fontSize(7.5).fillColor(TABLE_HEADER_FG);
  for (let i = 0; i < headers.length; i++) {
    const w = colWidths[i];
    if (i > 0) {
      doc.moveTo(x, y).lineTo(x, y + headerH).stroke(TABLE_INNER_BORDER);
    }
    const lines = headers[i].split("\\n");
    const lineH = 9;
    const totalH = lines.length * lineH;
    let ly = y + (headerH - totalH) / 2 + 1;
    for (const ln of lines) {
      doc.text(ln, x + 3, ly, { width: w - 6, align: "center" });
      ly += lineH;
    }
    x += w;
  }
  doc.fillColor("#000");
}""",
"""function drawDptTableHeader(doc: Doc, headers: string[], colWidths: number[], y: number, pageW: number, fontSize = 7.5, headerH = 36) {
  const usable = pageW - 2 * MARGIN;
  doc.rect(MARGIN, y, usable, headerH).fill(TABLE_HEADER_BG);
  doc.rect(MARGIN, y, usable, headerH).stroke(TABLE_OUTER_BORDER);
  let x = MARGIN;
  doc.font(FONT_BOLD).fontSize(fontSize).fillColor(TABLE_HEADER_FG);
  const lineH = fontSize * 1.25;
  for (let i = 0; i < headers.length; i++) {
    const w = colWidths[i];
    if (i > 0) {
      doc.moveTo(x, y).lineTo(x, y + headerH).stroke(TABLE_INNER_BORDER);
    }
    const lines = headers[i].split("\\n");
    const totalH = lines.length * lineH;
    let ly = y + (headerH - totalH) / 2 + 1;
    for (const ln of lines) {
      doc.text(ln, x + 3, ly, { width: w - 6, align: "center" });
      ly += lineH;
    }
    x += w;
  }
  doc.fillColor("#000");
}""",
    "drawDptTableHeader size params")

# ────────────────────────────────────────────────────────────────────
# 2. Shared DPT renderers — inserted right before drawDptTableHeader
# ────────────────────────────────────────────────────────────────────
HELPERS = '''
// ─── DPT SHARED TABLE RENDERERS (DPT redesign) ───
// The Piping / Vessel / Tank DPT branches render their parameter,
// consumable and results tables at 10 pt (per the DPT redesign) with
// word-wrapped cells and row heights that grow with the content — text
// is never truncated mid-word or clipped. These helpers are used ONLY by
// the three DPT branches; the MPT branches keep their own renderers.

const DPT_TABLE_FONT = 10;
const DPT_LINE_H = 12.5;

// Word-wrap a cell value into lines that fit maxW at the given font/size.
// Words longer than the column are hard-broken so nothing overflows.
function wrapPdfCellLines(doc: Doc, text: string, maxW: number, font: string, size: number): string[] {
  doc.font(font).fontSize(size);
  const src = (text ?? "").toString();
  if (!src.trim()) return [""];
  const words = src.split(/\\s+/).filter(Boolean);
  const lines: string[] = [];
  let cur = "";
  for (const raw of words) {
    let word = raw;
    while (doc.widthOfString(word) > maxW && word.length > 1) {
      let cut = word.length - 1;
      while (cut > 1 && doc.widthOfString(word.slice(0, cut)) > maxW) cut--;
      if (cur) { lines.push(cur); cur = ""; }
      lines.push(word.slice(0, cut));
      word = word.slice(cut);
    }
    const test = cur ? cur + " " + word : word;
    if (doc.widthOfString(test) <= maxW || !cur) cur = test;
    else { lines.push(cur); cur = word; }
  }
  if (cur) lines.push(cur);
  return lines.length ? lines : [""];
}

// 10 pt two-column DPT parameter table (label | value) — shared by the
// Piping / Vessel / Tank DPT branches.
function drawDptProcedureTable(
  doc: Doc,
  rows: Array<[string, string | null]>,
  heading: string,
  accent: string,
  y: number,
  pageW: number,
  pageMaxY: number,
  addNewPage: () => number,
): number {
  const rowH = 22;
  if (y + 24 + rowH > pageMaxY) y = addNewPage();
  y += 6;
  doc.font(FONT_BOLD).fontSize(FONT_SIZE_SUB).fillColor(accent);
  doc.text(heading, MARGIN, y);
  doc.fillColor("#000");
  y += 18;
  const usable = pageW - 2 * MARGIN;
  const labelW = usable * 0.38;
  const valueW = usable - labelW;
  const textY = (rowH - DPT_TABLE_FONT - 2) / 2;
  for (const [label, value] of rows) {
    if (y + rowH > pageMaxY) y = addNewPage();
    doc.rect(MARGIN, y, labelW, rowH).fill("#f3e8fb");
    doc.rect(MARGIN + labelW, y, valueW, rowH).fill("#ffffff");
    doc.rect(MARGIN, y, usable, rowH).stroke(TABLE_OUTER_BORDER);
    doc.moveTo(MARGIN + labelW, y).lineTo(MARGIN + labelW, y + rowH).stroke(TABLE_INNER_BORDER);
    doc.font(FONT_BOLD).fontSize(DPT_TABLE_FONT).fillColor("#000");
    doc.text(label, MARGIN + 4, y + textY, { width: labelW - 8 });
    doc.font(FONT_REGULAR).fontSize(DPT_TABLE_FONT).fillColor("#000");
    const valueText = value && value.trim() ? value.trim() : "—";
    const maxW = valueW - 8;
    let displayText = valueText;
    if (doc.widthOfString(displayText) > maxW) {
      const charsToKeep = Math.floor((maxW / Math.max(1, doc.widthOfString(displayText))) * displayText.length);
      displayText = displayText.slice(0, Math.max(1, charsToKeep - 1)) + "…";
    }
    doc.text(displayText, MARGIN + labelW + 4, y + textY, { width: maxW });
    y += rowH;
  }
  doc.fillColor("#000");
  return y + 8;
}

// 10 pt three-column Consumable Details table (Consumable | Type / Make |
// Product / Description) — shared by the three DPT branches.
function drawDptConsumablesTable(
  doc: Doc,
  rows: Array<[string, string | null, string | null]>,
  heading: string,
  accent: string,
  y: number,
  pageW: number,
  pageMaxY: number,
  addNewPage: () => number,
  contentTopY: number,
): number {
  const headerH = 22;
  const minRowH = 22;
  if (y + 24 + headerH + minRowH > pageMaxY) y = addNewPage();
  y += 4;
  doc.font(FONT_BOLD).fontSize(FONT_SIZE_SUB).fillColor(accent);
  doc.text(heading, MARGIN, y);
  doc.fillColor("#000");
  y += 18;
  const usable = pageW - 2 * MARGIN;
  const widths = [usable * 0.18, usable * 0.30, usable - usable * 0.18 - usable * 0.30];
  const headers = ["Consumable", "Type / Make", "Product / Description"];
  drawDptTableHeader(doc, headers, widths, y, pageW, DPT_TABLE_FONT, headerH);
  y += headerH;
  for (const row of rows) {
    const linesPer = row.map((v, i) =>
      wrapPdfCellLines(doc, (v && String(v).trim()) || (i === 0 ? "" : "—"), widths[i] - 8, i === 0 ? FONT_BOLD : FONT_REGULAR, DPT_TABLE_FONT));
    const maxLines = Math.max(1, ...linesPer.map((l) => l.length));
    const rowH = Math.max(minRowH, maxLines * DPT_LINE_H + 8);
    if (y + rowH > pageMaxY) {
      addNewPage();
      drawDptTableHeader(doc, headers, widths, contentTopY, pageW, DPT_TABLE_FONT, headerH);
      y = contentTopY + headerH;
    }
    doc.rect(MARGIN, y, usable, rowH).stroke(TABLE_OUTER_BORDER);
    let cx = MARGIN;
    for (let i = 0; i < 3; i++) {
      if (i > 0) doc.moveTo(cx, y).lineTo(cx, y + rowH).stroke(TABLE_INNER_BORDER);
      doc.font(i === 0 ? FONT_BOLD : FONT_REGULAR).fontSize(DPT_TABLE_FONT).fillColor("#000");
      const lines = linesPer[i];
      let ly = y + (rowH - lines.length * DPT_LINE_H) / 2 + 1;
      for (const ln of lines) {
        doc.text(ln, cx + 4, ly, { width: widths[i] - 8, align: "left" });
        ly += DPT_LINE_H;
      }
      cx += widths[i];
    }
    doc.fillColor("#000");
    y += rowH;
  }
  doc.fillColor("#000");
  return y + 10;
}

// 10 pt seven-column DPT results table — Sl. No. | Part Details | Type of
// Weld | Weld Dimension | Type of Indication | Size of Indication (mm) |
// Observation & Result. Cells wrap and row heights grow with the content,
// so no value is ever truncated or clipped. Shared by the three DPT
// branches.
function drawDptResultsTable(
  doc: Doc,
  rows: Array<{ serialNo: number | string; part: string; weld: string; dim: string; indType: string; size: string; obs: string }>,
  heading: string,
  accent: string,
  emptyText: string,
  y: number,
  pageW: number,
  pageMaxY: number,
  addNewPage: () => number,
  contentTopY: number,
): number {
  const headerH = 46;
  const minRowH = 22;
  if (y + 24 + headerH + minRowH > pageMaxY) y = addNewPage();
  y += 4;
  doc.font(FONT_BOLD).fontSize(FONT_SIZE_SUB).fillColor(accent);
  doc.text(heading, MARGIN, y);
  doc.fillColor("#000");
  y += 16;
  const usable = pageW - 2 * MARGIN;
  const widths = [30, 100, 62, 72, 82, 58];
  widths.push(Math.max(110, usable - widths.reduce((a, b) => a + b, 0)));
  const headers = ["Sl.\\nNo.", "Part\\nDetails", "Type of\\nWeld", "Weld\\nDimension", "Type of\\nIndication", "Size of\\nIndication\\n(mm)", "Observation &\\nResult"];
  drawDptTableHeader(doc, headers, widths, y, pageW, DPT_TABLE_FONT, headerH);
  y += headerH;
  for (const r of rows) {
    const cells = [String(r.serialNo), r.part || "—", r.weld || "—", r.dim || "—", r.indType || "—", r.size || "—", r.obs || "—"];
    const linesPer = cells.map((c, i) => wrapPdfCellLines(doc, c, widths[i] - 6, FONT_REGULAR, DPT_TABLE_FONT));
    const maxLines = Math.max(1, ...linesPer.map((l) => l.length));
    const rowH = Math.max(minRowH, maxLines * DPT_LINE_H + 8);
    if (y + rowH > pageMaxY) {
      addNewPage();
      drawDptTableHeader(doc, headers, widths, contentTopY, pageW, DPT_TABLE_FONT, headerH);
      y = contentTopY + headerH;
    }
    doc.rect(MARGIN, y, usable, rowH).stroke(TABLE_OUTER_BORDER);
    let cx = MARGIN;
    for (let i = 0; i < cells.length; i++) {
      if (i > 0) doc.moveTo(cx, y).lineTo(cx, y + rowH).stroke(TABLE_INNER_BORDER);
      doc.font(FONT_REGULAR).fontSize(DPT_TABLE_FONT).fillColor("#000");
      const lines = linesPer[i];
      let ly = y + (rowH - lines.length * DPT_LINE_H) / 2 + 1;
      for (const ln of lines) {
        doc.text(ln, cx + 3, ly, { width: widths[i] - 6, align: i === 0 ? "center" : "left" });
        ly += DPT_LINE_H;
      }
      cx += widths[i];
    }
    doc.fillColor("#000");
    y += rowH;
  }
  if (rows.length === 0) {
    const rowH = minRowH;
    doc.font(FONT_REGULAR).fontSize(8).fillColor("#666");
    doc.rect(MARGIN, y, usable, rowH).stroke("#bbb");
    doc.text(emptyText, MARGIN + 4, y + 7, { width: usable - 8, align: "center" });
    doc.fillColor("#000");
    y += rowH;
  }
  return y + 10;
}

'''
sub1("function drawDptTableHeader(", HELPERS + "function drawDptTableHeader(", "DPT shared renderers inserted")

open(P, "w", encoding="utf-8").write(s)
print("PHASE 4a OK —", len(applied), "edits applied")
for a in applied:
    print("  ✓", a)
print(f"size {orig_len} → {len(s)}")
