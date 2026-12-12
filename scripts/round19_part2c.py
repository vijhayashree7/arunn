#!/usr/bin/env python3
"""Round 19 part 2c — Vessel + Tank UT Thickness tables to the paragraph
font (12pt Geist) with wrapping and growing rows."""
P = "src/lib/pdf/pipeline-report.ts"
s = open(P).read()


def rep(old, new, count=1):
    global s
    n = s.count(old)
    assert n == count, f"expected {count}, found {n}: {old[:90]!r}"
    s = s.replace(old, new)


# ───────────────────────── VESSEL UTM ─────────────────────────
rep("""    const drawUtmGroupHeader = (title: string) => {
      if (y + utmRowH > pageMaxY) { y = addNewPage(); }
      doc.rect(MARGIN, y, utmUsableW, utmRowH).fill("#f1f4f9");
      doc.rect(MARGIN, y, utmUsableW, utmRowH).stroke(TABLE_OUTER_BORDER);
      doc.font(FONT_BOLD).fontSize(10).fillColor(utmAccent);
      doc.text(title, MARGIN + 4, y + 5, { width: utmUsableW - 8 });
      doc.fillColor("#000");
      y += utmRowH;
    };""",
    """    const drawUtmGroupHeader = (title: string) => {
      if (y + utmRowH > pageMaxY) { y = addNewPage(); }
      doc.rect(MARGIN, y, utmUsableW, 22).fill("#f1f4f9");
      doc.rect(MARGIN, y, utmUsableW, 22).stroke(TABLE_OUTER_BORDER);
      doc.font(FONT_BOLD).fontSize(TABLE_BODY_FONT).fillColor(utmAccent);
      doc.text(title, MARGIN + 4, y + 5, { width: utmUsableW - 8 });
      doc.fillColor("#000");
      y += 22;
    };""")

rep("""      doc.font(FONT_BOLD).fontSize(10).fillColor("#000");
      doc.text(label, MARGIN + 4, y + 5, { width: utmLabelW - 8 });
      doc.font(FONT_REGULAR).fontSize(10).fillColor("#000");
      let displayText = value && String(value).trim() ? String(value).trim() : "";
      if (isDate && displayText) {
        try { displayText = new Date(displayText).toISOString().slice(0, 10); } catch {}
      }
      const maxW = utmValueW - 8;
      if (doc.widthOfString(displayText) > maxW) {
        const charsToKeep = Math.floor((maxW / Math.max(1, doc.widthOfString(displayText))) * displayText.length);
        displayText = displayText.slice(0, Math.max(1, charsToKeep - 1)) + "…";
      }
      doc.text(displayText, MARGIN + utmLabelW + 4, y + 5, { width: maxW });
      y += utmRowH;
    };""",
    """      let displayText = value && String(value).trim() ? String(value).trim() : "";
      if (isDate && displayText) {
        try { displayText = new Date(displayText).toISOString().slice(0, 10); } catch {}
      }
      const m = kvRowMetrics(doc, label, displayText, utmLabelW, utmValueW);
      if (y + m.rowH > pageMaxY) { y = addNewPage(); }
      drawKvRow(doc, y, utmLabelW, utmValueW, m);
      y += m.rowH;
    };""")

# VUTM probe grid
rep("""      const pHeaderH = 20;
      const pRowH = 20;
      const pUsable = utmUsableW;
      const pColWidths = orientation === "landscape"
        ? [170, 80, 130, 120, Math.max(120, pUsable - 170 - 80 - 130 - 120)]
        : [120, 55, 90, 85, Math.max(85, pUsable - 120 - 55 - 90 - 85)];
      const pHeaders = ["Probe", "Probe Angle", "Frequency", "Size", "S.No."];

      if (y + 24 + pHeaderH + pRowH > pageMaxY) { y = addNewPage(); }""",
    """      const pRowH = 22; // minimum-row estimate for the fit checks
      const pUsable = utmUsableW;
      const pColWidths = orientation === "landscape"
        ? [170, 80, 130, 120, Math.max(120, pUsable - 170 - 80 - 130 - 120)]
        : [120, 55, 90, 85, Math.max(85, pUsable - 120 - 55 - 90 - 85)];
      const pHeaders = ["Probe", "Probe Angle", "Frequency", "Size", "S.No."];
      const realPHeaderH = gridHeaderHeight(doc, pHeaders, pColWidths);

      if (y + 24 + realPHeaderH + pRowH > pageMaxY) { y = addNewPage(); }""")

rep("""      const drawUtmProbeHeader = (headerY: number) => {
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
      drawUtmProbeHeader(y);
      y += pHeaderH;

      for (const probe of utmProbes) {
        if (y + pRowH > pageMaxY) {
          addNewPage();
          drawUtmProbeHeader(MARGIN);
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
    """      const drawUtmProbeHeader = (headerY: number) => {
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
      drawUtmProbeHeader(y);
      y += realPHeaderH;

      for (const probe of utmProbes) {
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
          drawUtmProbeHeader(MARGIN);
          y = contentTopY + realPHeaderH;
        }
        const aligns: Array<"left" | "center"> = pHeaders.map((_, i) => (i === 0 ? "left" : "center"));
        drawGridRow(doc, linesPer, pColWidths, y, rh, lineH, aligns, [0]);
        y += rh;
      }
      y += 10;""")

# drawUtmCell → wrap version
rep("""      // Generic spot-value renderer: trims, truncates, centres.
      const drawUtmCell = (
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
      const drawUtmCell = (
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

# ── VUTM vertical (direction) table ──
rep("""        const vHeaderH = 30;
        const vLineH = 8;
        const vMinRowH = 18;
        const vPad = 5;
        const vCellText = (v: unknown): string => String(v ?? "").trim();

        const drawVtmRowsHeader = (headerY: number) => {
          doc.rect(MARGIN, headerY, utmUsableW, vHeaderH).fill(TABLE_HEADER_BG);
          doc.rect(MARGIN, headerY, utmUsableW, vHeaderH).stroke(TABLE_OUTER_BORDER);
          let x = MARGIN;
          doc.font(FONT_BOLD).fontSize(6.5).fillColor(TABLE_HEADER_FG);
          const headers: Array<[string, number]> = [
            ["MOC", vInfoW.moc],
            ["Component\\nType", vInfoW.comp],
            ["Component\\nID", vInfoW.id],
            ["Nominal\\nThickness\\n(mm)", vInfoW.nom],
            ["Direction", vInfoW.dir],
            ["Readings (mm)", vReadW],
            ["Minimum\\nThickness\\n(mm)", vInfoW.min],
          ];
          if (utmShowWallLoss) headers.push(["Wall\\nLoss\\n(%)", vInfoW.wl]);
          for (let i = 0; i < headers.length; i++) {
            const [label, w] = headers[i];
            if (i > 0) doc.moveTo(x, headerY).lineTo(x, headerY + vHeaderH).stroke(TABLE_INNER_BORDER);
            doc.text(label, x + 2, headerY + 3, { width: w - 4, align: "center", lineGap: 0 });
            x += w;
          }
          doc.fillColor("#000");
        };""",
    """        const vMinRowH = 22;
        const vPad = 5;
        const vCellText = (v: unknown): string => String(v ?? "").trim();

        const vHeadDefs: Array<[string, number]> = [
          ["MOC", vInfoW.moc],
          ["Component\\nType", vInfoW.comp],
          ["Component\\nID", vInfoW.id],
          ["Nominal\\nThickness\\n(mm)", vInfoW.nom],
          ["Direction", vInfoW.dir],
          ["Readings (mm)", vReadW],
          ["Minimum\\nThickness\\n(mm)", vInfoW.min],
        ];
        if (utmShowWallLoss) vHeadDefs.push(["Wall\\nLoss\\n(%)", vInfoW.wl]);
        // Header height grows with the wrapped 12pt headings.
        const vHeaderH = Math.max(26, Math.max(...vHeadDefs.map(([t, w]) =>
          wrapPdfCellLines(doc, t, Math.max(14, w - 4), FONT_BOLD, TABLE_BODY_FONT).length)) * TABLE_BODY_LINE_H + 10);

        const drawVtmRowsHeader = (headerY: number) => {
          doc.rect(MARGIN, headerY, utmUsableW, vHeaderH).fill(TABLE_HEADER_BG);
          doc.rect(MARGIN, headerY, utmUsableW, vHeaderH).stroke(TABLE_OUTER_BORDER);
          let x = MARGIN;
          doc.font(FONT_BOLD).fontSize(TABLE_BODY_FONT).fillColor(TABLE_HEADER_FG);
          for (let i = 0; i < vHeadDefs.length; i++) {
            const [label, w] = vHeadDefs[i];
            if (i > 0) doc.moveTo(x, headerY).lineTo(x, headerY + vHeaderH).stroke(TABLE_INNER_BORDER);
            const lines = wrapPdfCellLines(doc, label, Math.max(14, w - 4), FONT_BOLD, TABLE_BODY_FONT);
            let ly = headerY + (vHeaderH - lines.length * TABLE_BODY_LINE_H) / 2 + 1;
            for (const ln of lines) {
              doc.text(ln, x + 2, ly, { width: Math.max(14, w - 4), align: "center", lineGap: 0 });
              ly += TABLE_BODY_LINE_H;
            }
            x += w;
          }
          doc.fillColor("#000");
        };""")

rep("""        for (const row of utmRows) {
          const dirRow = row as VutmDirectionRow;
          const lines = (Array.isArray(dirRow.readings) ? dirRow.readings : [])
            .map((s) => vCellText(s))
            .filter((s) => s !== "");
          const maxLines = Math.max(1, lines.length);
          const rowH = Math.max(vMinRowH, vPad * 2 + maxLines * vLineH);
          if (y + rowH > pageMaxY) {
            addNewPage();
            drawVtmRowsHeader(MARGIN);
            y = contentTopY + vHeaderH;
          }
          doc.rect(MARGIN, y, utmUsableW, rowH).stroke(TABLE_OUTER_BORDER);
          const infoCells: Array<[string, number, "left" | "center", boolean]> = [
            [vCellText(dirRow.moc), vInfoW.moc, "left", false],
            [vCellText(dirRow.componentType), vInfoW.comp, "left", false],
            [vCellText(dirRow.componentId), vInfoW.id, "left", false],
            [vCellText(dirRow.nominalThickness), vInfoW.nom, "center", false],
            [vCellText(dirRow.direction), vInfoW.dir, "center", false],
          ];
          let cx = MARGIN;
          for (const [text, w, align, bold] of infoCells) {
            doc.moveTo(cx, y).lineTo(cx, y + rowH).stroke(TABLE_INNER_BORDER);
            drawUtmCell(text, cx, y, w, rowH, align, bold, 6.5);
            cx += w;
          }
          doc.moveTo(cx, y).lineTo(cx, y + rowH).stroke(TABLE_INNER_BORDER);
          if (lines.length === 0) {
            drawUtmCell("—", cx, y, vReadW, rowH, "center", false, 6.5);
          } else {
            // One reading per line, vertically centred in the cell.
            doc.font(FONT_REGULAR).fontSize(6.5).fillColor("#000");
            const blockH = lines.length * vLineH;
            let ly = y + Math.max(2, (rowH - blockH) / 2);
            const maxW = vReadW - 6;
            for (const line of lines) {
              let disp = line;
              if (doc.widthOfString(disp) > maxW) {
                const c = Math.floor((maxW / Math.max(1, doc.widthOfString(disp))) * disp.length);
                disp = disp.slice(0, Math.max(1, c - 1)) + "…";
              }
              doc.text(disp, cx + 3, ly, { width: maxW, align: "center" });
              ly += vLineH;
            }
            doc.fillColor("#000");
          }
          cx += vReadW;
          doc.moveTo(cx, y).lineTo(cx, y + rowH).stroke(TABLE_INNER_BORDER);
          const minVal = vutmMinOfSpots(
            Array.isArray(dirRow.readings)
              ? (dirRow.readings as Array<unknown>).map((s) => String(s ?? ""))
              : [],
          );
          drawUtmCell(minVal || "—", cx, y, vInfoW.min, rowH, "center", true, 7);
          if (utmShowWallLoss) {
            cx += vInfoW.min;
            doc.moveTo(cx, y).lineTo(cx, y + rowH).stroke(TABLE_INNER_BORDER);
            drawUtmCell(
              vutmWallLossDisplay(vutmWallLossPct(dirRow.nominalThickness, minVal)),
              cx, y, vInfoW.wl, rowH, "center", true, 7,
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
      } else {""",
    """        for (const row of utmRows) {
          const dirRow = row as VutmDirectionRow;
          const lines = (Array.isArray(dirRow.readings) ? dirRow.readings : [])
            .map((s) => vCellText(s))
            .filter((s) => s !== "");
          // Wrapped line counts at the paragraph font — the info cells AND
          // every reading line participate in the row height.
          const infoDefs: Array<[string, number]> = [
            [vCellText(dirRow.moc) || "—", vInfoW.moc],
            [vCellText(dirRow.componentType) || "—", vInfoW.comp],
            [vCellText(dirRow.componentId) || "—", vInfoW.id],
            [vCellText(dirRow.nominalThickness) || "—", vInfoW.nom],
            [vCellText(dirRow.direction) || "—", vInfoW.dir],
          ];
          const infoLines = Math.max(1, ...infoDefs.map(([t, w]) =>
            wrapPdfCellLines(doc, t, Math.max(14, w - 6), FONT_REGULAR, TABLE_BODY_FONT).length));
          const readingLines = Math.max(1, lines.reduce((n, line) =>
            n + wrapPdfCellLines(doc, line, Math.max(14, vReadW - 6), FONT_REGULAR, TABLE_BODY_FONT).length, 0));
          const rowH = Math.max(vMinRowH, vPad * 2 + Math.max(infoLines, readingLines) * TABLE_BODY_LINE_H);
          if (y + rowH > pageMaxY) {
            addNewPage();
            drawVtmRowsHeader(MARGIN);
            y = contentTopY + vHeaderH;
          }
          doc.rect(MARGIN, y, utmUsableW, rowH).stroke(TABLE_OUTER_BORDER);
          const infoCells: Array<[string, number, "left" | "center", boolean]> = [
            [vCellText(dirRow.moc), vInfoW.moc, "left", false],
            [vCellText(dirRow.componentType), vInfoW.comp, "left", false],
            [vCellText(dirRow.componentId), vInfoW.id, "left", false],
            [vCellText(dirRow.nominalThickness), vInfoW.nom, "center", false],
            [vCellText(dirRow.direction), vInfoW.dir, "center", false],
          ];
          let cx = MARGIN;
          for (const [text, w, align, bold] of infoCells) {
            doc.moveTo(cx, y).lineTo(cx, y + rowH).stroke(TABLE_INNER_BORDER);
            drawUtmCell(text, cx, y, w, rowH, align, bold);
            cx += w;
          }
          doc.moveTo(cx, y).lineTo(cx, y + rowH).stroke(TABLE_INNER_BORDER);
          if (lines.length === 0) {
            drawUtmCell("—", cx, y, vReadW, rowH, "center", false);
          } else {
            // One reading per line (wrapped), vertically centred in the cell.
            doc.font(FONT_REGULAR).fontSize(TABLE_BODY_FONT).fillColor("#000");
            const wrapped = lines.map((line) => wrapPdfCellLines(doc, line, Math.max(14, vReadW - 6), FONT_REGULAR, TABLE_BODY_FONT)).flat();
            const blockH = wrapped.length * TABLE_BODY_LINE_H;
            let ly = y + Math.max(2, (rowH - blockH) / 2);
            for (const disp of wrapped) {
              doc.text(disp, cx + 3, ly, { width: Math.max(14, vReadW - 6), align: "center" });
              ly += TABLE_BODY_LINE_H;
            }
            doc.fillColor("#000");
          }
          cx += vReadW;
          doc.moveTo(cx, y).lineTo(cx, y + rowH).stroke(TABLE_INNER_BORDER);
          const minVal = vutmMinOfSpots(
            Array.isArray(dirRow.readings)
              ? (dirRow.readings as Array<unknown>).map((s) => String(s ?? ""))
              : [],
          );
          drawUtmCell(minVal || "—", cx, y, vInfoW.min, rowH, "center", true);
          if (utmShowWallLoss) {
            cx += vInfoW.min;
            doc.moveTo(cx, y).lineTo(cx, y + rowH).stroke(TABLE_INNER_BORDER);
            drawUtmCell(
              vutmWallLossDisplay(vutmWallLossPct(dirRow.nominalThickness, minVal)),
              cx, y, vInfoW.wl, rowH, "center", true,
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
      } else {""")

open(P, "w").write(s)
print("round19 part 2c (VUTM) applied")
