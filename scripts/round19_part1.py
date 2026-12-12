#!/usr/bin/env python3
"""Round 19 part 1 — table text = paragraph font (12pt Geist) across all
Piping/Vessel/Tank reports. Shared primitives + DPT family + thickness
tables + front-page grid. No Metro changes (drawPhotoCell untouched)."""
P = "src/lib/pdf/pipeline-report.ts"
s = open(P).read()


def rep(old, new, count=1):
    global s
    n = s.count(old)
    assert n == count, f"expected {count}, found {n}: {old[:90]!r}"
    s = s.replace(old, new)


# ── 1. DPT table constants → body font ──
rep("""const DPT_TABLE_FONT = 10;
const DPT_LINE_H = 12.5;""",
    """// Round 19: table text uses the PARAGRAPH font everywhere — 12pt Geist
// (FONT_SIZE_BODY), never smaller than the description text.
const DPT_TABLE_FONT = FONT_SIZE_BODY;
const DPT_LINE_H = 15;""")

# ── 2. Shared 12pt table primitives (before drawDptProcedureTable) ──
rep("""function drawDptProcedureTable(
  doc: Doc,
  rows: Array<[string, string | null]>,""",
    """// ─── 12pt TABLE PRIMITIVES (round 19) ───
// Every Piping / Vessel / Tank table uses the paragraph font (12pt Geist):
// text WRAPS (never truncates — a truncated value would hide report data),
// rows grow with the wrapped line count, and header rows size themselves
// from the wrapped heading lines.
const TABLE_BODY_FONT = FONT_SIZE_BODY; // 12pt — identical to paragraphs
const TABLE_BODY_LINE_H = 15;           // 1.25 × 12 — body line pitch

function gridHeaderHeight(doc: Doc, headers: string[], widths: number[], fontSz = TABLE_BODY_FONT): number {
  let maxLines = 1;
  for (let i = 0; i < headers.length; i++) {
    const lines = headers[i].split("\\n").flatMap((seg) =>
      wrapPdfCellLines(doc, seg, Math.max(14, widths[i] - 6), FONT_BOLD, fontSz));
    if (lines.length > maxLines) maxLines = lines.length;
  }
  return Math.max(26, maxLines * fontSz * 1.25 + 10);
}

function gridRowMetrics(
  doc: Doc,
  cells: string[],
  widths: number[],
  boldCols: number[],
  fontSz = TABLE_BODY_FONT,
  minRowH = 26,
) {
  const lineH = Math.max(12.5, fontSz * 1.25);
  const linesPer = cells.map((c, i) =>
    wrapPdfCellLines(doc, (c && String(c).trim()) || "—", Math.max(14, widths[i] - 6), boldCols.includes(i) ? FONT_BOLD : FONT_REGULAR, fontSz));
  const rowH = Math.max(minRowH, Math.max(1, ...linesPer.map((l) => l.length)) * lineH + 8);
  return { linesPer, rowH, lineH };
}

function drawGridRow(
  doc: Doc,
  linesPer: string[][],
  widths: number[],
  y: number,
  rowH: number,
  lineH: number,
  aligns: Array<"left" | "center">,
  boldCols: number[],
  fontSz = TABLE_BODY_FONT,
) {
  const usable = widths.reduce((a, b) => a + b, 0);
  doc.rect(MARGIN, y, usable, rowH).stroke(TABLE_OUTER_BORDER);
  let cx = MARGIN;
  for (let i = 0; i < linesPer.length; i++) {
    if (i > 0) doc.moveTo(cx, y).lineTo(cx, y + rowH).stroke(TABLE_INNER_BORDER);
    doc.font(boldCols.includes(i) ? FONT_BOLD : FONT_REGULAR).fontSize(fontSz).fillColor("#000");
    const lines = linesPer[i];
    let ly = y + (rowH - lines.length * lineH) / 2 + 1;
    for (const ln of lines) {
      doc.text(ln, cx + 4, ly, { width: Math.max(14, widths[i] - 6), align: aligns[i] ?? "left" });
      ly += lineH;
    }
    cx += widths[i];
  }
  doc.fillColor("#000");
}

function kvRowMetrics(
  doc: Doc,
  label: string,
  value: string,
  labelW: number,
  valueW: number,
  fontSz = TABLE_BODY_FONT,
) {
  const lineH = Math.max(12.5, fontSz * 1.3);
  const labelLines = wrapPdfCellLines(doc, label, Math.max(14, labelW - 8), FONT_BOLD, fontSz);
  const valueLines = wrapPdfCellLines(doc, (value && value.trim()) || "—", Math.max(14, valueW - 8), FONT_REGULAR, fontSz);
  const rowH = Math.max(22, Math.max(labelLines.length, valueLines.length) * lineH + 8);
  return { labelLines, valueLines, rowH, lineH };
}

function drawKvRow(
  doc: Doc,
  y: number,
  labelW: number,
  valueW: number,
  m: ReturnType<typeof kvRowMetrics>,
  fill = DPT_LABEL_BG,
  fontSz = TABLE_BODY_FONT,
) {
  const usable = labelW + valueW;
  doc.rect(MARGIN, y, labelW, m.rowH).fill(fill);
  doc.rect(MARGIN + labelW, y, valueW, m.rowH).fill("#ffffff");
  doc.rect(MARGIN, y, usable, m.rowH).stroke(TABLE_OUTER_BORDER);
  doc.moveTo(MARGIN + labelW, y).lineTo(MARGIN + labelW, y + m.rowH).stroke(TABLE_INNER_BORDER);
  doc.font(FONT_BOLD).fontSize(fontSz).fillColor("#000");
  let ly = y + (m.rowH - m.labelLines.length * m.lineH) / 2 + 1;
  for (const ln of m.labelLines) {
    doc.text(ln, MARGIN + 4, ly, { width: Math.max(14, labelW - 8) });
    ly += m.lineH;
  }
  doc.font(FONT_REGULAR).fontSize(fontSz).fillColor("#000");
  let vy = y + (m.rowH - m.valueLines.length * m.lineH) / 2 + 1;
  for (const ln of m.valueLines) {
    doc.text(ln, MARGIN + labelW + 4, vy, { width: Math.max(14, valueW - 8) });
    vy += m.lineH;
  }
  doc.fillColor("#000");
}

function drawDptProcedureTable(
  doc: Doc,
  rows: Array<[string, string | null]>,""")

# ── 3. drawDptProcedureTable: the wrap path becomes the ONLY path ──
rep("""  if (opts?.fontSize) {
    // Body-size mode: labels AND values wrap (never truncate — a truncated
    // value would hide report data) and rows grow with the wrapped line
    // count, so the larger font keeps the same column widths without
    // clipping. Bold labels stay bold, regular values stay regular.
    const fontSz = opts.fontSize;""",
    """  {
    // Labels AND values wrap (never truncate — a truncated value would
    // hide report data) and rows grow with the wrapped line count, so the
    // paragraph-size font keeps the same column widths without clipping.
    // Bold labels stay bold, regular values stay regular.
    const fontSz = opts?.fontSize ?? DPT_TABLE_FONT;""")

rep("""  const textY = (rowH - DPT_TABLE_FONT - 2) / 2;
  for (const [label, value] of rows) {
    if (y + rowH > pageMaxY) y = addNewPage();
    doc.rect(MARGIN, y, labelW, rowH).fill(DPT_LABEL_BG);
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
}""",
    """}""")

# ── 4. drawDptResultsTable empty-note: 12pt too ──
rep("""    doc.font(FONT_REGULAR).fontSize(opts?.fontSize ? fontSz : 8).fillColor("#666");""",
    """    doc.font(FONT_REGULAR).fontSize(fontSz).fillColor("#666");""")

# ── 5. drawDptRow (Piping MPT results): wrap + grow, returns height ──
rep("""function drawDptRow(
  doc: Doc,
  obs: { serialNo: number; description: string | null; weldType: string | null; noOfJoints?: string | null; indicationSize?: string | null; result: string; remarks: string | null; customColumnValues: string | null },
  headers: string[],
  colWidths: number[],
  y: number,
  customCols: Array<{ id: string; name: string; unit: string }>,
) {
  const rowH = 28;
  const usable = doc.page.width - 2 * MARGIN;""",
    """function dptRowCells(
  obs: { serialNo: number; description: string | null; weldType: string | null; noOfJoints?: string | null; indicationSize?: string | null; result: string; remarks: string | null; customColumnValues: string | null },
  headers: string[],
  customCols: Array<{ id: string; name: string; unit: string }>,
): string[] {
  const resultIdx = 5;
  const cells: string[] = [];
  for (let i = 0; i < headers.length; i++) {
    if (i === 0) cells.push(String(obs.serialNo));
    else if (i === 1) cells.push(obs.description ?? "—");
    else if (i === 2) cells.push(obs.weldType ?? "—");
    else if (i === 3) cells.push(pdfDigitsOnly(String(obs.noOfJoints ?? "")) || "—");
    else if (i === 4) cells.push(stripMmSuffix(String(obs.indicationSize ?? "")) || "—");
    else if (i === resultIdx) cells.push(obs.result);
    else if (i === headers.length - 1) cells.push(obs.remarks ?? "—");
    else {
      const colIdx = i - 6;
      let v = "—";
      if (colIdx >= 0 && colIdx < customCols.length) {
        try {
          const vals = JSON.parse(obs.customColumnValues || "{}");
          v = vals[customCols[colIdx].id] ?? "—";
        } catch { v = "—"; }
      }
      cells.push(String(v));
    }
  }
  return cells;
}

// Height of one results row at the paragraph font (pre-computed so the
// caller can page-break BEFORE drawing — rows never cross the footer).
function dptRowHeight(
  doc: Doc,
  obs: { serialNo: number; description: string | null; weldType: string | null; noOfJoints?: string | null; indicationSize?: string | null; result: string; remarks: string | null; customColumnValues: string | null },
  headers: string[],
  colWidths: number[],
  customCols: Array<{ id: string; name: string; unit: string }>,
): number {
  const cells = dptRowCells(obs, headers, customCols);
  return gridRowMetrics(doc, cells, colWidths, [5], TABLE_BODY_FONT, 28).rowH;
}

function drawDptRow(
  doc: Doc,
  obs: { serialNo: number; description: string | null; weldType: string | null; noOfJoints?: string | null; indicationSize?: string | null; result: string; remarks: string | null; customColumnValues: string | null },
  headers: string[],
  colWidths: number[],
  y: number,
  customCols: Array<{ id: string; name: string; unit: string }>,
): number {
  const resultIdx = 5;
  const cells = dptRowCells(obs, headers, customCols);
  const boldCols = [resultIdx];
  const { linesPer, rowH, lineH } = gridRowMetrics(doc, cells, colWidths, boldCols, TABLE_BODY_FONT, 28);
  const usable = doc.page.width - 2 * MARGIN;""")

rep("""  // The Result column is at index 5 (after Sl.No, Description, WeldType,
  // No. of Joints, IndicationSize).
  const resultIdx = 5;
  const systemColCount = 6; // Sl.No, Description, WeldType, No. of Joints, IndicationSize, Result

  // First pass: fill the Result cell background
  for (let i = 0; i < headers.length; i++) {
    if (i === resultIdx) {
      const w = colWidths[i];
      if (obs.result === "Reject") {
        doc.rect(x, y, w, rowH).fill(DPT_RESULT_REJECT_BG);
      } else {
        doc.rect(x, y, w, rowH).fill(DPT_RESULT_ACCEPT_BG);
      }
    }
    x += colWidths[i];
  }

  // Second pass: draw text and internal column separators
  x = MARGIN;
  for (let i = 0; i < headers.length; i++) {
    const w = colWidths[i];
    let text = "";
    let isResult = false;
    if (i === 0) text = String(obs.serialNo);
    else if (i === 1) text = obs.description ?? "—";
    else if (i === 2) text = obs.weldType ?? "—";
    else if (i === 3) text = pdfDigitsOnly(String(obs.noOfJoints ?? "")) || "—";
    else if (i === 4) text = stripMmSuffix(String(obs.indicationSize ?? "")) || "—";
    else if (i === resultIdx) {
      text = obs.result;
      isResult = true;
    } else if (i === headers.length - 1) {
      text = obs.remarks ?? "—";
    } else {
      // Custom column
      const colIdx = i - systemColCount;
      if (colIdx >= 0 && colIdx < customCols.length) {
        try {
          const vals = JSON.parse(obs.customColumnValues || "{}");
          text = vals[customCols[colIdx].id] ?? "—";
        } catch { text = "—"; }
      }
    }

    // Internal column separator
    if (i > 0) {
      doc.moveTo(x, y).lineTo(x, y + rowH).stroke(TABLE_INNER_BORDER);
    }

    // Set text colour for the result cell, black for everything else
    if (isResult) {
      doc.fillColor(obs.result === "Reject" ? DPT_RESULT_REJECT_FG : DPT_RESULT_ACCEPT_FG);
      doc.font(FONT_BOLD).fontSize(10);
    } else {
      doc.fillColor("#000");
      doc.font(FONT_REGULAR).fontSize(10);
    }

    const maxW = w - 2 * cellPad;
    const wrapped = doc.widthOfString(text) > maxW
      ? text.slice(0, Math.floor((maxW / Math.max(1, doc.widthOfString(text))) * text.length)) + "…"
      : text;
    doc.text(wrapped, x + cellPad, y + (rowH - 10) / 2, {
      width: maxW, align: i === 0 || i === resultIdx ? "center" : "left",
    });
    x += w;
  }

  // Re-stroke the outer border on top of the result-cell fill so it's crisp
  doc.rect(MARGIN, y, usable, rowH).stroke(TABLE_OUTER_BORDER);
  doc.fillColor("#000");
}""",
    """  // First pass: fill the Result cell background
  let fx = MARGIN;
  for (let i = 0; i < headers.length; i++) {
    if (i === resultIdx) {
      const w = colWidths[i];
      doc.rect(fx, y, w, rowH).fill(obs.result === "Reject" ? DPT_RESULT_REJECT_BG : DPT_RESULT_ACCEPT_BG);
    }
    fx += colWidths[i];
  }

  // Second pass: draw wrapped text (never truncated) and column separators.
  const aligns: Array<"left" | "center"> = headers.map((_, i) => (i === 0 || i === resultIdx ? "center" : "left"));
  drawGridRow(doc, linesPer, colWidths, y, rowH, lineH, aligns, boldCols);
  return rowH;
}""")

# ── 6. PMPT results loop: pre-computed heights ──
rep("""      for (const obs of mptObs) {
        if (y + rowH > pageMaxY) {
          addNewPage();
          drawDptTableHeader(doc, colHeaders, colWidths, contentTopY, pageW, DPT_TABLE_FONT);
          y = contentTopY + headerH;
        }
        drawDptRow(doc, obs, colHeaders, colWidths, y, mptCustomCols);
        y += rowH;
      }""",
    """      for (const obs of mptObs) {
        const rh = dptRowHeight(doc, obs, colHeaders, colWidths, mptCustomCols);
        if (y + rh > pageMaxY) {
          addNewPage();
          drawDptTableHeader(doc, colHeaders, colWidths, contentTopY, pageW, DPT_TABLE_FONT, realHeaderH);
          y = contentTopY + realHeaderH;
        }
        drawDptRow(doc, obs, colHeaders, colWidths, y, mptCustomCols);
        y += rh;
      }""")

rep("""      const headerH = 36;
      const rowH = 28;
      const slColW = 40;""",
    """      // headerH (estimate for the fit checks) — the REAL header height is
      // computed from the wrapped 12pt headings right before drawing.
      const headerH = 48;
      const rowH = 28;
      const slColW = 40;""")

rep("""      if (y + headerH + rowH > pageMaxY) { y = addNewPage(); }
      drawDptTableHeader(doc, colHeaders, colWidths, y, pageW, DPT_TABLE_FONT);
      y += headerH;""",
    """      if (y + headerH + rowH > pageMaxY) { y = addNewPage(); }
      const realHeaderH = gridHeaderHeight(doc, colHeaders, colWidths);
      drawDptTableHeader(doc, colHeaders, colWidths, y, pageW, DPT_TABLE_FONT, realHeaderH);
      y += realHeaderH;""")

# ── 7. drawTableHeader (Piping thickness): 12pt + computed height ──
rep("""function drawTableHeader(doc: Doc, columns: Column[], colWidths: number[], y: number, pageW: number) {
  const usable = pageW - 2 * MARGIN;
  const headerH = 36;""",
    """function drawTableHeader(doc: Doc, columns: Column[], colWidths: number[], y: number, pageW: number) {
  const usable = pageW - 2 * MARGIN;
  // Header height grows with the wrapped 12pt heading lines.
  const headerH = gridHeaderHeight(
    doc,
    columns.map((c) => (c.vertical ? c.header.split("\\n").join(" ") : c.header)),
    colWidths,
  );""")

rep("""    } else {
      const lines = c.header.split("\\n");
      // Vertically centre multi-line headings inside the header row
      const lineH = 10.5;
      const totalH = lines.length * lineH;
      let ly = y + (headerH - totalH) / 2 + 1;
      for (const ln of lines) {
        doc.text(ln, x + 3, ly, { width: w - 6, align: "center" });
        ly += lineH;
      }
    }
    x += w;
  }
  doc.fillColor("#000");
}""",
    """    } else {
      // Wrap each heading segment at the paragraph font and centre the
      // block vertically inside the (grown) header row.
      const lines = c.header.split("\\n").flatMap((seg) => wrapPdfCellLines(doc, seg, Math.max(14, w - 6), FONT_BOLD, TABLE_BODY_FONT));
      doc.font(FONT_BOLD).fontSize(TABLE_BODY_FONT).fillColor(TABLE_HEADER_FG);
      const totalH = lines.length * TABLE_BODY_LINE_H;
      let ly = y + (headerH - totalH) / 2 + 1;
      for (const ln of lines) {
        doc.text(ln, x + 3, ly, { width: Math.max(14, w - 6), align: "center" });
        ly += TABLE_BODY_LINE_H;
      }
    }
    x += w;
  }
  doc.fillColor("#000");
}""")

# ── 8. drawMeasurementRow (Piping thickness rows): wrap + grow ──
rep("""function drawMeasurementRow(
  doc: Doc,
  m: ThicknessMeasurement,
  columns: Column[],
  colWidths: number[],
  y: number,
  rowH: number,
  _report: any,
  _customCols: any[],
) {
  // Row height comes from the caller (rowH2: 22 portrait / 28 landscape) so
  // the drawn cell EXACTLY matches the advanced Y — the old fixed 28pt cell
  // advanced by 22pt in portrait overlapped neighbouring row borders. The
  // vertical centring below keeps 10pt text comfortably inside either height.
  void _report;
  const usable = doc.page.width - 2 * MARGIN;""",
    """function measurementCells(m: ThicknessMeasurement, columns: Column[]): string[] {
  const out: string[] = [];
  for (const c of columns) {
    let text = "";
    switch (c.key) {
      case "diaInch":   text = m.pipeSizeInch; break;
      case "schedule":  text = m.pipeSchedule; break;
      case "nominal":   text = m.nominalThicknessMm !== null ? m.nominalThicknessMm.toFixed(2) : "—"; break;
      case "component": text = m.componentTypeCode; break;
      case "pointNo":   text = m.pointNo; break;
      case "north":     text = fmtMeasurement(m.northMm, m.northStatus); break;
      case "east":      text = fmtMeasurement(m.eastMm, m.eastStatus); break;
      case "south":     text = fmtMeasurement(m.southMm, m.southStatus); break;
      case "west":      text = fmtMeasurement(m.westMm, m.westStatus); break;
      case "obsMin":    text = m.observedMinimumMm !== null ? m.observedMinimumMm.toFixed(2) : "—"; break;
      case "findings":  text = m.findingsComments ?? ""; break;
      default:
        if (c.key.startsWith("custom_")) {
          const colId = c.key.replace("custom_", "");
          text = getCustomColumnValue(m, colId);
        }
        break;
    }
    out.push(text);
  }
  return out;
}

function measurementRowHeight(doc: Doc, m: ThicknessMeasurement, columns: Column[], colWidths: number[]): number {
  return gridRowMetrics(doc, measurementCells(m, columns), colWidths, [], TABLE_BODY_FONT, 26).rowH;
}

function drawMeasurementRow(
  doc: Doc,
  m: ThicknessMeasurement,
  columns: Column[],
  colWidths: number[],
  y: number,
  rowH: number,
  _report: any,
  _customCols: any[],
) {
  void _report;
  const usable = doc.page.width - 2 * MARGIN;""")

rep("""  // Outer border around the row
  doc.rect(MARGIN, y, usable, rowH).stroke(TABLE_OUTER_BORDER);
  let x = MARGIN;
  const cellPad = 4;
  doc.font(FONT_REGULAR).fontSize(10).fillColor("#000");

  for (let i = 0; i < columns.length; i++) {
    const c = columns[i];
    const w = colWidths[i];
    let text = "";
    switch (c.key) {
      case "diaInch":   text = m.pipeSizeInch; break;
      case "schedule":  text = m.pipeSchedule; break;
      case "nominal":   text = m.nominalThicknessMm !== null ? m.nominalThicknessMm.toFixed(2) : "—"; break;
      case "component": text = m.componentTypeCode; break;
      case "pointNo":   text = m.pointNo; break;
      case "north":     text = fmtMeasurement(m.northMm, m.northStatus); break;
      case "east":      text = fmtMeasurement(m.eastMm, m.eastStatus); break;
      case "south":     text = fmtMeasurement(m.southMm, m.southStatus); break;
      case "west":      text = fmtMeasurement(m.westMm, m.westStatus); break;
      case "obsMin":    text = m.observedMinimumMm !== null ? m.observedMinimumMm.toFixed(2) : "—"; break;
      case "findings":  text = m.findingsComments ?? ""; break;
      default:
        if (c.key.startsWith("custom_")) {
          const colId = c.key.replace("custom_", "");
          text = getCustomColumnValue(m, colId);
        }
        break;
    }
    // Internal column separator (skip for the first column — its left edge
    // is the table's outer border, already drawn above).
    if (i > 0) {
      doc.moveTo(x, y).lineTo(x, y + rowH).stroke(TABLE_INNER_BORDER);
    }
    // Truncate with ellipsis if too long
    const maxW = w - 2 * cellPad;
    const wrapped = doc.widthOfString(text) > maxW
      ? text.slice(0, Math.floor((maxW / Math.max(1, doc.widthOfString(text))) * text.length)) + "…"
      : text;
    // Vertically centre the text inside the cell (row height 28pt, text ~10pt tall)
    doc.text(wrapped, x + cellPad, y + (rowH - 10) / 2, {
      width: maxW, align: c.key === "findings" ? "left" : "center",
    });
    x += w;
  }
  doc.fillColor("#000");
}""",
    """  // Wrapped cells at the paragraph font — never truncated.
  const cells = measurementCells(m, columns);
  const { linesPer, rowH: h, lineH } = gridRowMetrics(doc, cells, colWidths, [], TABLE_BODY_FONT, 26);
  const aligns: Array<"left" | "center"> = columns.map((c) => (c.key === "findings" ? "left" : "center"));
  drawGridRow(doc, linesPer, colWidths, y, h, lineH, aligns, []);
}""")

# ── 9. Thickness loop: use the real row height ──
rep("""      } else {
        for (const m of tableMeasurements) {
          if (y + rowH2 > pageMaxY) {
            addNewPage();
            // Re-emit the numbered heading + table header on the new page
            // so the reader knows which table the continuation belongs to.
            doc.font(FONT_BOLD).fontSize(FONT_SIZE_SUB).fillColor("#1f2937");
            // Anchor the repeated heading INSIDE the content area (below the
            // compact repeated page header), never at the page top margin —
            // drawing at MARGIN overlapped the header band, and anchoring the
            // column header at MARGIN+16 while rows started at
            // contentTopY+16+headerH left a stray gap.
            doc.text(`${tableNumberedHeading} (continued)`, MARGIN, contentTopY, { width: pageW - 2 * MARGIN, align: "left" });
            doc.fillColor("#000");
            drawTableHeader(doc, allCols, colWidths, contentTopY + 16, pageW);
            y = contentTopY + 16 + tableHeaderH;
          }
          drawMeasurementRow(doc, m, allCols, colWidths, y, rowH2, report, customCols);
          y += rowH2;
        }
      }""",
    """      } else {
        for (const m of tableMeasurements) {
          const rh = measurementRowHeight(doc, m, allCols, colWidths);
          if (y + rh > pageMaxY) {
            addNewPage();
            // Re-emit the numbered heading + table header on the new page
            // so the reader knows which table the continuation belongs to.
            doc.font(FONT_BOLD).fontSize(FONT_SIZE_SUB).fillColor("#1f2937");
            // Anchor the repeated heading INSIDE the content area (below the
            // compact repeated page header), never at the page top margin.
            doc.text(`${tableNumberedHeading} (continued)`, MARGIN, contentTopY, { width: pageW - 2 * MARGIN, align: "left" });
            doc.fillColor("#000");
            drawTableHeader(doc, allCols, colWidths, contentTopY + 16, pageW);
            y = contentTopY + 16 + tableHeaderH;
          }
          drawMeasurementRow(doc, m, allCols, colWidths, y, rh, report, customCols);
          y += rh;
        }
      }""")

# thickness row estimate + empty note font
rep("""  const tableHeaderH = 36;
  const rowH2 = orientation === "landscape" ? 28 : 22;""",
    """  const tableHeaderH = 48;  // 12pt header estimate for page-break checks
  const rowH2 = orientation === "landscape" ? 34 : 28;""")

rep("""        // Render a single merged cell with the empty message.
        doc.rect(MARGIN, y, pageW - 2 * MARGIN, rowH2).stroke(TABLE_OUTER_BORDER);
        doc.font(FONT_REGULAR).fontSize(8).fillColor("#6b7280");""",
    """        // Render a single merged cell with the empty message.
        doc.rect(MARGIN, y, pageW - 2 * MARGIN, rowH2).stroke(TABLE_OUTER_BORDER);
        doc.font(FONT_REGULAR).fontSize(TABLE_BODY_FONT).fillColor("#6b7280");""")

# ── 10. Front-page info grid: 12pt for ALL pipeline families ──
rep("""  // 10 pt for EVERY label and value in the front-page information table
  // — except VESSEL_DPT, where the front-page table text matches the
  // body font (FONT_SIZE_BODY) so table text and paragraphs look alike.
  const fontSizeInfo = reportType === "VESSEL_DPT" ? FONT_SIZE_BODY : 10;""",
    """  // Round 19: the front-page information table uses the PARAGRAPH font
  // (12pt Geist) for EVERY Piping / Vessel / Tank report family — table
  // text and paragraph text look exactly alike.
  const fontSizeInfo = FONT_SIZE_BODY;""")

open(P, "w").write(s)
print("round19 part 1 applied")
