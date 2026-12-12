# ECT PDF patch — T4 (plugged label white inside swatches + register colour source of truth),
# T5 (identification prints only filled rows), T6 (purpose = two rich-text blocks),
# T8 (summary quantity string), T11 (header cells centred + grow), T12 (Tube Sheet heading),
# T13 (personnel all-white).
path = "src/lib/pdf/ect-report.ts"
s = open(path, encoding="utf8").read()
n = 0

def rep(old, new, tag):
    global s, n
    assert old in s, "NOT FOUND: " + tag
    s = s.replace(old, new, 1)
    n += 1

# imports: rich-text pipeline helpers + shared register colour helper + purpose renderer
rep('''import {
  normalizeEctFormState,
  ectInspectionSummary,
  ectLegendColour,
  ECT_LEGEND_KEY,
  ECT_OBSERVATION_STANDARDS,
  ECT_PURPOSE_TEXT,
  ECT_REFERENCE_DOCUMENTS,
  type EctFormState,
  type EctRegisterRow,
} from "@/lib/ect-form";''',
'''import {
  normalizeEctFormState,
  ectInspectionSummary,
  ectLegendColour,
  ectRegisterColourKey,
  ectRenderPurposeText,
  ECT_LEGEND_KEY,
  ECT_OBSERVATION_STANDARDS,
  ECT_REFERENCE_DOCUMENTS,
  type EctFormState,
  type EctRegisterRow,
} from "@/lib/ect-form";''', "ect-form imports")

rep('''  imageSize,
  fitInside,
} from "./pipeline-report";''',
'''  imageSize,
  fitInside,
  parseRt1,
  drawRichBlock,
  type PdfRtSeg,
} from "./pipeline-report";''', "pipeline imports")

# ── T11: header cells grow with wrapped text and are VERTICALLY CENTRED ──
rep('''    const lineH = 13;
    const pad = 5;
    const headH = 22;
    if (y + headH > CONTENT_BOTTOM) { addEctPage(); }
    let x = MARGIN;
    for (let c = 0; c < headers.length; c++) {
      doc.rect(x, y, widths[c], headH).fillAndStroke(LIGHT_BLUE_FILL, TABLE_BORDER);
      doc.font(FONT_BOLD).fontSize(FONT_SIZE_TABLE).fillColor("#000");
      doc.text(headers[c], x + pad, y + headH / 2 - 6, {
        width: widths[c] - 2 * pad, align: "center", lineBreak: false,
      });
      x += widths[c];
    }
    doc.fillColor("#000");
    y += headH;''',
'''    const lineH = 13;
    const pad = 5;
    // Header cells wrap like body cells and are vertically CENTRED within
    // their own (grown) cell height — single-line and multi-line headings
    // both sit exactly in the middle (the fixed offset could push a wrapped
    // heading off-centre or over the row below).
    const headLines = headers.map((h, c) =>
      wrapCell(doc, h, widths[c] - 2 * pad, FONT_BOLD, FONT_SIZE_TABLE));
    const headH = Math.max(22, Math.max(...headLines.map((l) => l.length)) * lineH + 2 * pad);
    if (y + headH > CONTENT_BOTTOM) { addEctPage(); }
    let x = MARGIN;
    for (let c = 0; c < headers.length; c++) {
      doc.rect(x, y, widths[c], headH).fillAndStroke(LIGHT_BLUE_FILL, TABLE_BORDER);
      doc.font(FONT_BOLD).fontSize(FONT_SIZE_TABLE).fillColor("#000");
      let hy = y + (headH - headLines[c].length * lineH) / 2 + 2;
      for (const ln of headLines[c]) {
        doc.text(ln, x + pad, hy, {
          width: widths[c] - 2 * pad, align: "center", lineBreak: false,
        });
        hy += lineH;
      }
      x += widths[c];
    }
    doc.fillColor("#000");
    y += headH;''', "T11 header centre")

# ── T8: summary quantity is a display string now ──
rep('''        cells: [r.description, isPng ? "X" : "", String(r.quantity > 0 ? r.quantity : ""), r.percentage],''',
'''        // quantity is the display string: "-" = the observation field is
        // EMPTY, "0" = a real entered zero (kept, never blanked).
        cells: [r.description, isPng ? "X" : "", r.quantity !== "-" ? r.quantity : "", r.percentage],''', "T8 summary qty")

# ── T6: Purpose — the TWO rich-text boxes, formatting preserved ──
rep('''  // ═══ 6. PURPOSE — fixed paragraph; the equipment name + ID print as
  //        NORMAL text (no automatic highlight colour — per the client's
  //        correction the editable spans are plain text in the PDF too) ═══
  {
    ensureContentPage();
    ensureSpace(120);
    sectionHeading("6", "Purpose");
    // Lay the paragraph out word-by-word; the two editable spans (equipment
    // name / identification number) flow in as ordinary words — the
    // surrounding wording is fixed and the paragraph formatting is preserved.
    const parts: string[] = [];
    const segs = ECT_PURPOSE_TEXT.split(/\\{equipmentName\\}|\\{equipmentIdNo\\}/);
    const placeholders = ECT_PURPOSE_TEXT.match(/\\{equipmentName\\}|\\{equipmentIdNo\\}/g) ?? [];
    segs.forEach((seg, i) => {
      if (seg) parts.push(seg);
      if (i < placeholders.length) {
        parts.push(placeholders[i] === "{equipmentName}" ? state.equipmentName : state.equipmentIdNo);
      }
    });
    // tokenize into words
    const words: string[] = [];
    for (const p of parts) {
      for (const w of p.split(/\\s+/).filter(Boolean)) words.push(w);
    }
    const size = FONT_SIZE_BODY;
    const lineH = size * 1.4;
    doc.font(FONT_REGULAR).fontSize(size);
    const spaceW = doc.widthOfString(" ");
    let cursor = MARGIN;
    let lineTop = y;
    for (const w of words) {
      const wWidth = doc.widthOfString(w);
      if (cursor + wWidth > MARGIN + USABLE_W && cursor > MARGIN) {
        cursor = MARGIN;
        lineTop += lineH;
      }
      doc.font(FONT_REGULAR).fontSize(size).fillColor("#000");
      doc.text(w, cursor, lineTop, { lineBreak: false });
      cursor += wWidth + spaceW;
    }
    y = lineTop + lineH + 14;''',
'''  // ═══ 6. PURPOSE — the TWO rich-text boxes print with their formatting
  //        (bold / italic / underline / colour / highlight / alignment incl.
  //        justify). No formatting is forced; plain text stays plain. The
  //        reference sentence stays live: {equipmentName}/{equipmentIdNo}
  //        tokens substitute the stored equipment values at render time. ═══
  {
    ensureContentPage();
    ensureSpace(120);
    sectionHeading("6", "Purpose");
    const purposeBlocks = [state.purposeText1, state.purposeText2]
      .map((t) => ectRenderPurposeText(t, state));
    const purposeLineH = FONT_SIZE_BODY * 1.4;
    for (const blockText of purposeBlocks) {
      if (!blockText.trim()) continue;
      const segs: PdfRtSeg[] | null = parseRt1(blockText);
      if (segs && segs.length > 0) {
        const res = drawRichBlock(doc, MARGIN, y, USABLE_W, segs, FONT_SIZE_BODY, {
          lineH: purposeLineH,
          maxY: CONTENT_BOTTOM,
          onPageBreak: () => {
            drawPageFooter(doc, pageNo);
            return addEctPage();
          },
        });
        y = res.y + 12;
      } else {
        // Plain-text fallback (legacy content that never carried RT1 markup)
        doc.font(FONT_REGULAR).fontSize(FONT_SIZE_BODY).fillColor("#000");
        const lines = wrapCell(doc, blockText, USABLE_W, FONT_REGULAR, FONT_SIZE_BODY);
        if (y + lines.length * purposeLineH > CONTENT_BOTTOM) { addEctPage(); }
        for (const ln of lines) {
          doc.text(ln, MARGIN, y, { width: USABLE_W, lineBreak: false });
          y += purposeLineH;
        }
        doc.fillColor("#000");
        y += 12;
      }
    }
    y += 2;''', "T6 purpose rich")

# ── T12: the Tube Sheet Photographs section heading prints on its first page ──
rep('''      for (const g of drawable) {
        seq += 1;
        addEctPage();
        if (seq === 1) recordToc("7", "Tube Sheet Photographs", false);
        y += 4;
        doc.font(FONT_BOLD).fontSize(FONT_SIZE_BODY).fillColor("#000");
        doc.text(`Figure ${seq}`, MARGIN, y, { width: USABLE_W, align: "center", lineBreak: false });
        y += FONT_SIZE_BODY + 6;''',
'''      for (const g of drawable) {
        seq += 1;
        addEctPage();
        if (seq === 1) {
          // The section heading appears in the final report, exactly where
          // the ToC entry points — directly above the first photograph.
          recordToc("7", "Tube Sheet Photographs", false);
          sectionHeading("7", "Tube Sheet Photographs");
        }
        y += 4;
        doc.font(FONT_BOLD).fontSize(FONT_SIZE_BODY).fillColor("#000");
        doc.text(`Figure ${seq}`, MARGIN, y, { width: USABLE_W, align: "center", lineBreak: false });
        y += FONT_SIZE_BODY + 6;''', "T12 tubesheet heading")

# ── T5: identification prints ONLY the filled values (mutual exclusivity
#      honoured: only the selected numbering method appears) ──
rep('''    const ti = state.tubeIdentification;
    const rows: Array<[string, string]> = [
      ["Inspection viewing face", ti.inspectionViewingFace],
      ["Tube Numbering", ti.tubeNumbering],
      ["Row Numbering", ti.rowNumbering],
      ["Column Numbering", ti.columnNumbering],
    ];
    drawTwoColTable(rows, USABLE_W * 0.42);''',
'''    const ti = state.tubeIdentification;
    // Only FILLED fields print — an unfilled numbering method never shows an
    // empty row, and (Row/Column being mutually exclusive) only the selected
    // method appears.
    const rows: Array<[string, string]> = (
      [
        ["Inspection viewing face", ti.inspectionViewingFace],
        ["Tube Numbering", ti.tubeNumbering],
        ["Row Numbering", ti.rowNumbering],
        ["Column Numbering", ti.columnNumbering],
      ] as Array<[string, string]>
    ).filter(([, v]) => v.trim() !== "");
    if (rows.length === 0) {
      doc.font(FONT_ITALIC_OR_FALLBACK()).fontSize(FONT_SIZE_BODY).fillColor("#666666");
      doc.text("Not filled in — no numbering convention selected.", MARGIN, y, { width: USABLE_W, lineBreak: false });
      doc.fillColor("#000");
      y += FONT_SIZE_BODY + 14;
    } else {
      drawTwoColTable(rows, USABLE_W * 0.42);
    }''', "T5 identification filter")

# helper for italic font name — ECT registers "Calibri" regular/bold; use the
# regular font with grey colour instead of inventing an italic face
rep('''      doc.font(FONT_ITALIC_OR_FALLBACK()).fontSize(FONT_SIZE_BODY).fillColor("#666666");''',
'''      doc.font(FONT_REGULAR).fontSize(FONT_SIZE_BODY).fillColor("#666666");''', "T5 italic fix")

# ── T4: the black Plugged swatch carries its label INSIDE, in white ──
rep('''        doc.rect(x, y, cellW, swatchH).fillAndStroke(c.hex, TABLE_BORDER);
        const inside = c.key === "PNG" ? "X" : c.key === "PLUGGED" ? "" : c.label;
        if (inside) {
          doc.font(FONT_BOLD).fontSize(9).fillColor(c.textDark === false ? "#FFFFFF" : "#000000");
          doc.text(inside, x, y + swatchH / 2 - 5, { width: cellW, align: "center", lineBreak: false });
        }
        // The percentage range appears ONLY inside its rectangle — no
        // duplicate label below. Only the two non-percentage entries keep a
        // caption underneath: "Probe Not Going (X)" and "Plugged".
        if (c.key === "PNG" || c.key === "PLUGGED") {''',
'''        doc.rect(x, y, cellW, swatchH).fillAndStroke(c.hex, TABLE_BORDER);
        // "Plugged" prints INSIDE its black swatch in WHITE — the label is
        // always clearly readable on the black background.
        const inside = c.key === "PNG" ? "X" : c.key === "PLUGGED" ? "Plugged" : c.label;
        if (inside) {
          doc.font(FONT_BOLD).fontSize(9).fillColor(c.textDark === false ? "#FFFFFF" : "#000000");
          doc.text(inside, x, y + swatchH / 2 - 5, { width: cellW, align: "center", lineBreak: false });
        }
        // The percentage range appears ONLY inside its rectangle — no
        // duplicate label below. Only PNG keeps a caption underneath (its X
        // marker is not the full label); Plugged now reads inside its swatch.
        if (c.key === "PNG") {''', "T4 legend swatch")

# T4: legend caption block below PNG only — adjust the trailing advance
rep('''          const lines = wrapCell(doc, c.label, cellW - 2, FONT_REGULAR, 8.5);
          let ly = y + swatchH + 3;
          for (const ln of lines.slice(0, 2)) {
            doc.text(ln, x, ly, { width: cellW, align: "center", lineBreak: false });
            ly += 11;
          }
        }''',
'''          const lines = wrapCell(doc, c.label, cellW - 2, FONT_REGULAR, 8.5);
          let ly = y + swatchH + 3;
          for (const ln of lines.slice(0, 2)) {
            doc.text(ln, x, ly, { width: cellW, align: "center", lineBreak: false });
            ly += 11;
          }
        }
        void 0;''', "T4 caption keep")

# ── T4: register rows use the SHARED colour mapping (empty/unknown result →
#      white "0-20", exactly like the editor — never an accidental black row) ──
rep('''    const regRows: Array<{ cells: string[]; fill?: string; textDark?: boolean }> =
      state.registerRows.map((r: EctRegisterRow, i: number) => {
        const colour = ectLegendColour(
          r.result === "0–20%" ? "0-20"
          : r.result === "21–40%" ? "21-40"
          : r.result === "41–60%" ? "41-60"
          : r.result === "61–80%" ? "61-80"
          : r.result === "81–100%" ? "81-100"
          : r.result === "Probe Not Going (X)" ? "PNG"
          : "PLUGGED",
        );
        return {
          cells: [String(i + 1), r.rowColumnNo, r.tubeNo, r.result, r.observation],
          fill: colour?.hex ?? "#FFFFFF",
          textDark: colour?.textDark ?? true,
        };
      });''',
'''    const regRows: Array<{ cells: string[]; fill?: string; textDark?: boolean }> =
      state.registerRows.map((r: EctRegisterRow, i: number) => {
        // ONE colour mapping shared with the editor (ectRegisterColourKey):
        // a Plugged row keeps its black background with WHITE text, and an
        // empty/unknown result stays on white (never an accidental black row).
        const colour = ectLegendColour(ectRegisterColourKey(r.result));
        return {
          cells: [String(i + 1), r.rowColumnNo, r.tubeNo, r.result, r.observation],
          fill: colour?.hex ?? "#FFFFFF",
          textDark: colour?.textDark ?? true,
        };
      });''', "T4 register colour source")

# ── T13: personnel — every row plain white, no fixed-row fill ──
rep('''  // ═══ 14. PERSONNEL QUALIFICATION AND CERTIFICATION ═══
  // First row is the LOCKED fixed row (name/position/qualification from the
  // reference format — restored by normalization, never editable); further
  // rows are the user's entries.
  {
    ensureContentPage();
    ensureSpace(160);
    sectionHeading("14", "Personnel Qualification and Certification");
    y += TABLE_HEAD_GAP;
    const rowsData = state.personnel.map((p, i) => ({
      cells: [String(i + 1), p.name, p.position, p.qualification],
      fill: p.fixed ? LIGHT_BLUE_FILL : "#FFFFFF",
      textDark: true,
    }));''',
'''  // ═══ 14. PERSONNEL QUALIFICATION AND CERTIFICATION ═══
  // Every row is a plain editable entry on a WHITE background — no coloured
  // fill, no highlighted prefill block anywhere.
  {
    ensureContentPage();
    ensureSpace(160);
    sectionHeading("14", "Personnel Qualification and Certification");
    y += TABLE_HEAD_GAP;
    const rowsData = state.personnel.map((p, i) => ({
      cells: [String(i + 1), p.name, p.position, p.qualification],
      fill: "#FFFFFF",
      textDark: true,
    }));''', "T13 personnel white")

open(path, "w", encoding="utf8").write(s)
print("ect pdf:", n, "replacements")
