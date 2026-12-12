#!/usr/bin/env python3
"""Round 19 part 2a — MPT (Vessel/Piping/Tank) + Piping Weld Scan tables
to the paragraph font (12pt Geist) with wrapping and growing rows."""
P = "src/lib/pdf/pipeline-report.ts"
s = open(P).read()


def rep(old, new, count=1):
    global s
    n = s.count(old)
    assert n == count, f"expected {count}, found {n}: {old[:90]!r}"
    s = s.replace(old, new)


# ── VMPT parameters loop (8.5pt truncating) → 12pt wrap ──
rep("""      const procLabelW = (pageW - 2 * MARGIN) * 0.38;
      const procValueW = (pageW - 2 * MARGIN) - procLabelW;
      const procUsableW = pageW - 2 * MARGIN;

      for (const [label, value] of procedureRows) {
        // Empty fields are omitted entirely — no "—" filler rows.
        if (!value || !String(value).trim()) continue;
        if (y + procRowH > pageMaxY) { y = addNewPage(); }
        doc.rect(MARGIN, y, procLabelW, procRowH).fill(DPT_LABEL_BG);
        doc.rect(MARGIN + procLabelW, y, procValueW, procRowH).fill("#ffffff");
        doc.rect(MARGIN, y, procUsableW, procRowH).stroke(TABLE_OUTER_BORDER);
        doc.moveTo(MARGIN + procLabelW, y).lineTo(MARGIN + procLabelW, y + procRowH).stroke(TABLE_INNER_BORDER);
        doc.font(FONT_BOLD).fontSize(8.5).fillColor("#000");
        doc.text(label, MARGIN + 4, y + 5, { width: procLabelW - 8 });
        doc.font(FONT_REGULAR).fontSize(8.5).fillColor("#000");
        const valueText = value && value.trim() ? value.trim() : "—";
        const maxW = procValueW - 8;
        let displayText = valueText;
        if (doc.widthOfString(displayText) > maxW) {
          const charsToKeep = Math.floor((maxW / Math.max(1, doc.widthOfString(displayText))) * displayText.length);
          displayText = displayText.slice(0, Math.max(1, charsToKeep - 1)) + "…";
        }
        doc.text(displayText, MARGIN + procLabelW + 4, y + 5, { width: maxW });
        y += procRowH;
      }
      y += 8;""",
    """      const procLabelW = (pageW - 2 * MARGIN) * 0.38;
      const procValueW = (pageW - 2 * MARGIN) - procLabelW;

      for (const [label, value] of procedureRows) {
        // Empty fields are omitted entirely — no "—" filler rows.
        if (!value || !String(value).trim()) continue;
        const m = kvRowMetrics(doc, label, String(value), procLabelW, procValueW);
        if (y + m.rowH > pageMaxY) { y = addNewPage(); }
        drawKvRow(doc, y, procLabelW, procValueW, m);
        y += m.rowH;
      }
      y += 8;""")

# ── VMPT consumables → grid primitives ──
rep("""      drawDptTableHeader(doc, consHeaders, consColWidths, y, pageW);
      y += consHeaderH;

      const consumableRows: Array<[string, string | null, string | null]> = [
        ["White Contrast", vmptReport.vmptWhiteContrastMake, vmptReport.vmptWhiteContrastProduct],
        ["Wet Magnetic Particle Ink / Suspension", vmptReport.vmptInkMake, vmptReport.vmptInkProduct],
      ];

      // Adaptive row height: wrap the bold label into its column and take
      // the tallest requirement — the long second-row label wraps cleanly
      // across two lines instead of being ellipsized.
      doc.font(FONT_BOLD).fontSize(8);
      const consRowHs = consumableRows.map(([label]) => {
        const labelW = consColWidths[0] - 8;
        const words = label.split(" ");
        let lines = 1;
        let line = "";
        for (const w of words) {
          const cand = line ? `${line} ${w}` : w;
          if (doc.widthOfString(cand) <= labelW) line = cand;
          else { if (line) lines++; line = w; }
        }
        return Math.max(18, lines * 11 + 7);
      });

      consumableRows.forEach((row, rIdx) => {
        const rh = consRowHs[rIdx];
        if (y + rh > pageMaxY) {
          addNewPage();
          drawDptTableHeader(doc, consHeaders, consColWidths, contentTopY, pageW);
          y = contentTopY + consHeaderH;
        }
        doc.rect(MARGIN, y, consUsable, rh).stroke(TABLE_OUTER_BORDER);
        let cx = MARGIN;
        for (let i = 0; i < consHeaders.length; i++) {
          const w = consColWidths[i];
          if (i > 0) {
            doc.moveTo(cx, y).lineTo(cx, y + rh).stroke(TABLE_INNER_BORDER);
          }
          doc.font(i === 0 ? FONT_BOLD : FONT_REGULAR).fontSize(8).fillColor("#000");
          const cellText = (row[i] && String(row[i]).trim()) ? String(row[i]).trim() : (i === 0 ? "" : "—");
          const maxW = w - 8;
          const words = cellText.split(" ");
          const lines: string[] = [];
          let line = "";
          for (const wd of words) {
            const cand = line ? `${line} ${wd}` : wd;
            if (doc.widthOfString(cand) <= maxW) line = cand;
            else { if (line) lines.push(line); line = wd; }
          }
          if (line) lines.push(line);
          const shown = lines.length ? lines : [""];
          shown.forEach((ln, li) => doc.text(ln, cx + 4, y + 5 + li * 10, { width: maxW, align: "left" }));
          cx += w;
        }
        doc.fillColor("#000");
        y += rh;
      });
      y += 10;""",
    """      const realConsHeaderH = gridHeaderHeight(doc, consHeaders, consColWidths);
      drawDptTableHeader(doc, consHeaders, consColWidths, y, pageW, TABLE_BODY_FONT, realConsHeaderH);
      y += realConsHeaderH;

      const consumableRows: Array<[string, string | null, string | null]> = [
        ["White Contrast", vmptReport.vmptWhiteContrastMake, vmptReport.vmptWhiteContrastProduct],
        ["Wet Magnetic Particle Ink / Suspension", vmptReport.vmptInkMake, vmptReport.vmptInkProduct],
      ];

      for (const row of consumableRows) {
        const cells = row.map((v, i) => (v && String(v).trim()) ? String(v).trim() : (i === 0 ? "" : "—"));
        const { linesPer, rowH: rh, lineH } = gridRowMetrics(doc, cells, consColWidths, [0], TABLE_BODY_FONT, 22);
        if (y + rh > pageMaxY) {
          addNewPage();
          drawDptTableHeader(doc, consHeaders, consColWidths, contentTopY, pageW, TABLE_BODY_FONT, realConsHeaderH);
          y = contentTopY + realConsHeaderH;
        }
        drawGridRow(doc, linesPer, consColWidths, y, rh, lineH, ["left", "left", "left"], [0]);
        y += rh;
      }
      y += 10;""")

# ── VMPT details → grid primitives + widow rule ──
rep("""      if (y + vHeaderH + vRowH > pageMaxY) { y = addNewPage(); }
      drawDptTableHeader(doc, vHeaders, vColWidths, y, pageW);
      y += vHeaderH;

      for (let ri = 0; ri < vmptObs.length; ri++) {
        const obs = vmptObs[ri];
        if (y + vRowH > pageMaxY) {
          addNewPage();
          drawDptTableHeader(doc, vHeaders, vColWidths, contentTopY, pageW);
          y = contentTopY + vHeaderH;
        }
        // Bordered row with 6 cells
        doc.rect(MARGIN, y, vUsable, vRowH).stroke(TABLE_OUTER_BORDER);
        const cells: string[] = [
          String(ri + 1),
          obs.partDetails ?? "—",
          obs.idNo ?? "—",
          stripMmSuffix(String(obs.weldDimension ?? "")) || "—",
          pdfDigitsOnly(String(obs.noOfJoints ?? "")) || "—",
          stripMmSuffix(String(obs.indicationSize ?? "")) || "—",
          obs.observationResult ?? "—",
        ];
        let cx = MARGIN;
        for (let i = 0; i < cells.length; i++) {
          const w = vColWidths[i];
          if (i > 0) {
            doc.moveTo(cx, y).lineTo(cx, y + vRowH).stroke(TABLE_INNER_BORDER);
          }
          doc.font(FONT_REGULAR).fontSize(8).fillColor("#000");
          const maxW = w - 8;
          let displayText = cells[i] ?? "—";
          if (doc.widthOfString(displayText) > maxW) {
            const charsToKeep = Math.floor((maxW / Math.max(1, doc.widthOfString(displayText))) * displayText.length);
            displayText = displayText.slice(0, Math.max(1, charsToKeep - 1)) + "…";
          }
          doc.text(displayText, cx + 4, y + 5, { width: maxW, align: i === 0 ? "center" : "left" });
          cx += w;
        }
        doc.fillColor("#000");
        y += vRowH;
      }

      if (vmptObs.length === 0) {
        doc.font(FONT_REGULAR).fontSize(8).fillColor("#666");""",
    """      const realVHeaderH = gridHeaderHeight(doc, vHeaders, vColWidths);
      if (y + realVHeaderH + 28 > pageMaxY) { y = addNewPage(); }
      drawDptTableHeader(doc, vHeaders, vColWidths, y, pageW, TABLE_BODY_FONT, realVHeaderH);
      y += realVHeaderH;

      for (let ri = 0; ri < vmptObs.length; ri++) {
        const obs = vmptObs[ri];
        const cells: string[] = [
          String(ri + 1),
          obs.partDetails ?? "—",
          obs.idNo ?? "—",
          stripMmSuffix(String(obs.weldDimension ?? "")) || "—",
          pdfDigitsOnly(String(obs.noOfJoints ?? "")) || "—",
          stripMmSuffix(String(obs.indicationSize ?? "")) || "—",
          obs.observationResult ?? "—",
        ];
        const { linesPer, rowH: rh, lineH } = gridRowMetrics(doc, cells, vColWidths, [], TABLE_BODY_FONT, 26);
        // Widow rule: a continuation page never holds a single data row.
        const rowsAfter = vmptObs.length - ri - 1;
        const widowBreak = rowsAfter === 1 && y + 2 * rh > pageMaxY;
        if (y + rh > pageMaxY || widowBreak) {
          addNewPage();
          drawDptTableHeader(doc, vHeaders, vColWidths, contentTopY, pageW, TABLE_BODY_FONT, realVHeaderH);
          y = contentTopY + realVHeaderH;
        }
        const aligns: Array<"left" | "center"> = vHeaders.map((_, i) => (i === 0 ? "center" : "left"));
        drawGridRow(doc, linesPer, vColWidths, y, rh, lineH, aligns, []);
        y += rh;
      }

      if (vmptObs.length === 0) {
        doc.font(FONT_REGULAR).fontSize(TABLE_BODY_FONT).fillColor("#666");""")

# ── PMPT parameters loop (10pt truncating) → 12pt wrap ──
rep("""      const labelW = (pageW - 2 * MARGIN) * 0.38;
      const valueW = (pageW - 2 * MARGIN) - labelW;
      const usableW = pageW - 2 * MARGIN;

      for (const [label, value] of mptParams) {
        // Empty fields are omitted entirely — no "—" filler rows.
        if (!value || !String(value).trim()) continue;
        if (y + procRowH > pageMaxY) { y = addNewPage(); }
        doc.rect(MARGIN, y, labelW, procRowH).fill(DPT_LABEL_BG);
        doc.rect(MARGIN + labelW, y, valueW, procRowH).fill("#ffffff");
        doc.rect(MARGIN, y, usableW, procRowH).stroke(TABLE_OUTER_BORDER);
        doc.moveTo(MARGIN + labelW, y).lineTo(MARGIN + labelW, y + procRowH).stroke(TABLE_INNER_BORDER);
        doc.font(FONT_BOLD).fontSize(10).fillColor("#000");
        doc.text(label, MARGIN + 4, y + 5, { width: labelW - 8 });
        doc.font(FONT_REGULAR).fontSize(10).fillColor("#000");
        const valueText = value && value.trim() ? value.trim() : "—";
        const maxW = valueW - 8;
        let displayText = valueText;
        if (doc.widthOfString(displayText) > maxW) {
          const charsToKeep = Math.floor((maxW / Math.max(1, doc.widthOfString(displayText))) * displayText.length);
          displayText = displayText.slice(0, Math.max(1, charsToKeep - 1)) + "…";
        }
        doc.text(displayText, MARGIN + labelW + 4, y + 5, { width: maxW });
        y += procRowH;
      }
      y += 8;""",
    """      const labelW = (pageW - 2 * MARGIN) * 0.38;
      const valueW = (pageW - 2 * MARGIN) - labelW;

      for (const [label, value] of mptParams) {
        // Empty fields are omitted entirely — no "—" filler rows.
        if (!value || !String(value).trim()) continue;
        const m = kvRowMetrics(doc, label, String(value), labelW, valueW);
        if (y + m.rowH > pageMaxY) { y = addNewPage(); }
        drawKvRow(doc, y, labelW, valueW, m);
        y += m.rowH;
      }
      y += 8;""")

# ── PMPT consumables (10pt) → grid primitives ──
rep("""      drawDptTableHeader(doc, consHeaders, consColWidths, y, pageW, DPT_TABLE_FONT);
      y += consHeaderH;

      const consumableRows: Array<[string, string | null, string | null]> = [
        ["White Contrast", consSrc.WhiteContrastMake, consSrc.WhiteContrastProduct],
        ["Wet Magnetic Particle Ink / Suspension", consSrc.InkMake, consSrc.InkProduct],
      ];

      // Adaptive row height: wrap the bold label into its column and take
      // the tallest requirement — the long second-row label wraps cleanly
      // across two lines instead of being ellipsized.
      doc.font(FONT_BOLD).fontSize(10);
      const consRowHs = consumableRows.map(([label]) => {
        const labelW = consColWidths[0] - 8;
        const words = label.split(" ");
        let lines = 1;
        let line = "";
        for (const w of words) {
          const cand = line ? `${line} ${w}` : w;
          if (doc.widthOfString(cand) <= labelW) line = cand;
          else { if (line) lines++; line = w; }
        }
        return Math.max(20, lines * 13 + 8);
      });

      consumableRows.forEach((row, rIdx) => {
        const rh = consRowHs[rIdx];
        if (y + rh > pageMaxY) {
          addNewPage();
          drawDptTableHeader(doc, consHeaders, consColWidths, contentTopY, pageW, DPT_TABLE_FONT);
          y = contentTopY + consHeaderH;
        }
        doc.rect(MARGIN, y, consUsable, rh).stroke(TABLE_OUTER_BORDER);
        let cx = MARGIN;
        for (let i = 0; i < consHeaders.length; i++) {
          const w = consColWidths[i];
          if (i > 0) {
            doc.moveTo(cx, y).lineTo(cx, y + rh).stroke(TABLE_INNER_BORDER);
          }
          doc.font(i === 0 ? FONT_BOLD : FONT_REGULAR).fontSize(10).fillColor("#000");
          const cellText = (row[i] && String(row[i]).trim()) ? String(row[i]).trim() : (i === 0 ? "" : "—");
          const maxW = w - 8;
          const words = cellText.split(" ");
          const lines: string[] = [];
          let line = "";
          for (const wd of words) {
            const cand = line ? `${line} ${wd}` : wd;
            if (doc.widthOfString(cand) <= maxW) line = cand;
            else { if (line) lines.push(line); line = wd; }
          }
          if (line) lines.push(line);
          const shown = lines.length ? lines : [""];
          shown.forEach((ln, li) => doc.text(ln, cx + 4, y + 5 + li * 12.5, { width: maxW, align: "left" }));
          cx += w;
        }
        doc.fillColor("#000");
        y += rh;
      });
      y += 10;""",
    """      const realConsHeaderH = gridHeaderHeight(doc, consHeaders, consColWidths);
      drawDptTableHeader(doc, consHeaders, consColWidths, y, pageW, TABLE_BODY_FONT, realConsHeaderH);
      y += realConsHeaderH;

      const consumableRows: Array<[string, string | null, string | null]> = [
        ["White Contrast", consSrc.WhiteContrastMake, consSrc.WhiteContrastProduct],
        ["Wet Magnetic Particle Ink / Suspension", consSrc.InkMake, consSrc.InkProduct],
      ];

      for (const row of consumableRows) {
        const cells = row.map((v, i) => (v && String(v).trim()) ? String(v).trim() : (i === 0 ? "" : "—"));
        const { linesPer, rowH: rh, lineH } = gridRowMetrics(doc, cells, consColWidths, [0], TABLE_BODY_FONT, 22);
        if (y + rh > pageMaxY) {
          addNewPage();
          drawDptTableHeader(doc, consHeaders, consColWidths, contentTopY, pageW, TABLE_BODY_FONT, realConsHeaderH);
          y = contentTopY + realConsHeaderH;
        }
        drawGridRow(doc, linesPer, consColWidths, y, rh, lineH, ["left", "left", "left"], [0]);
        y += rh;
      }
      y += 10;""")

# ── TMPT parameters loop (10pt truncating) → 12pt wrap ──
rep("""      const procLabelW = (pageW - 2 * MARGIN) * 0.38;
      const procValueW = (pageW - 2 * MARGIN) - procLabelW;
      const procUsableW = pageW - 2 * MARGIN;

      for (const [label, value] of procedureRows) {
        // Empty fields are omitted entirely — no "—" filler rows.
        if (!value || !String(value).trim()) continue;
        if (y + procRowH > pageMaxY) { y = addNewPage(); }
        doc.rect(MARGIN, y, procLabelW, procRowH).fill(DPT_LABEL_BG);
        doc.rect(MARGIN + procLabelW, y, procValueW, procRowH).fill("#ffffff");
        doc.rect(MARGIN, y, procUsableW, procRowH).stroke(TABLE_OUTER_BORDER);
        doc.moveTo(MARGIN + procLabelW, y).lineTo(MARGIN + procLabelW, y + procRowH).stroke(TABLE_INNER_BORDER);
        doc.font(FONT_BOLD).fontSize(10).fillColor("#000");
        doc.text(label, MARGIN + 4, y + 5, { width: procLabelW - 8 });
        doc.font(FONT_REGULAR).fontSize(10).fillColor("#000");
        const valueText = value && value.trim() ? value.trim() : "—";
        const maxW = procValueW - 8;
        let displayText = valueText;
        if (doc.widthOfString(displayText) > maxW) {
          const charsToKeep = Math.floor((maxW / Math.max(1, doc.widthOfString(displayText))) * displayText.length);
          displayText = displayText.slice(0, Math.max(1, charsToKeep - 1)) + "…";
        }
        doc.text(displayText, MARGIN + procLabelW + 4, y + 5, { width: maxW });
        y += procRowH;
      }""",
    """      const procLabelW = (pageW - 2 * MARGIN) * 0.38;
      const procValueW = (pageW - 2 * MARGIN) - procLabelW;

      for (const [label, value] of procedureRows) {
        // Empty fields are omitted entirely — no "—" filler rows.
        if (!value || !String(value).trim()) continue;
        const m = kvRowMetrics(doc, label, String(value), procLabelW, procValueW);
        if (y + m.rowH > pageMaxY) { y = addNewPage(); }
        drawKvRow(doc, y, procLabelW, procValueW, m);
        y += m.rowH;
      }""")

# ── TMPT consumables (8pt) → grid primitives ──
rep("""      drawDptTableHeader(doc, consHeaders, consColWidths, y, pageW);
      y += consHeaderH;

      const consumableRows: Array<[string, string | null, string | null]> = [
        ["White Contrast", tmptReport.tmptWhiteContrastMake, tmptReport.tmptWhiteContrastProduct],
        ["Wet Magnetic Particle Ink / Suspension", tmptReport.tmptInkMake, tmptReport.tmptInkProduct],
      ];

      // Adaptive row height: wrap the bold label into its column and take
      // the tallest requirement — the long second-row label wraps cleanly
      // across two lines instead of being ellipsized.
      doc.font(FONT_BOLD).fontSize(8);
      const consRowHs = consumableRows.map(([label]) => {
        const labelW = consColWidths[0] - 8;
        const words = label.split(" ");
        let lines = 1;
        let line = "";
        for (const w of words) {
          const cand = line ? `${line} ${w}` : w;
          if (doc.widthOfString(cand) <= labelW) line = cand;
          else { if (line) lines++; line = w; }
        }
        return Math.max(18, lines * 11 + 7);
      });

      consumableRows.forEach((row, rIdx) => {
        const rh = consRowHs[rIdx];
        if (y + rh > pageMaxY) {
          addNewPage();
          drawDptTableHeader(doc, consHeaders, consColWidths, contentTopY, pageW);
          y = contentTopY + consHeaderH;
        }
        doc.rect(MARGIN, y, consUsable, rh).stroke(TABLE_OUTER_BORDER);
        let cx = MARGIN;
        for (let i = 0; i < consHeaders.length; i++) {
          const w = consColWidths[i];
          if (i > 0) {
            doc.moveTo(cx, y).lineTo(cx, y + rh).stroke(TABLE_INNER_BORDER);
          }
          doc.font(i === 0 ? FONT_BOLD : FONT_REGULAR).fontSize(8).fillColor("#000");
          const cellText = (row[i] && String(row[i]).trim()) ? String(row[i]).trim() : (i === 0 ? "" : "—");
          const maxW = w - 8;
          const words = cellText.split(" ");
          const lines: string[] = [];
          let line = "";
          for (const wd of words) {
            const cand = line ? `${line} ${wd}` : wd;
            if (doc.widthOfString(cand) <= maxW) line = cand;
            else { if (line) lines.push(line); line = wd; }
          }
          if (line) lines.push(line);
          const shown = lines.length ? lines : [""];
          shown.forEach((ln, li) => doc.text(ln, cx + 4, y + 5 + li * 10, { width: maxW, align: "left" }));
          cx += w;
        }
        doc.fillColor("#000");
        y += rh;
      });
      y += 10;""",
    """      const realConsHeaderH = gridHeaderHeight(doc, consHeaders, consColWidths);
      drawDptTableHeader(doc, consHeaders, consColWidths, y, pageW, TABLE_BODY_FONT, realConsHeaderH);
      y += realConsHeaderH;

      const consumableRows: Array<[string, string | null, string | null]> = [
        ["White Contrast", tmptReport.tmptWhiteContrastMake, tmptReport.tmptWhiteContrastProduct],
        ["Wet Magnetic Particle Ink / Suspension", tmptReport.tmptInkMake, tmptReport.tmptInkProduct],
      ];

      for (const row of consumableRows) {
        const cells = row.map((v, i) => (v && String(v).trim()) ? String(v).trim() : (i === 0 ? "" : "—"));
        const { linesPer, rowH: rh, lineH } = gridRowMetrics(doc, cells, consColWidths, [0], TABLE_BODY_FONT, 22);
        if (y + rh > pageMaxY) {
          addNewPage();
          drawDptTableHeader(doc, consHeaders, consColWidths, contentTopY, pageW, TABLE_BODY_FONT, realConsHeaderH);
          y = contentTopY + realConsHeaderH;
        }
        drawGridRow(doc, linesPer, consColWidths, y, rh, lineH, ["left", "left", "left"], [0]);
        y += rh;
      }
      y += 10;""")

# ── TMPT details (8pt) → grid primitives + widow rule ──
rep("""      if (y + vHeaderH + vRowH > pageMaxY) { y = addNewPage(); }
      drawDptTableHeader(doc, vHeaders, vColWidths, y, pageW);
      y += vHeaderH;

      for (let ri = 0; ri < tmptObs.length; ri++) {
        const obs = tmptObs[ri];
        if (y + vRowH > pageMaxY) {
          addNewPage();
          drawDptTableHeader(doc, vHeaders, vColWidths, contentTopY, pageW);
          y = contentTopY + vHeaderH;
        }
        doc.rect(MARGIN, y, vUsable, vRowH).stroke(TABLE_OUTER_BORDER);
        const cells: string[] = [
          String(ri + 1),
          obs.partDetails ?? "—",
          obs.idNo ?? "—",
          stripMmSuffix(String(obs.weldDimension ?? "")) || "—",
          pdfDigitsOnly(String(obs.noOfJoints ?? "")) || "—",
          stripMmSuffix(String(obs.indicationSize ?? "")) || "—",
          obs.observationResult ?? "—",
        ];
        let cx = MARGIN;
        for (let i = 0; i < cells.length; i++) {
          const w = vColWidths[i];
          if (i > 0) {
            doc.moveTo(cx, y).lineTo(cx, y + vRowH).stroke(TABLE_INNER_BORDER);
          }
          doc.font(FONT_REGULAR).fontSize(8).fillColor("#000");
          const maxW = w - 8;
          let displayText = cells[i] ?? "—";
          if (doc.widthOfString(displayText) > maxW) {
            const charsToKeep = Math.floor((maxW / Math.max(1, doc.widthOfString(displayText))) * displayText.length);
            displayText = displayText.slice(0, Math.max(1, charsToKeep - 1)) + "…";
          }
          doc.text(displayText, cx + 4, y + 5, { width: maxW, align: i === 0 ? "center" : "left" });
          cx += w;
        }
        doc.fillColor("#000");
        y += vRowH;
      }

      if (tmptObs.length === 0) {
        doc.font(FONT_REGULAR).fontSize(8).fillColor("#666");""",
    """      const realVHeaderH = gridHeaderHeight(doc, vHeaders, vColWidths);
      if (y + realVHeaderH + 28 > pageMaxY) { y = addNewPage(); }
      drawDptTableHeader(doc, vHeaders, vColWidths, y, pageW, TABLE_BODY_FONT, realVHeaderH);
      y += realVHeaderH;

      for (let ri = 0; ri < tmptObs.length; ri++) {
        const obs = tmptObs[ri];
        const cells: string[] = [
          String(ri + 1),
          obs.partDetails ?? "—",
          obs.idNo ?? "—",
          stripMmSuffix(String(obs.weldDimension ?? "")) || "—",
          pdfDigitsOnly(String(obs.noOfJoints ?? "")) || "—",
          stripMmSuffix(String(obs.indicationSize ?? "")) || "—",
          obs.observationResult ?? "—",
        ];
        const { linesPer, rowH: rh, lineH } = gridRowMetrics(doc, cells, vColWidths, [], TABLE_BODY_FONT, 26);
        const rowsAfter = tmptObs.length - ri - 1;
        const widowBreak = rowsAfter === 1 && y + 2 * rh > pageMaxY;
        if (y + rh > pageMaxY || widowBreak) {
          addNewPage();
          drawDptTableHeader(doc, vHeaders, vColWidths, contentTopY, pageW, TABLE_BODY_FONT, realVHeaderH);
          y = contentTopY + realVHeaderH;
        }
        const aligns: Array<"left" | "center"> = vHeaders.map((_, i) => (i === 0 ? "center" : "left"));
        drawGridRow(doc, linesPer, vColWidths, y, rh, lineH, aligns, []);
        y += rh;
      }

      if (tmptObs.length === 0) {
        doc.font(FONT_REGULAR).fontSize(TABLE_BODY_FONT).fillColor("#666");""")

# ── PWS drawWsMultiColTable: 12pt header + wrapped growing rows ──
rep("""      doc.font(FONT_BOLD).fontSize(10);
      let maxHeadH = 0;
      for (let i = 0; i < headers.length; i++) {
        const hh = doc.heightOfString(headers[i], { width: colWidths[i] - 6 });
        if (hh > maxHeadH) maxHeadH = hh;
      }
      const headerH = Math.max(30, Math.ceil(maxHeadH) + 12);""",
    """      doc.font(FONT_BOLD).fontSize(TABLE_BODY_FONT);
      let maxHeadH = 0;
      for (let i = 0; i < headers.length; i++) {
        const hh = doc.heightOfString(headers[i], { width: colWidths[i] - 6 });
        if (hh > maxHeadH) maxHeadH = hh;
      }
      const headerH = Math.max(30, Math.ceil(maxHeadH) + 12);""")

rep("""        let x = MARGIN;
        doc.font(FONT_BOLD).fontSize(10).fillColor(TABLE_HEADER_FG);
        for (let i = 0; i < headers.length; i++) {
          if (i > 0) doc.moveTo(x, headerY).lineTo(x, headerY + headerH).stroke(TABLE_INNER_BORDER);
          // Wrap within the column and center the text block vertically
          const th = doc.heightOfString(headers[i], { width: colWidths[i] - 6 });
          doc.text(headers[i], x + 3, headerY + Math.max(3, (headerH - th) / 2), { width: colWidths[i] - 6, align: "center" });
          x += colWidths[i];
        }
        doc.fillColor("#000");
      };
      drawHeader(y);
      y += headerH;

      for (let r = 0; r < dataRows.length; r++) {
        if (y + rowH > pageMaxY) {
          y = addNewPage();
          drawHeader(y);
          y += headerH;
        }
        let x = MARGIN;
        for (let i = 0; i < headers.length; i++) {
          if (i > 0) doc.moveTo(x, y).lineTo(x, y + rowH).stroke(TABLE_INNER_BORDER);
          const colW = colWidths[i];
          let val = "";
          if (i === 0 && heading.includes("Test Results")) {
            val = String(r + 1);
          } else {
            const fieldIdx = heading.includes("Test Results") ? i - 1 : i;
            const field = rowFields[fieldIdx];
            val = dataRows[r][field] ?? "";
            if (dateFields.includes(field) && val) {
              try { val = new Date(val).toISOString().slice(0, 10); } catch {}
            }
          }
          doc.rect(x, y, colW, rowH).stroke(TABLE_INNER_BORDER);
          doc.font(FONT_REGULAR).fontSize(10).fillColor("#000");
          let disp = String(val);
          if (disp && doc.widthOfString(disp) > colW - 4) {
            const c = Math.floor((colW - 4) / Math.max(1, doc.widthOfString(disp)) * disp.length);
            disp = disp.slice(0, Math.max(1, c - 1)) + "…";
          }
          doc.text(disp, x + 2, y + 8, { width: colW - 4, align: "center" });
          x += colW;
        }
        doc.rect(MARGIN, y, usableW, rowH).stroke(TABLE_OUTER_BORDER);
        y += rowH;
      }
      y += 6;
    };""",
    """        let x = MARGIN;
        doc.font(FONT_BOLD).fontSize(TABLE_BODY_FONT).fillColor(TABLE_HEADER_FG);
        for (let i = 0; i < headers.length; i++) {
          if (i > 0) doc.moveTo(x, headerY).lineTo(x, headerY + headerH).stroke(TABLE_INNER_BORDER);
          // Wrap within the column and center the text block vertically
          const th = doc.heightOfString(headers[i], { width: colWidths[i] - 6 });
          doc.text(headers[i], x + 3, headerY + Math.max(3, (headerH - th) / 2), { width: colWidths[i] - 6, align: "center" });
          x += colWidths[i];
        }
        doc.fillColor("#000");
      };
      drawHeader(y);
      y += headerH;

      for (let r = 0; r < dataRows.length; r++) {
        // Build the row's display values first so the page-break check uses
        // the REAL wrapped height — rows never cross into the footer band.
        const vals: string[] = [];
        for (let i = 0; i < headers.length; i++) {
          let val = "";
          if (i === 0 && heading.includes("Test Results")) {
            val = String(r + 1);
          } else {
            const fieldIdx = heading.includes("Test Results") ? i - 1 : i;
            const field = rowFields[fieldIdx];
            val = dataRows[r][field] ?? "";
            if (dateFields.includes(field) && val) {
              try { val = new Date(val).toISOString().slice(0, 10); } catch {}
            }
          }
          vals.push(String(val));
        }
        const { linesPer, rowH: rh, lineH } = gridRowMetrics(doc, vals, colWidths, [], TABLE_BODY_FONT, 26);
        if (y + rh > pageMaxY) {
          y = addNewPage();
          drawHeader(y);
          y += headerH;
        }
        drawGridRow(doc, linesPer, colWidths, y, rh, lineH, headers.map(() => "center" as const), []);
        y += rh;
      }
      y += 6;
    };""")

# PWS multi-col: rowH const now unused except fit checks — retarget to 26
rep("""    const drawWsMultiColTable = (heading: string, headers: string[], rowFields: string[], jsonStr: string, dateFields: string[] = [], tocBranch?: { sub: (t: string) => string }, colRatios?: number[]) => {
      const rowH = 24;""",
    """    const drawWsMultiColTable = (heading: string, headers: string[], rowFields: string[], jsonStr: string, dateFields: string[] = [], tocBranch?: { sub: (t: string) => string }, colRatios?: number[]) => {
      const rowH = 26; // minimum-row estimate for the section fit checks""")

# ── PWS Scanning Details: 12pt wrap, no shrink/truncate ──
rep("""      for (let i = 0; i < scanPairs.length; i += 2) {
        if (y + rowH > pageMaxY) { y = addNewPage(); }
        const left = scanPairs[i];
        const right = scanPairs[i + 1] ?? ["", null];
        doc.rect(MARGIN, y, labelW, rowH).fill("#f1f4f9");
        doc.font(FONT_BOLD).fontSize(10).fillColor("#000");
        doc.text(left[0], MARGIN + 3, y + 5, { width: labelW - 6 });
        doc.rect(MARGIN + labelW, y, valueW, rowH).fill("#ffffff");
        doc.font(FONT_REGULAR).fontSize(10).fillColor("#000");
        let lv = left[1] && String(left[1]).trim() ? String(left[1]).trim() : "";
        // Single-line cells: shrink the font until the value fits so option
        // names like "VW Step Block – 1 mm to 10 mm (10-step)" stay fully
        // visible (hard truncation would cut off "(10-step)").
        doc.font(FONT_REGULAR).fontSize(10);
        let lvSize = 10;
        while (lv && lvSize > 8 && doc.widthOfString(lv) > valueW - 8) {
          lvSize -= 0.4;
          doc.fontSize(lvSize);
        }
        if (lv && doc.widthOfString(lv) > valueW - 8) {
          const keep = Math.floor(((valueW - 8) / Math.max(1, doc.widthOfString(lv))) * lv.length);
          lv = lv.slice(0, Math.max(1, keep - 1)) + "…";
        }
        doc.text(lv, MARGIN + labelW + 3, y + 5, { width: valueW - 6, lineBreak: false });
        doc.fontSize(10);
        doc.rect(MARGIN + labelW + valueW, y, labelW, rowH).fill("#f1f4f9");
        doc.font(FONT_BOLD).fontSize(10).fillColor("#000");
        doc.text(right[0], MARGIN + labelW + valueW + 3, y + 5, { width: labelW - 6 });
        doc.rect(MARGIN + 2 * labelW + valueW, y, valueW, rowH).fill("#ffffff");
        doc.font(FONT_REGULAR).fontSize(10).fillColor("#000");
        const rv = right[1] && String(right[1]).trim() ? String(right[1]).trim() : "";
        doc.text(rv, MARGIN + 2 * labelW + valueW + 3, y + 5, { width: valueW - 6 });
        doc.rect(MARGIN, y, usableW, rowH).stroke(TABLE_OUTER_BORDER);
        doc.moveTo(MARGIN + labelW, y).lineTo(MARGIN + labelW, y + rowH).stroke(TABLE_INNER_BORDER);
        doc.moveTo(MARGIN + labelW + valueW, y).lineTo(MARGIN + labelW + valueW, y + rowH).stroke(TABLE_INNER_BORDER);
        doc.moveTo(MARGIN + 2 * labelW + valueW, y).lineTo(MARGIN + 2 * labelW + valueW, y + rowH).stroke(TABLE_INNER_BORDER);
        y += rowH;
      }
      doc.fillColor("#000");
      y += 4;
    };""",
    """      for (let i = 0; i < scanPairs.length; i += 2) {
        const left = scanPairs[i];
        const right = scanPairs[i + 1] ?? ["", null];
        // Paragraph-font cells that WRAP — long option names like
        // "VW Step Block – 1 mm to 10 mm (10-step)" stay fully visible
        // across lines instead of being shrunk or truncated.
        const ll = wrapPdfCellLines(doc, String(left[0] ?? ""), Math.max(14, labelW - 6), FONT_BOLD, TABLE_BODY_FONT);
        const lv = wrapPdfCellLines(doc, left[1] && String(left[1]).trim() ? String(left[1]).trim() : "", Math.max(14, valueW - 6), FONT_REGULAR, TABLE_BODY_FONT);
        const rl = wrapPdfCellLines(doc, String(right[0] ?? ""), Math.max(14, labelW - 6), FONT_BOLD, TABLE_BODY_FONT);
        const rv = wrapPdfCellLines(doc, right[1] && String(right[1]).trim() ? String(right[1]).trim() : "", Math.max(14, valueW - 6), FONT_REGULAR, TABLE_BODY_FONT);
        const rh = Math.max(20, Math.max(ll.length, lv.length, rl.length, rv.length) * TABLE_BODY_LINE_H + 8);
        if (y + rh > pageMaxY) { y = addNewPage(); }
        doc.rect(MARGIN, y, labelW, rh).fill("#f1f4f9");
        doc.rect(MARGIN + labelW, y, valueW, rh).fill("#ffffff");
        doc.rect(MARGIN + labelW + valueW, y, labelW, rh).fill("#f1f4f9");
        doc.rect(MARGIN + 2 * labelW + valueW, y, valueW, rh).fill("#ffffff");
        doc.font(FONT_BOLD).fontSize(TABLE_BODY_FONT).fillColor("#000");
        let ly = y + (rh - ll.length * TABLE_BODY_LINE_H) / 2 + 1;
        for (const ln of ll) { doc.text(ln, MARGIN + 3, ly, { width: Math.max(14, labelW - 6) }); ly += TABLE_BODY_LINE_H; }
        doc.font(FONT_REGULAR).fontSize(TABLE_BODY_FONT);
        let lvy = y + (rh - lv.length * TABLE_BODY_LINE_H) / 2 + 1;
        for (const ln of lv) { doc.text(ln, MARGIN + labelW + 3, lvy, { width: Math.max(14, valueW - 6) }); lvy += TABLE_BODY_LINE_H; }
        doc.font(FONT_BOLD).fontSize(TABLE_BODY_FONT);
        let rly = y + (rh - rl.length * TABLE_BODY_LINE_H) / 2 + 1;
        for (const ln of rl) { doc.text(ln, MARGIN + labelW + valueW + 3, rly, { width: Math.max(14, labelW - 6) }); rly += TABLE_BODY_LINE_H; }
        doc.font(FONT_REGULAR).fontSize(TABLE_BODY_FONT);
        let rvy = y + (rh - rv.length * TABLE_BODY_LINE_H) / 2 + 1;
        for (const ln of rv) { doc.text(ln, MARGIN + 2 * labelW + valueW + 3, rvy, { width: Math.max(14, valueW - 6) }); rvy += TABLE_BODY_LINE_H; }
        doc.rect(MARGIN, y, usableW, rh).stroke(TABLE_OUTER_BORDER);
        doc.moveTo(MARGIN + labelW, y).lineTo(MARGIN + labelW, y + rh).stroke(TABLE_INNER_BORDER);
        doc.moveTo(MARGIN + labelW + valueW, y).lineTo(MARGIN + labelW + valueW, y + rh).stroke(TABLE_INNER_BORDER);
        doc.moveTo(MARGIN + 2 * labelW + valueW, y).lineTo(MARGIN + 2 * labelW + valueW, y + rh).stroke(TABLE_INNER_BORDER);
        doc.fillColor("#000");
        y += rh;
      }
      doc.fillColor("#000");
      y += 4;
    };""")

# PWS scanning rowH estimate for the fit check
rep("""    const drawWsScanningDetails = () => {
      const rowH = 18;""",
    """    const drawWsScanningDetails = () => {
      const rowH = 24; // minimum-row estimate for the section fit check""")

open(P, "w").write(s)
print("round19 part 2a applied")
