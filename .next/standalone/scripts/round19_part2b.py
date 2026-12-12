#!/usr/bin/env python3
"""Round 19 part 2b — Vessel + Tank Weld Scan tables to the paragraph
font (12pt Geist) with wrapping and growing rows."""
P = "src/lib/pdf/pipeline-report.ts"
s = open(P).read()


def rep(old, new, count=1):
    global s
    n = s.count(old)
    assert n == count, f"expected {count}, found {n}: {old[:90]!r}"
    s = s.replace(old, new)


# ───────────────────────── VESSEL WELD SCAN ─────────────────────────
rep("""    const drawVwsGroupHeader = (title: string) => {
      if (y + vwsRowH > pageMaxY) { y = addNewPage(); }
      doc.rect(MARGIN, y, vwsUsableW, vwsRowH).fill("#f1f4f9");
      doc.rect(MARGIN, y, vwsUsableW, vwsRowH).stroke(TABLE_OUTER_BORDER);
      doc.font(FONT_BOLD).fontSize(10).fillColor(vwsAccent);
      doc.text(title, MARGIN + 4, y + 5, { width: vwsUsableW - 8 });
      doc.fillColor("#000");
      y += vwsRowH;
    };""",
    """    const drawVwsGroupHeader = (title: string) => {
      if (y + vwsRowH > pageMaxY) { y = addNewPage(); }
      doc.rect(MARGIN, y, vwsUsableW, 22).fill("#f1f4f9");
      doc.rect(MARGIN, y, vwsUsableW, 22).stroke(TABLE_OUTER_BORDER);
      doc.font(FONT_BOLD).fontSize(TABLE_BODY_FONT).fillColor(vwsAccent);
      doc.text(title, MARGIN + 4, y + 5, { width: vwsUsableW - 8 });
      doc.fillColor("#000");
      y += 22;
    };""")

rep("""      doc.font(FONT_BOLD).fontSize(10).fillColor("#000");
      doc.text(label, MARGIN + 4, y + 5, { width: vwsLabelW - 8 });
      doc.font(FONT_REGULAR).fontSize(10).fillColor("#000");
      let displayText = value && String(value).trim() ? String(value).trim() : "";
      if (isDate && displayText) {
        try { displayText = new Date(displayText).toISOString().slice(0, 10); } catch {}
      }
      if (!displayText) displayText = "";
      const maxW = vwsValueW - 8;
      // Shrink-to-fit: keep the full calibration-block option visible.
      doc.font(FONT_REGULAR).fontSize(10);
      let dvSize = 10;
      while (displayText && dvSize > 6.5 && doc.widthOfString(displayText) > maxW) {
        dvSize -= 0.4;
        doc.fontSize(dvSize);
      }
      if (doc.widthOfString(displayText) > maxW) {
        const charsToKeep = Math.floor((maxW / Math.max(1, doc.widthOfString(displayText))) * displayText.length);
        displayText = displayText.slice(0, Math.max(1, charsToKeep - 1)) + "…";
      }
      doc.text(displayText, MARGIN + vwsLabelW + 4, y + 5, { width: maxW, lineBreak: false });
      doc.fontSize(10);
      y += vwsRowH;
    };""",
    """      let displayText = value && String(value).trim() ? String(value).trim() : "";
      if (isDate && displayText) {
        try { displayText = new Date(displayText).toISOString().slice(0, 10); } catch {}
      }
      // Paragraph-font cells that WRAP — long option names stay fully
      // visible across lines instead of being shrunk or truncated.
      const m = kvRowMetrics(doc, label, displayText, vwsLabelW, vwsValueW);
      if (y + m.rowH > pageMaxY) { y = addNewPage(); }
      drawKvRow(doc, y, vwsLabelW, vwsValueW, m);
      y += m.rowH;
    };""")

rep("""      const pHeaderH = 22;
      const pRowH = 20;
      const pUsable = pageW - 2 * MARGIN;
      const pColWidths = orientation === "landscape"
        ? [170, 80, 130, 130, Math.max(120, pUsable - 170 - 80 - 130 - 130)]
        : [130, 65, 95, 95, Math.max(90, pUsable - 130 - 65 - 95 - 95)];
      const pHeaders = ["Probe", "Probe Angle", "Frequency", "Probe Size", "Serial Number"];

      if (y + 24 + pHeaderH + pRowH > pageMaxY) { y = addNewPage(); }""",
    """      const pRowH = 22; // minimum-row estimate for the fit checks
      const pUsable = pageW - 2 * MARGIN;
      const pColWidths = orientation === "landscape"
        ? [170, 80, 130, 130, Math.max(120, pUsable - 170 - 80 - 130 - 130)]
        : [130, 65, 95, 95, Math.max(90, pUsable - 130 - 65 - 95 - 95)];
      const pHeaders = ["Probe", "Probe Angle", "Frequency", "Probe Size", "Serial Number"];
      const realPHeaderH = gridHeaderHeight(doc, pHeaders, pColWidths);

      if (y + 24 + realPHeaderH + pRowH > pageMaxY) { y = addNewPage(); }""", count=2)

rep("""      const drawProbeHeader = (headerY: number) => {
        doc.rect(MARGIN, headerY, pUsable, pHeaderH).fill(TABLE_HEADER_BG);
        doc.rect(MARGIN, headerY, pUsable, pHeaderH).stroke(TABLE_OUTER_BORDER);
        let x = MARGIN;
        doc.font(FONT_BOLD).fontSize(7.5).fillColor(TABLE_HEADER_FG);
        for (let i = 0; i < pHeaders.length; i++) {
          if (i > 0) doc.moveTo(x, headerY).lineTo(x, headerY + pHeaderH).stroke(TABLE_INNER_BORDER);
          doc.text(pHeaders[i], x + 2, headerY + 8, { width: pColWidths[i] - 4, align: "center" });
          x += pColWidths[i];
        }
        doc.fillColor("#000");
      };
      drawProbeHeader(y);
      y += pHeaderH;

      for (const probe of vwsProbes) {
        if (y + pRowH > pageMaxY) {
          addNewPage();
          drawProbeHeader(MARGIN);
          y = contentTopY + pHeaderH;
        }
        doc.rect(MARGIN, y, pUsable, pRowH).stroke(TABLE_OUTER_BORDER);
        const cells = [
          probe.probeType === "Longitudinal Wave" ? "Longitudinal Wave Probe" : "Shear Wave Probe",
          probe.probeAngle ?? "",
          formatWithUnit(probe.frequency ?? "", "MHz"),
          probe.probeSize ?? "",
          probe.serialNo ?? "",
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
    """      const drawProbeHeader = (headerY: number) => {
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
      drawProbeHeader(y);
      y += realPHeaderH;

      for (const probe of vwsProbes) {
        const cells = [
          probe.probeType === "Longitudinal Wave" ? "Longitudinal Wave Probe" : "Shear Wave Probe",
          probe.probeAngle ?? "",
          formatWithUnit(probe.frequency ?? "", "MHz"),
          probe.probeSize ?? "",
          probe.serialNo ?? "",
        ];
        const { linesPer, rowH: rh, lineH } = gridRowMetrics(doc, cells, pColWidths, [0], TABLE_BODY_FONT, 22);
        if (y + rh > pageMaxY) {
          addNewPage();
          drawProbeHeader(MARGIN);
          y = contentTopY + realPHeaderH;
        }
        const aligns: Array<"left" | "center"> = pHeaders.map((_, i) => (i === 0 ? "left" : "center"));
        drawGridRow(doc, linesPer, pColWidths, y, rh, lineH, aligns, [0]);
        y += rh;
      }
      y += 10;""")

rep("""      const dHeaderH = 30;
      const dRowH = 30;""",
    """      const dRowH = 30; // minimum-row estimate for the fit checks""", count=2)

rep("""      if (y + (vwsObs.length > 0 ? 24 + dHeaderH + dRowH : 56) > pageMaxY) { y = addNewPage(); }""",
    """      const realDHeaderH = gridHeaderHeight(doc, dHeaders, dColWidths);
      if (y + (vwsObs.length > 0 ? 24 + realDHeaderH + dRowH : 56) > pageMaxY) { y = addNewPage(); }""")

rep("""      const drawDetailsHeader = (headerY: number) => {
        doc.rect(MARGIN, headerY, dUsable, dHeaderH).fill(TABLE_HEADER_BG);
        doc.rect(MARGIN, headerY, dUsable, dHeaderH).stroke(TABLE_OUTER_BORDER);
        let x = MARGIN;
        doc.font(FONT_BOLD).fontSize(7).fillColor(TABLE_HEADER_FG);
        for (let i = 0; i < dHeaders.length; i++) {
          if (i > 0) doc.moveTo(x, headerY).lineTo(x, headerY + dHeaderH).stroke(TABLE_INNER_BORDER);
          doc.text(dHeaders[i], x + 2, headerY + 8, { width: dColWidths[i] - 4, align: "center" });
          x += dColWidths[i];
        }
        doc.fillColor("#000");
      };
      if (vwsObs.length > 0) {
        drawDetailsHeader(y);
        y += dHeaderH;
      }""",
    """      const drawDetailsHeader = (headerY: number) => {
        doc.rect(MARGIN, headerY, dUsable, realDHeaderH).fill(TABLE_HEADER_BG);
        doc.rect(MARGIN, headerY, dUsable, realDHeaderH).stroke(TABLE_OUTER_BORDER);
        let x = MARGIN;
        doc.font(FONT_BOLD).fontSize(TABLE_BODY_FONT).fillColor(TABLE_HEADER_FG);
        for (let i = 0; i < dHeaders.length; i++) {
          if (i > 0) doc.moveTo(x, headerY).lineTo(x, headerY + realDHeaderH).stroke(TABLE_INNER_BORDER);
          const lines = dHeaders[i].split("\\n").flatMap((seg) => wrapPdfCellLines(doc, seg, Math.max(14, dColWidths[i] - 4), FONT_BOLD, TABLE_BODY_FONT));
          let ly = headerY + (realDHeaderH - lines.length * TABLE_BODY_LINE_H) / 2 + 1;
          for (const ln of lines) {
            doc.text(ln, x + 2, ly, { width: Math.max(14, dColWidths[i] - 4), align: "center" });
            ly += TABLE_BODY_LINE_H;
          }
          x += dColWidths[i];
        }
        doc.fillColor("#000");
      };
      if (vwsObs.length > 0) {
        drawDetailsHeader(y);
        y += realDHeaderH;
      }""")

rep("""      for (let ri = 0; ri < vwsObs.length; ri++) {
        const obs = vwsObs[ri];
        // Widow rule: break before this row when the next row would
        // otherwise sit ALONE under the repeated header on the next page —
        // no continuation page holds just one data row.
        const rowsAfter = vwsObs.length - ri - 1;
        const widowBreak = rowsAfter === 1 && y + 2 * dRowH > pageMaxY;
        if (y + dRowH > pageMaxY || widowBreak) {
          // New page: repeat the table header so multi-page tables stay
          // readable, then continue with the current row.
          addNewPage();
          drawDetailsHeader(MARGIN);
          y = contentTopY + dHeaderH;
        }
        doc.rect(MARGIN, y, dUsable, dRowH).stroke(TABLE_OUTER_BORDER);
        const cells: string[] = [
          String(ri + 1),
          obs.component ?? "",
          obs.plateWeldId ?? "",
          obs.weldDimension ?? "",
          obs.probeAngle ?? "",
          formatWithUnit(obs.probeFrequency ?? "", "MHz"),
          obs.observationResult ?? "",
        ];
        let cx = MARGIN;
        for (let i = 0; i < dHeaders.length; i++) {
          if (i > 0) doc.moveTo(cx, y).lineTo(cx, y + dRowH).stroke(TABLE_INNER_BORDER);
          doc.font(i === 0 ? FONT_BOLD : FONT_REGULAR).fontSize(7).fillColor("#000");
          let disp = String(cells[i] ?? "");
          const maxW = dColWidths[i] - 8;
          if (doc.widthOfString(disp) > maxW) {
            const c = Math.floor((maxW / Math.max(1, doc.widthOfString(disp))) * disp.length);
            disp = disp.slice(0, Math.max(1, c - 1)) + "…";
          }
          doc.text(disp, cx + 4, y + 5, { width: maxW, align: i === 0 ? "center" : "left" });
          cx += dColWidths[i];
        }
        doc.fillColor("#000");
        y += dRowH;
      }
      if (vwsObs.length === 0) {
        doc.font(FONT_REGULAR).fontSize(10).fillColor("#6b7280");""",
    """      for (let ri = 0; ri < vwsObs.length; ri++) {
        const obs = vwsObs[ri];
        const cells: string[] = [
          String(ri + 1),
          obs.component ?? "",
          obs.plateWeldId ?? "",
          obs.weldDimension ?? "",
          obs.probeAngle ?? "",
          formatWithUnit(obs.probeFrequency ?? "", "MHz"),
          obs.observationResult ?? "",
        ];
        const { linesPer, rowH: rh, lineH } = gridRowMetrics(doc, cells, dColWidths, [0], TABLE_BODY_FONT, 26);
        // Widow rule: a continuation page never holds a single data row.
        const rowsAfter = vwsObs.length - ri - 1;
        const widowBreak = rowsAfter === 1 && y + 2 * rh > pageMaxY;
        if (y + rh > pageMaxY || widowBreak) {
          addNewPage();
          drawDetailsHeader(MARGIN);
          y = contentTopY + realDHeaderH;
        }
        const aligns: Array<"left" | "center"> = dHeaders.map((_, i) => (i === 0 ? "center" : "left"));
        drawGridRow(doc, linesPer, dColWidths, y, rh, lineH, aligns, [0]);
        y += rh;
      }
      if (vwsObs.length === 0) {
        doc.font(FONT_REGULAR).fontSize(TABLE_BODY_FONT).fillColor("#6b7280");""")

# ───────────────────────── TANK WELD SCAN ─────────────────────────
rep("""    const drawTwsGroupHeader = (title: string) => {
      if (y + twsRowH > pageMaxY) { y = addNewPage(); }
      doc.rect(MARGIN, y, twsUsableW, twsRowH).fill("#f1f4f9");
      doc.rect(MARGIN, y, twsUsableW, twsRowH).stroke(TABLE_OUTER_BORDER);
      doc.font(FONT_BOLD).fontSize(10).fillColor(twsAccent);
      doc.text(title, MARGIN + 4, y + 5, { width: twsUsableW - 8 });
      doc.fillColor("#000");
      y += twsRowH;
    };""",
    """    const drawTwsGroupHeader = (title: string) => {
      if (y + twsRowH > pageMaxY) { y = addNewPage(); }
      doc.rect(MARGIN, y, twsUsableW, 22).fill("#f1f4f9");
      doc.rect(MARGIN, y, twsUsableW, 22).stroke(TABLE_OUTER_BORDER);
      doc.font(FONT_BOLD).fontSize(TABLE_BODY_FONT).fillColor(twsAccent);
      doc.text(title, MARGIN + 4, y + 5, { width: twsUsableW - 8 });
      doc.fillColor("#000");
      y += 22;
    };""")

rep("""      doc.font(FONT_BOLD).fontSize(10).fillColor("#000");
      doc.text(label, MARGIN + 4, y + 5, { width: twsLabelW - 8 });
      doc.font(FONT_REGULAR).fontSize(10).fillColor("#000");
      let displayText = value && String(value).trim() ? String(value).trim() : "";
      if (isDate && displayText) {
        try { displayText = new Date(displayText).toISOString().slice(0, 10); } catch {}
      }
      if (!displayText) displayText = "";
      const maxW = twsValueW - 8;
      if (doc.widthOfString(displayText) > maxW) {
        const charsToKeep = Math.floor((maxW / Math.max(1, doc.widthOfString(displayText))) * displayText.length);
        displayText = displayText.slice(0, Math.max(1, charsToKeep - 1)) + "…";
      }
      doc.text(displayText, MARGIN + twsLabelW + 4, y + 5, { width: maxW });
      y += twsRowH;
    };""",
    """      let displayText = value && String(value).trim() ? String(value).trim() : "";
      if (isDate && displayText) {
        try { displayText = new Date(displayText).toISOString().slice(0, 10); } catch {}
      }
      // Paragraph-font cells that WRAP — long option names stay fully
      // visible across lines instead of being shrunk or truncated.
      const m = kvRowMetrics(doc, label, displayText, twsLabelW, twsValueW);
      if (y + m.rowH > pageMaxY) { y = addNewPage(); }
      drawKvRow(doc, y, twsLabelW, twsValueW, m);
      y += m.rowH;
    };""")


rep("""      const drawTwsProbeHeader = (headerY: number) => {
        doc.rect(MARGIN, headerY, pUsable, pHeaderH).fill(TABLE_HEADER_BG);
        doc.rect(MARGIN, headerY, pUsable, pHeaderH).stroke(TABLE_OUTER_BORDER);
        let x = MARGIN;
        doc.font(FONT_BOLD).fontSize(7.5).fillColor(TABLE_HEADER_FG);
        for (let i = 0; i < pHeaders.length; i++) {
          if (i > 0) doc.moveTo(x, headerY).lineTo(x, headerY + pHeaderH).stroke(TABLE_INNER_BORDER);
          doc.text(pHeaders[i], x + 2, headerY + 8, { width: pColWidths[i] - 4, align: "center" });
          x += pColWidths[i];
        }
        doc.fillColor("#000");
      };
      drawTwsProbeHeader(y);
      y += pHeaderH;

      for (const probe of twsProbes) {
        if (y + pRowH > pageMaxY) {
          addNewPage();
          drawTwsProbeHeader(MARGIN);
          y = contentTopY + pHeaderH;
        }
        doc.rect(MARGIN, y, pUsable, pRowH).stroke(TABLE_OUTER_BORDER);
        const cells = [
          probe.probeType === "Longitudinal Wave" ? "Longitudinal Wave Probe" : "Shear Wave Probe",
          probe.probeAngle ?? "",
          formatWithUnit(probe.frequency ?? "", "MHz"),
          probe.probeSize ?? "",
          probe.serialNo ?? "",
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
    """      const drawTwsProbeHeader = (headerY: number) => {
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
      drawTwsProbeHeader(y);
      y += realPHeaderH;

      for (const probe of twsProbes) {
        const cells = [
          probe.probeType === "Longitudinal Wave" ? "Longitudinal Wave Probe" : "Shear Wave Probe",
          probe.probeAngle ?? "",
          formatWithUnit(probe.frequency ?? "", "MHz"),
          probe.probeSize ?? "",
          probe.serialNo ?? "",
        ];
        const { linesPer, rowH: rh, lineH } = gridRowMetrics(doc, cells, pColWidths, [0], TABLE_BODY_FONT, 22);
        if (y + rh > pageMaxY) {
          addNewPage();
          drawTwsProbeHeader(MARGIN);
          y = contentTopY + realPHeaderH;
        }
        const aligns: Array<"left" | "center"> = pHeaders.map((_, i) => (i === 0 ? "left" : "center"));
        drawGridRow(doc, linesPer, pColWidths, y, rh, lineH, aligns, [0]);
        y += rh;
      }
      y += 10;""")


rep("""      const drawTwsDetailsHeader = (headerY: number) => {
        doc.rect(MARGIN, headerY, dUsable, dHeaderH).fill(TABLE_HEADER_BG);
        doc.rect(MARGIN, headerY, dUsable, dHeaderH).stroke(TABLE_OUTER_BORDER);
        let x = MARGIN;
        doc.font(FONT_BOLD).fontSize(7).fillColor(TABLE_HEADER_FG);
        for (let i = 0; i < dHeaders.length; i++) {
          if (i > 0) doc.moveTo(x, headerY).lineTo(x, headerY + dHeaderH).stroke(TABLE_INNER_BORDER);
          doc.text(dHeaders[i], x + 2, headerY + 8, { width: dColWidths[i] - 4, align: "center" });
          x += dColWidths[i];
        }
        doc.fillColor("#000");
      };
      if (twsObs.length > 0) {
        drawTwsDetailsHeader(y);
        y += dHeaderH;
      }""",
    """      const drawTwsDetailsHeader = (headerY: number) => {
        doc.rect(MARGIN, headerY, dUsable, realDHeaderH).fill(TABLE_HEADER_BG);
        doc.rect(MARGIN, headerY, dUsable, realDHeaderH).stroke(TABLE_OUTER_BORDER);
        let x = MARGIN;
        doc.font(FONT_BOLD).fontSize(TABLE_BODY_FONT).fillColor(TABLE_HEADER_FG);
        for (let i = 0; i < dHeaders.length; i++) {
          if (i > 0) doc.moveTo(x, headerY).lineTo(x, headerY + realDHeaderH).stroke(TABLE_INNER_BORDER);
          const lines = dHeaders[i].split("\\n").flatMap((seg) => wrapPdfCellLines(doc, seg, Math.max(14, dColWidths[i] - 4), FONT_BOLD, TABLE_BODY_FONT));
          let ly = headerY + (realDHeaderH - lines.length * TABLE_BODY_LINE_H) / 2 + 1;
          for (const ln of lines) {
            doc.text(ln, x + 2, ly, { width: Math.max(14, dColWidths[i] - 4), align: "center" });
            ly += TABLE_BODY_LINE_H;
          }
          x += dColWidths[i];
        }
        doc.fillColor("#000");
      };
      if (twsObs.length > 0) {
        drawTwsDetailsHeader(y);
        y += realDHeaderH;
      }""")

rep("""      for (let ri = 0; ri < twsObs.length; ri++) {
        const obs = twsObs[ri];
        // Widow rule (same as the Vessel table): never leave one data row
        // alone on a continuation page.
        const rowsAfter = twsObs.length - ri - 1;
        const widowBreak = rowsAfter === 1 && y + 2 * dRowH > pageMaxY;
        if (y + dRowH > pageMaxY || widowBreak) {
          addNewPage();
          drawTwsDetailsHeader(MARGIN);
          y = contentTopY + dHeaderH;
        }
        doc.rect(MARGIN, y, dUsable, dRowH).stroke(TABLE_OUTER_BORDER);
        const cells: string[] = [
          String(ri + 1),
          obs.component ?? "",
          obs.plateWeldId ?? "",
          obs.weldDimension ?? "",
          obs.probeAngle ?? "",
          formatWithUnit(obs.probeFrequency ?? "", "MHz"),
          obs.observationResult ?? "",
        ];
        let cx = MARGIN;
        for (let i = 0; i < dHeaders.length; i++) {
          if (i > 0) doc.moveTo(cx, y).lineTo(cx, y + dRowH).stroke(TABLE_INNER_BORDER);
          doc.font(i === 0 ? FONT_BOLD : FONT_REGULAR).fontSize(7).fillColor("#000");
          let disp = String(cells[i] ?? "");
          const maxW = dColWidths[i] - 8;
          if (doc.widthOfString(disp) > maxW) {
            const c = Math.floor((maxW / Math.max(1, doc.widthOfString(disp))) * disp.length);
            disp = disp.slice(0, Math.max(1, c - 1)) + "…";
          }
          doc.text(disp, cx + 4, y + 5, { width: maxW, align: i === 0 ? "center" : "left" });
          cx += dColWidths[i];
        }
        doc.fillColor("#000");
        y += dRowH;
      }
      if (twsObs.length === 0) {
        doc.font(FONT_REGULAR).fontSize(10).fillColor("#6b7280");""",
    """      for (let ri = 0; ri < twsObs.length; ri++) {
        const obs = twsObs[ri];
        const cells: string[] = [
          String(ri + 1),
          obs.component ?? "",
          obs.plateWeldId ?? "",
          obs.weldDimension ?? "",
          obs.probeAngle ?? "",
          formatWithUnit(obs.probeFrequency ?? "", "MHz"),
          obs.observationResult ?? "",
        ];
        const { linesPer, rowH: rh, lineH } = gridRowMetrics(doc, cells, dColWidths, [0], TABLE_BODY_FONT, 26);
        // Widow rule: a continuation page never holds a single data row.
        const rowsAfter = twsObs.length - ri - 1;
        const widowBreak = rowsAfter === 1 && y + 2 * rh > pageMaxY;
        if (y + rh > pageMaxY || widowBreak) {
          addNewPage();
          drawTwsDetailsHeader(MARGIN);
          y = contentTopY + realDHeaderH;
        }
        const aligns: Array<"left" | "center"> = dHeaders.map((_, i) => (i === 0 ? "center" : "left"));
        drawGridRow(doc, linesPer, dColWidths, y, rh, lineH, aligns, [0]);
        y += rh;
      }
      if (twsObs.length === 0) {
        doc.font(FONT_REGULAR).fontSize(TABLE_BODY_FONT).fillColor("#6b7280");""")

open(P, "w").write(s)
print("round19 part 2b (VWS/TWS) applied")
