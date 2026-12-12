#!/usr/bin/env python3
"""Round 19 part 2d — VUTM horizontal clock table + Tank UTM tables to
the paragraph font (12pt Geist) with wrapping and growing rows."""
P = "src/lib/pdf/pipeline-report.ts"
s = open(P).read()


def rep(old, new, count=1):
    global s
    n = s.count(old)
    assert n == count, f"expected {count}, found {n}: {old[:90]!r}"
    s = s.replace(old, new)


# ───────────── VUTM horizontal (clock positions) table ─────────────
rep("""        const uHeaderH = 30;
        const uLineH = 8;
        const uMinRowH = 18;
        const uPad = 5;
        const uCellText = (v: unknown): string => String(v ?? "").trim();

        const drawUtmRowsHeader = (headerY: number) => {
          doc.rect(MARGIN, headerY, utmUsableW, uHeaderH).fill(TABLE_HEADER_BG);
          doc.rect(MARGIN, headerY, utmUsableW, uHeaderH).stroke(TABLE_OUTER_BORDER);
          let x = MARGIN;
          doc.font(FONT_BOLD).fontSize(6.5).fillColor(TABLE_HEADER_FG);
          const headers: Array<[string, number]> = [
            ["MOC", uInfoW.moc],
            ["Component\\nType", uInfoW.comp],
            ["Component\\nID", uInfoW.id],
            ["Nominal\\nThickness\\n(mm)", uInfoW.nom],
            ["12 O'clock", uClockW],
            ["3 O'clock", uClockW],
            ["6 O'clock", uClockW],
            ["9 O'clock", uClockW],
            ["Minimum\\nThickness\\n(mm)", uInfoW.min],
          ];
          if (utmShowWallLoss) headers.push(["Wall\\nLoss\\n(%)", uInfoW.wl]);
          for (let i = 0; i < headers.length; i++) {
            const [label, w] = headers[i];
            if (i > 0) doc.moveTo(x, headerY).lineTo(x, headerY + uHeaderH).stroke(TABLE_INNER_BORDER);
            doc.text(label, x + 2, headerY + 3, { width: w - 4, align: "center", lineGap: 0 });
            x += w;
          }
          doc.fillColor("#000");
        };""",
    """        const uMinRowH = 22;
        const uPad = 5;
        const uCellText = (v: unknown): string => String(v ?? "").trim();

        const uHeadDefs: Array<[string, number]> = [
          ["MOC", uInfoW.moc],
          ["Component\\nType", uInfoW.comp],
          ["Component\\nID", uInfoW.id],
          ["Nominal\\nThickness\\n(mm)", uInfoW.nom],
          ["12 O'clock", uClockW],
          ["3 O'clock", uClockW],
          ["6 O'clock", uClockW],
          ["9 O'clock", uClockW],
          ["Minimum\\nThickness\\n(mm)", uInfoW.min],
        ];
        if (utmShowWallLoss) uHeadDefs.push(["Wall\\nLoss\\n(%)", uInfoW.wl]);
        // Header height grows with the wrapped 12pt headings.
        const uHeaderH = Math.max(26, Math.max(...uHeadDefs.map(([t, w]) =>
          wrapPdfCellLines(doc, t, Math.max(14, w - 4), FONT_BOLD, TABLE_BODY_FONT).length)) * TABLE_BODY_LINE_H + 10);

        const drawUtmRowsHeader = (headerY: number) => {
          doc.rect(MARGIN, headerY, utmUsableW, uHeaderH).fill(TABLE_HEADER_BG);
          doc.rect(MARGIN, headerY, utmUsableW, uHeaderH).stroke(TABLE_OUTER_BORDER);
          let x = MARGIN;
          doc.font(FONT_BOLD).fontSize(TABLE_BODY_FONT).fillColor(TABLE_HEADER_FG);
          for (let i = 0; i < uHeadDefs.length; i++) {
            const [label, w] = uHeadDefs[i];
            if (i > 0) doc.moveTo(x, headerY).lineTo(x, headerY + uHeaderH).stroke(TABLE_INNER_BORDER);
            const lines = wrapPdfCellLines(doc, label, Math.max(14, w - 4), FONT_BOLD, TABLE_BODY_FONT);
            let ly = headerY + (uHeaderH - lines.length * TABLE_BODY_LINE_H) / 2 + 1;
            for (const ln of lines) {
              doc.text(ln, x + 2, ly, { width: Math.max(14, w - 4), align: "center", lineGap: 0 });
              ly += TABLE_BODY_LINE_H;
            }
            x += w;
          }
          doc.fillColor("#000");
        };""")

rep("""        for (const row of utmRows) {
          const clkRow = row as VutmClockRow;
          // Readings per clock position — every entered reading, blank
          // slots excluded (never rendered).
          const spotGroups = uClockKeys.map((k) =>
            Array.isArray(clkRow[k])
              ? (clkRow[k] as Array<unknown>).map((s) => uCellText(s))
              : [],
          );
          const cells = spotGroups.map((g) => g.filter((s) => s !== ""));
          const maxLines = Math.max(1, ...cells.map((c) => c.length));
          const rowH = Math.max(uMinRowH, uPad * 2 + maxLines * uLineH);
        if (y + rowH > pageMaxY || (utmRows.length - utmRows.indexOf(row) - 1 === 1 && y + 2 * rowH > pageMaxY)) {
            // Widow rule: the next (last) row would sit alone under the
            // repeated header — move this row over so the continuation page
            // keeps at least two data rows.
            addNewPage();
            drawUtmRowsHeader(MARGIN);
            y = contentTopY + uHeaderH;
          }
          doc.rect(MARGIN, y, utmUsableW, rowH).stroke(TABLE_OUTER_BORDER);
          const infoCells: Array<[string, number, "left" | "center", boolean]> = [
            [uCellText(clkRow.moc), uInfoW.moc, "left", false],
            [uCellText(clkRow.componentType), uInfoW.comp, "left", false],
            [uCellText(clkRow.componentId), uInfoW.id, "left", false],
            [uCellText(clkRow.nominalThickness), uInfoW.nom, "center", false],
          ];
          let cx = MARGIN;
          for (const [text, w, align, bold] of infoCells) {
            doc.moveTo(cx, y).lineTo(cx, y + rowH).stroke(TABLE_INNER_BORDER);
            drawUtmCell(text, cx, y, w, rowH, align, bold, 6.5);
            cx += w;
          }
          for (const lines of cells) {
            doc.moveTo(cx, y).lineTo(cx, y + rowH).stroke(TABLE_INNER_BORDER);
            if (lines.length === 0) {
              drawUtmCell("—", cx, y, uClockW, rowH, "center", false, 6.5);
            } else {
              // One reading per line, vertically centred in the cell.
              doc.font(FONT_REGULAR).fontSize(6.5).fillColor("#000");
              const blockH = lines.length * uLineH;
              let ly = y + Math.max(2, (rowH - blockH) / 2);
              const maxW = uClockW - 6;
              for (const line of lines) {
                let disp = line;
                if (doc.widthOfString(disp) > maxW) {
                  const c = Math.floor((maxW / Math.max(1, doc.widthOfString(disp))) * disp.length);
                  disp = disp.slice(0, Math.max(1, c - 1)) + "…";
                }
                doc.text(disp, cx + 3, ly, { width: maxW, align: "center" });
                ly += uLineH;
              }
              doc.fillColor("#000");
            }
            cx += uClockW;
          }
          doc.moveTo(cx, y).lineTo(cx, y + rowH).stroke(TABLE_INNER_BORDER);
          const minVal = vutmMinOfSpots(spotGroups[0], spotGroups[1], spotGroups[2], spotGroups[3]);
          drawUtmCell(minVal || "—", cx, y, uInfoW.min, rowH, "center", true, 7);
          if (utmShowWallLoss) {
            cx += uInfoW.min;
            doc.moveTo(cx, y).lineTo(cx, y + rowH).stroke(TABLE_INNER_BORDER);
            drawUtmCell(
              vutmWallLossDisplay(vutmWallLossPct(clkRow.nominalThickness, minVal)),
              cx, y, uInfoW.wl, rowH, "center", true, 7,
            );
          }
          doc.fillColor("#000");
          y += rowH;
        }
        if (utmRows.length === 0) {
          doc.font(FONT_REGULAR).fontSize(8).fillColor("#6b7280");
          doc.text("No component measurement rows recorded.", MARGIN, y + 4);
          doc.fillColor("#000");
          y += 18;
        }
        y += 8;
      }

      y += 6;""",
    """        for (const row of utmRows) {
          const clkRow = row as VutmClockRow;
          // Readings per clock position — every entered reading, blank
          // slots excluded (never rendered).
          const spotGroups = uClockKeys.map((k) =>
            Array.isArray(clkRow[k])
              ? (clkRow[k] as Array<unknown>).map((s) => uCellText(s))
              : [],
          );
          const cells = spotGroups.map((g) => g.filter((s) => s !== ""));
          // Wrapped line counts at the paragraph font — the info cells AND
          // every reading line participate in the row height.
          const infoDefs: Array<[string, number]> = [
            [uCellText(clkRow.moc) || "—", uInfoW.moc],
            [uCellText(clkRow.componentType) || "—", uInfoW.comp],
            [uCellText(clkRow.componentId) || "—", uInfoW.id],
            [uCellText(clkRow.nominalThickness) || "—", uInfoW.nom],
          ];
          const infoLines = Math.max(1, ...infoDefs.map(([t, w]) =>
            wrapPdfCellLines(doc, t, Math.max(14, w - 6), FONT_REGULAR, TABLE_BODY_FONT).length));
          const clockLines = cells.map((g) =>
            Math.max(1, g.reduce((n, line) => n + wrapPdfCellLines(doc, line, Math.max(14, uClockW - 6), FONT_REGULAR, TABLE_BODY_FONT).length, 0)));
          const rowH = Math.max(uMinRowH, uPad * 2 + Math.max(infoLines, ...clockLines) * TABLE_BODY_LINE_H);
          if (y + rowH > pageMaxY || (utmRows.length - utmRows.indexOf(row) - 1 === 1 && y + 2 * rowH > pageMaxY)) {
            // Widow rule: the next (last) row would sit alone under the
            // repeated header — move this row over so the continuation page
            // keeps at least two data rows.
            addNewPage();
            drawUtmRowsHeader(MARGIN);
            y = contentTopY + uHeaderH;
          }
          doc.rect(MARGIN, y, utmUsableW, rowH).stroke(TABLE_OUTER_BORDER);
          const infoCells: Array<[string, number, "left" | "center", boolean]> = [
            [uCellText(clkRow.moc), uInfoW.moc, "left", false],
            [uCellText(clkRow.componentType), uInfoW.comp, "left", false],
            [uCellText(clkRow.componentId), uInfoW.id, "left", false],
            [uCellText(clkRow.nominalThickness), uInfoW.nom, "center", false],
          ];
          let cx = MARGIN;
          for (const [text, w, align, bold] of infoCells) {
            doc.moveTo(cx, y).lineTo(cx, y + rowH).stroke(TABLE_INNER_BORDER);
            drawUtmCell(text, cx, y, w, rowH, align, bold);
            cx += w;
          }
          for (const lines of cells) {
            doc.moveTo(cx, y).lineTo(cx, y + rowH).stroke(TABLE_INNER_BORDER);
            if (lines.length === 0) {
              drawUtmCell("—", cx, y, uClockW, rowH, "center", false);
            } else {
              // One reading per line (wrapped), vertically centred in the cell.
              doc.font(FONT_REGULAR).fontSize(TABLE_BODY_FONT).fillColor("#000");
              const wrapped = lines.map((line) => wrapPdfCellLines(doc, line, Math.max(14, uClockW - 6), FONT_REGULAR, TABLE_BODY_FONT)).flat();
              const blockH = wrapped.length * TABLE_BODY_LINE_H;
              let ly = y + Math.max(2, (rowH - blockH) / 2);
              for (const disp of wrapped) {
                doc.text(disp, cx + 3, ly, { width: Math.max(14, uClockW - 6), align: "center" });
                ly += TABLE_BODY_LINE_H;
              }
              doc.fillColor("#000");
            }
            cx += uClockW;
          }
          doc.moveTo(cx, y).lineTo(cx, y + rowH).stroke(TABLE_INNER_BORDER);
          const minVal = vutmMinOfSpots(spotGroups[0], spotGroups[1], spotGroups[2], spotGroups[3]);
          drawUtmCell(minVal || "—", cx, y, uInfoW.min, rowH, "center", true);
          if (utmShowWallLoss) {
            cx += uInfoW.min;
            doc.moveTo(cx, y).lineTo(cx, y + rowH).stroke(TABLE_INNER_BORDER);
            drawUtmCell(
              vutmWallLossDisplay(vutmWallLossPct(clkRow.nominalThickness, minVal)),
              cx, y, uInfoW.wl, rowH, "center", true,
            );
          }
          doc.fillColor("#000");
          y += rowH;
        }
        if (utmRows.length === 0) {
          doc.font(FONT_REGULAR).fontSize(TABLE_BODY_FONT).fillColor("#6b7280");
          doc.text("No component measurement rows recorded.", MARGIN, y + 4);
          doc.fillColor("#000");
          y += 18;
        }
        y += 8;
      }

      y += 6;""")

# ───────────────────────── TANK UTM ─────────────────────────
rep("""    const drawTutmGroupHeader = (title: string) => {
      if (y + tutmRowH > pageMaxY) { y = addNewPage(); }
      doc.rect(MARGIN, y, tutmUsableW, tutmRowH).fill("#f1f4f9");
      doc.rect(MARGIN, y, tutmUsableW, tutmRowH).stroke(TABLE_OUTER_BORDER);
      doc.font(FONT_BOLD).fontSize(10).fillColor(tutmAccent);
      doc.text(title, MARGIN + 4, y + 5, { width: tutmUsableW - 8 });
      doc.fillColor("#000");
      y += tutmRowH;
    };""",
    """    const drawTutmGroupHeader = (title: string) => {
      if (y + tutmRowH > pageMaxY) { y = addNewPage(); }
      doc.rect(MARGIN, y, tutmUsableW, 22).fill("#f1f4f9");
      doc.rect(MARGIN, y, tutmUsableW, 22).stroke(TABLE_OUTER_BORDER);
      doc.font(FONT_BOLD).fontSize(TABLE_BODY_FONT).fillColor(tutmAccent);
      doc.text(title, MARGIN + 4, y + 5, { width: tutmUsableW - 8 });
      doc.fillColor("#000");
      y += 22;
    };""")

rep("""      doc.font(FONT_BOLD).fontSize(10).fillColor("#000");
      doc.text(label, MARGIN + 4, y + 5, { width: tutmLabelW - 8 });
      doc.font(FONT_REGULAR).fontSize(10).fillColor("#000");
      let displayText = value && String(value).trim() ? String(value).trim() : "";
      if (isDate && displayText) {
        try { displayText = new Date(displayText).toISOString().slice(0, 10); } catch {}
      }
      const maxW = tutmValueW - 8;
      if (doc.widthOfString(displayText) > maxW) {
        const charsToKeep = Math.floor((maxW / Math.max(1, doc.widthOfString(displayText))) * displayText.length);
        displayText = displayText.slice(0, Math.max(1, charsToKeep - 1)) + "…";
      }
      doc.text(displayText, MARGIN + tutmLabelW + 4, y + 5, { width: maxW });
      y += tutmRowH;
    };""",
    """      let displayText = value && String(value).trim() ? String(value).trim() : "";
      if (isDate && displayText) {
        try { displayText = new Date(displayText).toISOString().slice(0, 10); } catch {}
      }
      const m = kvRowMetrics(doc, label, displayText, tutmLabelW, tutmValueW);
      if (y + m.rowH > pageMaxY) { y = addNewPage(); }
      drawKvRow(doc, y, tutmLabelW, tutmValueW, m);
      y += m.rowH;
    };""")

rep("""      const pHeaderH = 20;
      const pRowH = 20;
      const pUsable = tutmUsableW;
      const pColWidths = orientation === "landscape"
        ? [170, 80, 130, 120, Math.max(120, pUsable - 170 - 80 - 130 - 120)]
        : [120, 55, 90, 85, Math.max(85, pUsable - 120 - 55 - 90 - 85)];
      const pHeaders = ["Probe", "Probe Angle", "Frequency", "Size", "S.No."];

      if (y + 24 + pHeaderH + pRowH > pageMaxY) { y = addNewPage(); }""",
    """      const pRowH = 22; // minimum-row estimate for the fit checks
      const pUsable = tutmUsableW;
      const pColWidths = orientation === "landscape"
        ? [170, 80, 130, 120, Math.max(120, pUsable - 170 - 80 - 130 - 120)]
        : [120, 55, 90, 85, Math.max(85, pUsable - 120 - 55 - 90 - 85)];
      const pHeaders = ["Probe", "Probe Angle", "Frequency", "Size", "S.No."];
      const realPHeaderH = gridHeaderHeight(doc, pHeaders, pColWidths);

      if (y + 24 + realPHeaderH + pRowH > pageMaxY) { y = addNewPage(); }""")

rep("""      const drawTutmProbeHeader = (headerY: number) => {
        doc.rect(MARGIN, headerY, pUsable, pHeaderH).fill(TABLE_HEADER_BG);
        doc.rect(MARGIN, headerY, pUsable, pHeaderH).stroke(TABLE_OUTER_BORDER);
        let x = MARGIN;
        doc.font(FONT_BOLD).fontSize(7.5).fillColor(TABLE_HEADER_FG);
        for (let i = 0; i < pHeaders.length; i++) {
          if (i > 0) doc.moveTo(x, headerY).lineTo(x, headerY + pHeaderH).stroke(TABLE_INNER_BORDER);
          doc.text(pHeaders[i], x + 2, headerY + 7, { width: pColWidths[i] - 4, align: "center" });
          x += pColWidths[i];
        }
        doc.fillColor("#000");
      };
      drawTutmProbeHeader(y);
      y += pHeaderH;

      for (const probe of tutmProbes) {
        if (y + pRowH > pageMaxY) {
          addNewPage();
          drawTutmProbeHeader(MARGIN);
          y = contentTopY + pHeaderH;
        }
        doc.rect(MARGIN, y, pUsable, pRowH).stroke(TABLE_OUTER_BORDER);
        const cells = [
          "Longitudinal Wave Probe",
          "0°",
          String(probe.frequency ?? ""),
          formatWithUnit(String(probe.probeSize ?? ""), "mm Ø"),
          String(probe.serialNo ?? ""),
        ];
        let cx = MARGIN;
        for (let i = 0; i < pHeaders.length; i++) {
          if (i > 0) doc.moveTo(cx, y).lineTo(cx, y + pRowH).stroke(TABLE_INNER_BORDER);
          doc.font(i === 0 ? FONT_BOLD : FONT_REGULAR).fontSize(7.5).fillColor("#000");
          let disp = String(cells[i] ?? "");
          const maxW = pColWidths[i] - 8;
          if (doc.widthOfString(disp) > maxW) {
            const c = Math.floor((maxW / Math.max(1, doc.widthOfString(disp))) * disp.length);
            disp = disp.slice(0, Math.max(1, c - 1)) + "…";
          }
          doc.text(disp, cx + 4, y + 6, { width: maxW, align: i === 0 ? "left" : "center" });
          cx += pColWidths[i];
        }
        doc.fillColor("#000");
        y += pRowH;
      }
      y += 10;""",
    """      const drawTutmProbeHeader = (headerY: number) => {
        doc.rect(MARGIN, headerY, pUsable, realPHeaderH).fill(TABLE_HEADER_BG);
        doc.rect(MARGIN, headerY, pUsable, realPHeaderH).stroke(TABLE_OUTER_BORDER);
        let x = MARGIN;
        doc.font(FONT_BOLD).fontSize(TABLE_BODY_FONT).fillColor(TABLE_HEADER_FG);
        for (let i = 0; i < pHeaders.length; i++) {
          if (i > 0) doc.moveTo(x, headerY).lineTo(x, headerY + realPHeaderH).stroke(TABLE_INNER_BORDER);
          const lines = wrapPdfCellLines(doc, pHeaders[i], Math.max(14, pColWidths[i] - 4), FONT_BOLD, TABLE_BODY_FONT);
          let ly = headerY + (realPHeaderH - lines.length * TABLE_BODY_LINE_H) / 2 + 1;
          for (const ln of lines) {
            doc.text(ln, x + 2, ly, { width: Math.max(14, pColWidths[i] - 4), align: "center" });
            ly += TABLE_BODY_LINE_H;
          }
          x += pColWidths[i];
        }
        doc.fillColor("#000");
      };
      drawTutmProbeHeader(y);
      y += realPHeaderH;

      for (const probe of tutmProbes) {
        const cells = [
          "Longitudinal Wave Probe",
          "0°",
          String(probe.frequency ?? ""),
          formatWithUnit(String(probe.probeSize ?? ""), "mm Ø"),
          String(probe.serialNo ?? ""),
        ];
        const { linesPer, rowH: rh, lineH } = gridRowMetrics(doc, cells, pColWidths, [0], TABLE_BODY_FONT, 22);
        if (y + rh > pageMaxY) {
          addNewPage();
          drawTutmProbeHeader(MARGIN);
          y = contentTopY + realPHeaderH;
        }
        const aligns: Array<"left" | "center"> = pHeaders.map((_, i) => (i === 0 ? "left" : "center"));
        drawGridRow(doc, linesPer, pColWidths, y, rh, lineH, aligns, [0]);
        y += rh;
      }
      y += 10;""")

# drawTutmCell → wrap version
rep("""      // Generic spot-value renderer: trims, truncates, centres.
      const drawTutmCell = (
        text: string,
        x: number,
        rowY: number,
        w: number,
        rowH: number,
        align: "left" | "center" = "center",
        bold = false,
        fontSize = 7,
      ) => {
        doc.font(bold ? FONT_BOLD : FONT_REGULAR).fontSize(fontSize).fillColor("#000");
        let disp = String(text ?? "").trim();
        const maxW = w - 6;
        if (doc.widthOfString(disp) > maxW) {
          const c = Math.floor((maxW / Math.max(1, doc.widthOfString(disp))) * disp.length);
          disp = disp.slice(0, Math.max(1, c - 1)) + "…";
        }
        doc.text(disp, x + 3, rowY + (rowH - fontSize - 1) / 2 + 1, { width: maxW, align });
        doc.fillColor("#000");
      };""",
    """      // Generic spot-value renderer: paragraph-font cells that WRAP (never
      // truncate) and stay vertically centred in the row.
      const drawTutmCell = (
        text: string,
        x: number,
        rowY: number,
        w: number,
        rowH: number,
        align: "left" | "center" = "center",
        bold = false,
        fontSize = TABLE_BODY_FONT,
      ) => {
        const lines = wrapPdfCellLines(doc, String(text ?? "").trim() || "—", Math.max(14, w - 6), bold ? FONT_BOLD : FONT_REGULAR, fontSize);
        doc.font(bold ? FONT_BOLD : FONT_REGULAR).fontSize(fontSize).fillColor("#000");
        let ly = rowY + (rowH - lines.length * TABLE_BODY_LINE_H) / 2 + 1;
        for (const ln of lines) {
          doc.text(ln, x + 3, ly, { width: Math.max(14, w - 6), align });
          ly += TABLE_BODY_LINE_H;
        }
        doc.fillColor("#000");
      };""")

# t-clock header + loop
rep("""      const tHeaderH = 26;
      const tLineH = 8;
      const tMinRowH = 18;
      const tPad = 5;
      const tCellText = (v: unknown): string => String(v ?? "").trim();

      const drawTutmRowsHeader = (headerY: number) => {
        doc.rect(MARGIN, headerY, tutmUsableW, tHeaderH).fill(TABLE_HEADER_BG);
        doc.rect(MARGIN, headerY, tutmUsableW, tHeaderH).stroke(TABLE_OUTER_BORDER);
        let x = MARGIN;
        doc.font(FONT_BOLD).fontSize(6.5).fillColor(TABLE_HEADER_FG);
        const headers: Array<[string, number]> = [
          ["MOC", tInfoW.moc],
          ["Course / Section", tInfoW.comp],
          ["Plate / Location ID", tInfoW.id],
          ["Nominal\\nThickness\\n(mm)", tInfoW.nom],
          ["12 O'clock", tClockW],
          ["3 O'clock", tClockW],
          ["6 O'clock", tClockW],
          ["9 O'clock", tClockW],
          ["Minimum\\nMeasured\\n(mm)", tInfoW.min],
        ];
        for (let i = 0; i < headers.length; i++) {
          const [label, w] = headers[i];
          if (i > 0) doc.moveTo(x, headerY).lineTo(x, headerY + tHeaderH).stroke(TABLE_INNER_BORDER);
          doc.text(label, x + 2, headerY + 3, { width: w - 4, align: "center", lineGap: 0 });
          x += w;
        }
        doc.fillColor("#000");
      };""",
    """      const tMinRowH = 22;
      const tPad = 5;
      const tCellText = (v: unknown): string => String(v ?? "").trim();

      const tHeadDefs: Array<[string, number]> = [
        ["MOC", tInfoW.moc],
        ["Course / Section", tInfoW.comp],
        ["Plate / Location ID", tInfoW.id],
        ["Nominal\\nThickness\\n(mm)", tInfoW.nom],
        ["12 O'clock", tClockW],
        ["3 O'clock", tClockW],
        ["6 O'clock", tClockW],
        ["9 O'clock", tClockW],
        ["Minimum\\nMeasured\\n(mm)", tInfoW.min],
      ];
      // Header height grows with the wrapped 12pt headings.
      const tHeaderH = Math.max(26, Math.max(...tHeadDefs.map(([t, w]) =>
        wrapPdfCellLines(doc, t, Math.max(14, w - 4), FONT_BOLD, TABLE_BODY_FONT).length)) * TABLE_BODY_LINE_H + 10);

      const drawTutmRowsHeader = (headerY: number) => {
        doc.rect(MARGIN, headerY, tutmUsableW, tHeaderH).fill(TABLE_HEADER_BG);
        doc.rect(MARGIN, headerY, tutmUsableW, tHeaderH).stroke(TABLE_OUTER_BORDER);
        let x = MARGIN;
        doc.font(FONT_BOLD).fontSize(TABLE_BODY_FONT).fillColor(TABLE_HEADER_FG);
        for (let i = 0; i < tHeadDefs.length; i++) {
          const [label, w] = tHeadDefs[i];
          if (i > 0) doc.moveTo(x, headerY).lineTo(x, headerY + tHeaderH).stroke(TABLE_INNER_BORDER);
          const lines = wrapPdfCellLines(doc, label, Math.max(14, w - 4), FONT_BOLD, TABLE_BODY_FONT);
          let ly = headerY + (tHeaderH - lines.length * TABLE_BODY_LINE_H) / 2 + 1;
          for (const ln of lines) {
            doc.text(ln, x + 2, ly, { width: Math.max(14, w - 4), align: "center", lineGap: 0 });
            ly += TABLE_BODY_LINE_H;
          }
          x += w;
        }
        doc.fillColor("#000");
      };""")

rep("""      for (const row of tutmRows) {
        // Readings per clock position — every entered reading, blank
        // slots excluded (never rendered).
        const spotGroups = tClockKeys.map((k) => {
          const v = row[k];
          const arr = Array.isArray(v) ? (v as Array<unknown>).map((s) => tCellText(s)) : [];
          return arr;
        });
        const cells = spotGroups.map((g) => g.filter((s) => s !== ""));
        const maxLines = Math.max(1, ...cells.map((c) => c.length));
        const rowH = Math.max(tMinRowH, tPad * 2 + maxLines * tLineH);
        if (y + rowH > pageMaxY || (tutmRows.length - tutmRows.indexOf(row) - 1 === 1 && y + 2 * rowH > pageMaxY)) {
          // Widow rule: never leave a single data row on a continuation page.
          addNewPage();
          drawTutmRowsHeader(MARGIN);
          y = contentTopY + tHeaderH;
        }
        doc.rect(MARGIN, y, tutmUsableW, rowH).stroke(TABLE_OUTER_BORDER);
        const infoCells: Array<[string, number, "left" | "center", boolean]> = [
          [tCellText(row.moc), tInfoW.moc, "left", false],
          [tCellText(row.componentType), tInfoW.comp, "left", false],
          [tCellText(row.componentId), tInfoW.id, "left", false],
          [tCellText(row.nominalThickness), tInfoW.nom, "center", false],
        ];
        let cx = MARGIN;
        for (const [text, w, align, bold] of infoCells) {
          doc.moveTo(cx, y).lineTo(cx, y + rowH).stroke(TABLE_INNER_BORDER);
          drawTutmCell(text, cx, y, w, rowH, align, bold, 6.5);
          cx += w;
        }
        for (const lines of cells) {
          doc.moveTo(cx, y).lineTo(cx, y + rowH).stroke(TABLE_INNER_BORDER);
          if (lines.length === 0) {
            drawTutmCell("—", cx, y, tClockW, rowH, "center", false, 6.5);
          } else {
            // One reading per line, vertically centred in the cell.
            doc.font(FONT_REGULAR).fontSize(6.5).fillColor("#000");
            const blockH = lines.length * tLineH;
            let ly = y + Math.max(2, (rowH - blockH) / 2);
            const maxW = tClockW - 6;
            for (const line of lines) {
              let disp = line;
              if (doc.widthOfString(disp) > maxW) {
                const c = Math.floor((maxW / Math.max(1, doc.widthOfString(disp))) * disp.length);
                disp = disp.slice(0, Math.max(1, c - 1)) + "…";
              }
              doc.text(disp, cx + 3, ly, { width: maxW, align: "center" });
              ly += tLineH;
            }
            doc.fillColor("#000");
          }
          cx += tClockW;
        }
        doc.moveTo(cx, y).lineTo(cx, y + rowH).stroke(TABLE_INNER_BORDER);
        const minVal = vutmMinOfSpots(spotGroups[0], spotGroups[1], spotGroups[2], spotGroups[3]);
        drawTutmCell(minVal || "—", cx, y, tInfoW.min, rowH, "center", true, 7);
        doc.fillColor("#000");
        y += rowH;
      }
      if (tutmRows.length === 0) {
        doc.font(FONT_REGULAR).fontSize(8).fillColor("#6b7280");
        doc.text("No course / plate measurement rows recorded.", MARGIN, y + 4);
        doc.fillColor("#000");
        y += 18;
      }
      y += 8;""",
    """      for (const row of tutmRows) {
        // Readings per clock position — every entered reading, blank
        // slots excluded (never rendered).
        const spotGroups = tClockKeys.map((k) => {
          const v = row[k];
          const arr = Array.isArray(v) ? (v as Array<unknown>).map((s) => tCellText(s)) : [];
          return arr;
        });
        const cells = spotGroups.map((g) => g.filter((s) => s !== ""));
        // Wrapped line counts at the paragraph font — the info cells AND
        // every reading line participate in the row height.
        const infoDefs: Array<[string, number]> = [
          [tCellText(row.moc) || "—", tInfoW.moc],
          [tCellText(row.componentType) || "—", tInfoW.comp],
          [tCellText(row.componentId) || "—", tInfoW.id],
          [tCellText(row.nominalThickness) || "—", tInfoW.nom],
        ];
        const infoLines = Math.max(1, ...infoDefs.map(([t, w]) =>
          wrapPdfCellLines(doc, t, Math.max(14, w - 6), FONT_REGULAR, TABLE_BODY_FONT).length));
        const clockLines = cells.map((g) =>
          Math.max(1, g.reduce((n, line) => n + wrapPdfCellLines(doc, line, Math.max(14, tClockW - 6), FONT_REGULAR, TABLE_BODY_FONT).length, 0)));
        const rowH = Math.max(tMinRowH, tPad * 2 + Math.max(infoLines, ...clockLines) * TABLE_BODY_LINE_H);
        if (y + rowH > pageMaxY || (tutmRows.length - tutmRows.indexOf(row) - 1 === 1 && y + 2 * rowH > pageMaxY)) {
          // Widow rule: never leave a single data row on a continuation page.
          addNewPage();
          drawTutmRowsHeader(MARGIN);
          y = contentTopY + tHeaderH;
        }
        doc.rect(MARGIN, y, tutmUsableW, rowH).stroke(TABLE_OUTER_BORDER);
        const infoCells: Array<[string, number, "left" | "center", boolean]> = [
          [tCellText(row.moc), tInfoW.moc, "left", false],
          [tCellText(row.componentType), tInfoW.comp, "left", false],
          [tCellText(row.componentId), tInfoW.id, "left", false],
          [tCellText(row.nominalThickness), tInfoW.nom, "center", false],
        ];
        let cx = MARGIN;
        for (const [text, w, align, bold] of infoCells) {
          doc.moveTo(cx, y).lineTo(cx, y + rowH).stroke(TABLE_INNER_BORDER);
          drawTutmCell(text, cx, y, w, rowH, align, bold);
          cx += w;
        }
        for (const lines of cells) {
          doc.moveTo(cx, y).lineTo(cx, y + rowH).stroke(TABLE_INNER_BORDER);
          if (lines.length === 0) {
            drawTutmCell("—", cx, y, tClockW, rowH, "center", false);
          } else {
            // One reading per line (wrapped), vertically centred in the cell.
            doc.font(FONT_REGULAR).fontSize(TABLE_BODY_FONT).fillColor("#000");
            const wrapped = lines.map((line) => wrapPdfCellLines(doc, line, Math.max(14, tClockW - 6), FONT_REGULAR, TABLE_BODY_FONT)).flat();
            const blockH = wrapped.length * TABLE_BODY_LINE_H;
            let ly = y + Math.max(2, (rowH - blockH) / 2);
            for (const disp of wrapped) {
              doc.text(disp, cx + 3, ly, { width: Math.max(14, tClockW - 6), align: "center" });
              ly += TABLE_BODY_LINE_H;
            }
            doc.fillColor("#000");
          }
          cx += tClockW;
        }
        doc.moveTo(cx, y).lineTo(cx, y + rowH).stroke(TABLE_INNER_BORDER);
        const minVal = vutmMinOfSpots(spotGroups[0], spotGroups[1], spotGroups[2], spotGroups[3]);
        drawTutmCell(minVal || "—", cx, y, tInfoW.min, rowH, "center", true);
        doc.fillColor("#000");
        y += rowH;
      }
      if (tutmRows.length === 0) {
        doc.font(FONT_REGULAR).fontSize(TABLE_BODY_FONT).fillColor("#6b7280");
        doc.text("No course / plate measurement rows recorded.", MARGIN, y + 4);
        doc.fillColor("#000");
        y += 18;
      }
      y += 8;""")

open(P, "w").write(s)
print("round19 part 2d applied")
