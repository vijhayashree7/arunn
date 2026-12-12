#!/usr/bin/env python3
"""Round 18 — Vessel DPT only: table text matches the paragraph font
(Geist 12pt = FONT_SIZE_BODY). Piping / Tank DPT and all other report
types keep the existing 10pt table font."""
P = "src/lib/pdf/pipeline-report.ts"
s = open(P).read()


def rep(old, new, count=1):
    global s
    n = s.count(old)
    assert n == count, f"expected {count}, found {n}: {old[:90]!r}"
    s = s.replace(old, new)


# ── 1. drawDptProcedureTable: opt-in body-size mode with WRAPPING ──
rep('''function drawDptProcedureTable(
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
  const textY = (rowH - DPT_TABLE_FONT - 2) / 2;''',
    '''function drawDptProcedureTable(
  doc: Doc,
  rows: Array<[string, string | null]>,
  heading: string,
  accent: string,
  y: number,
  pageW: number,
  pageMaxY: number,
  addNewPage: () => number,
  // VESSEL_DPT passes { fontSize: FONT_SIZE_BODY } so the table text
  // matches the paragraph/description font exactly (same family, same
  // size). Without the option every other report keeps the existing
  // DPT_TABLE_FONT rendering unchanged.
  opts?: { fontSize?: number },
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
  if (opts?.fontSize) {
    // Body-size mode: labels AND values wrap (never truncate — a truncated
    // value would hide report data) and rows grow with the wrapped line
    // count, so the larger font keeps the same column widths without
    // clipping. Bold labels stay bold, regular values stay regular.
    const fontSz = opts.fontSize;
    const lineH = Math.max(DPT_LINE_H, fontSz * 1.3);
    for (const [label, value] of rows) {
      const labelLines = wrapPdfCellLines(doc, label, labelW - 8, FONT_BOLD, fontSz);
      const valueText = value && value.trim() ? value.trim() : "—";
      const valueLines = wrapPdfCellLines(doc, valueText, valueW - 8, FONT_REGULAR, fontSz);
      const maxLines = Math.max(1, labelLines.length, valueLines.length);
      const rH = Math.max(22, maxLines * lineH + 8);
      if (y + rH > pageMaxY) y = addNewPage();
      doc.rect(MARGIN, y, labelW, rH).fill(DPT_LABEL_BG);
      doc.rect(MARGIN + labelW, y, valueW, rH).fill("#ffffff");
      doc.rect(MARGIN, y, usable, rH).stroke(TABLE_OUTER_BORDER);
      doc.moveTo(MARGIN + labelW, y).lineTo(MARGIN + labelW, y + rH).stroke(TABLE_INNER_BORDER);
      doc.font(FONT_BOLD).fontSize(fontSz).fillColor("#000");
      let ly = y + (rH - labelLines.length * lineH) / 2 + 1;
      for (const ln of labelLines) {
        doc.text(ln, MARGIN + 4, ly, { width: labelW - 8 });
        ly += lineH;
      }
      doc.font(FONT_REGULAR).fontSize(fontSz).fillColor("#000");
      let vy = y + (rH - valueLines.length * lineH) / 2 + 1;
      for (const ln of valueLines) {
        doc.text(ln, MARGIN + labelW + 4, vy, { width: valueW - 8 });
        vy += lineH;
      }
      y += rH;
    }
    doc.fillColor("#000");
    return y + 8;
  }
  const textY = (rowH - DPT_TABLE_FONT - 2) / 2;''')

# ── 2. drawDptConsumablesTable: parametrized font size ──
rep('''  addNewPage: () => number,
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
}''',
    '''  addNewPage: () => number,
  contentTopY: number,
  opts?: { fontSize?: number },
): number {
  // fontSz/lineH fall back to the exact 10pt/12.5pt values the shared
  // branches have always used, so the default path is pixel-identical.
  const fontSz = opts?.fontSize ?? DPT_TABLE_FONT;
  const lineH = Math.max(DPT_LINE_H, fontSz * 1.25);
  const headerH = Math.max(22, fontSz * 1.25 + 9);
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
  drawDptTableHeader(doc, headers, widths, y, pageW, fontSz, headerH);
  y += headerH;
  for (const row of rows) {
    const linesPer = row.map((v, i) =>
      wrapPdfCellLines(doc, (v && String(v).trim()) || (i === 0 ? "" : "—"), widths[i] - 8, i === 0 ? FONT_BOLD : FONT_REGULAR, fontSz));
    const maxLines = Math.max(1, ...linesPer.map((l) => l.length));
    const rowH = Math.max(minRowH, maxLines * lineH + 8);
    if (y + rowH > pageMaxY) {
      addNewPage();
      drawDptTableHeader(doc, headers, widths, contentTopY, pageW, fontSz, headerH);
      y = contentTopY + headerH;
    }
    doc.rect(MARGIN, y, usable, rowH).stroke(TABLE_OUTER_BORDER);
    let cx = MARGIN;
    for (let i = 0; i < 3; i++) {
      if (i > 0) doc.moveTo(cx, y).lineTo(cx, y + rowH).stroke(TABLE_INNER_BORDER);
      doc.font(i === 0 ? FONT_BOLD : FONT_REGULAR).fontSize(fontSz).fillColor("#000");
      const lines = linesPer[i];
      let ly = y + (rowH - lines.length * lineH) / 2 + 1;
      for (const ln of lines) {
        doc.text(ln, cx + 4, ly, { width: widths[i] - 8, align: "left" });
        ly += lineH;
      }
      cx += widths[i];
    }
    doc.fillColor("#000");
    y += rowH;
  }
  doc.fillColor("#000");
  return y + 10;
}''')

# ── 3. drawDptResultsTable: parametrized font size ──
rep('''  addNewPage: () => number,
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
  const widths = [30, 96, 58, 64, 46, 74, 58];
  widths.push(Math.max(104, usable - widths.reduce((a, b) => a + b, 0)));
  const headers = ["Sl.\\nNo.", "Part\\nDetails", "Type of\\nWeld", "Weld\\nDimension\\n(mm)", "No. of\\nJoints", "Type of\\nIndication", "Size of\\nIndication\\n(mm)", "Observation &\\nResult"];
  drawDptTableHeader(doc, headers, widths, y, pageW, DPT_TABLE_FONT, headerH);
  y += headerH;
  for (const r of rows) {
    const cells = [String(r.serialNo), r.part || "—", r.weld || "—", r.dim || "—", r.joints || "—", r.indType || "—", r.size || "—", r.obs || "—"];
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
    doc.font(FONT_REGULAR).fontSize(8).fillColor("#666");''',
    '''  addNewPage: () => number,
  contentTopY: number,
  opts?: { fontSize?: number },
): number {
  // fontSz/lineH fall back to the exact 10pt/12.5pt values the shared
  // branches have always used; the 3-line column headers set the header
  // height (46pt at 10pt — identical to before).
  const fontSz = opts?.fontSize ?? DPT_TABLE_FONT;
  const lineH = Math.max(DPT_LINE_H, fontSz * 1.25);
  const headerH = Math.max(46, 3 * fontSz * 1.25 + 8);
  const minRowH = 22;
  if (y + 24 + headerH + minRowH > pageMaxY) y = addNewPage();
  y += 4;
  doc.font(FONT_BOLD).fontSize(FONT_SIZE_SUB).fillColor(accent);
  doc.text(heading, MARGIN, y);
  doc.fillColor("#000");
  y += 16;
  const usable = pageW - 2 * MARGIN;
  const widths = [30, 96, 58, 64, 46, 74, 58];
  widths.push(Math.max(104, usable - widths.reduce((a, b) => a + b, 0)));
  const headers = ["Sl.\\nNo.", "Part\\nDetails", "Type of\\nWeld", "Weld\\nDimension\\n(mm)", "No. of\\nJoints", "Type of\\nIndication", "Size of\\nIndication\\n(mm)", "Observation &\\nResult"];
  drawDptTableHeader(doc, headers, widths, y, pageW, fontSz, headerH);
  y += headerH;
  for (const r of rows) {
    const cells = [String(r.serialNo), r.part || "—", r.weld || "—", r.dim || "—", r.joints || "—", r.indType || "—", r.size || "—", r.obs || "—"];
    const linesPer = cells.map((c, i) => wrapPdfCellLines(doc, c, widths[i] - 6, FONT_REGULAR, fontSz));
    const maxLines = Math.max(1, ...linesPer.map((l) => l.length));
    const rowH = Math.max(minRowH, maxLines * lineH + 8);
    if (y + rowH > pageMaxY) {
      addNewPage();
      drawDptTableHeader(doc, headers, widths, contentTopY, pageW, fontSz, headerH);
      y = contentTopY + headerH;
    }
    doc.rect(MARGIN, y, usable, rowH).stroke(TABLE_OUTER_BORDER);
    let cx = MARGIN;
    for (let i = 0; i < cells.length; i++) {
      if (i > 0) doc.moveTo(cx, y).lineTo(cx, y + rowH).stroke(TABLE_INNER_BORDER);
      doc.font(FONT_REGULAR).fontSize(fontSz).fillColor("#000");
      const lines = linesPer[i];
      let ly = y + (rowH - lines.length * lineH) / 2 + 1;
      for (const ln of lines) {
        doc.text(ln, cx + 3, ly, { width: widths[i] - 6, align: i === 0 ? "center" : "left" });
        ly += lineH;
      }
      cx += widths[i];
    }
    doc.fillColor("#000");
    y += rowH;
  }
  if (rows.length === 0) {
    const rowH = minRowH;
    doc.font(FONT_REGULAR).fontSize(opts?.fontSize ? fontSz : 8).fillColor("#666");''')

# ── 4. VESSEL_DPT call sites pass FONT_SIZE_BODY (12pt = paragraph font) ──
rep('''y = drawDptProcedureTable(doc, procedureRows, `${vdptBranch.sub("Dye Penetrant Testing Parameters")} Dye Penetrant Testing Parameters`, DPT_ACCENT, y, pageW, pageMaxY, addNewPage);      y += 8;''',
    '''y = drawDptProcedureTable(doc, procedureRows, `${vdptBranch.sub("Dye Penetrant Testing Parameters")} Dye Penetrant Testing Parameters`, DPT_ACCENT, y, pageW, pageMaxY, addNewPage, { fontSize: FONT_SIZE_BODY });      y += 8;''')
rep('''y = drawDptConsumablesTable(doc, consumableRows, `${vdptBranch.sub("Consumable Details")} Consumable Details`, DPT_ACCENT, y, pageW, pageMaxY, addNewPage, contentTopY);      y += 10;''',
    '''y = drawDptConsumablesTable(doc, consumableRows, `${vdptBranch.sub("Consumable Details")} Consumable Details`, DPT_ACCENT, y, pageW, pageMaxY, addNewPage, contentTopY, { fontSize: FONT_SIZE_BODY });      y += 10;''')
rep('''`${vdptBranch.sub("Dye Penetrant Testing Details")} Dye Penetrant Testing Details`,
      DPT_ACCENT,
      "No DPT details recorded.",
      y, pageW, pageMaxY, addNewPage, contentTopY,
    );''',
    '''`${vdptBranch.sub("Dye Penetrant Testing Details")} Dye Penetrant Testing Details`,
      DPT_ACCENT,
      "No DPT details recorded.",
      y, pageW, pageMaxY, addNewPage, contentTopY, { fontSize: FONT_SIZE_BODY },
    );''')

# ── 5. First-page details table: same body font for Vessel DPT ──
rep('''  // 10 pt for EVERY label and value in the front-page information table
  const fontSizeInfo = 10;''',
    '''  // 10 pt for EVERY label and value in the front-page information table
  // — except VESSEL_DPT, where the front-page table text matches the
  // body font (FONT_SIZE_BODY) so table text and paragraphs look alike.
  const fontSizeInfo = reportType === "VESSEL_DPT" ? FONT_SIZE_BODY : 10;''')

open(P, "w").write(s)
print("round-18 patch applied")
