# Adds the RLE (Remaining Life Evaluation) module to the pipeline PDF:
#   1. hardness-form / hardness-layout imports
#   2. renderRleHardnessBody() — the fifth section's tables (reusing the
#      Hardness Testing module's tables verbatim)
#   3. the RLE body dispatch branch (4 Vessel renderers + 5 galleries)
#   4. the shared gallery gate excludes RLE
# Run from the repo root:  python3 scripts/rle-pdf-edits.py
p = "src/lib/pdf/pipeline-report.ts"
s = open(p).read()

# ─── 1. IMPORTS ───
old = 'import { fmtMeasurement } from "@/lib/measurement-utils";'
new = '''import { fmtMeasurement } from "@/lib/measurement-utils";
import {
  HARDNESS_CUSTOM_SENTINEL,
  HARDNESS_MEASUREMENT_COLUMNS,
  hardnessColumnAverage,
  hardnessInstrumentType,
  hardnessUnit,
  type HardnessResultGroup,
  type HardnessFormState,
} from "@/lib/hardness-form";
import { matrixWidths, TABLE as HARDNESS_TABLE, FONTS as HARDNESS_FONTS } from "@/lib/hardness-layout";'''
assert s.count(old) == 1, "import anchor"
s = s.replace(old, new)

# ─── 2. renderRleHardnessBody — inserted before renderPhotosGallery ───
RENDERER = r'''
// ─── RLE — HARDNESS TESTING BODY (the fifth RLE section) ───
// Reuses the Hardness Testing module's tables VERBATIM: the two-column
// "Hardness Testing Parameters" rows (Instrument Make & Model / Sl. No. /
// Type of Instrument) and the "Hardness Testing Details" block (summary
// info rows + the joint readings matrix with the five measurement columns,
// ONE joint-level Accept / Reject result spanning the joint's rows and the
// auto-computed Average row). Rendered with THIS generator's table helpers
// (drawDptProcedureTable + the light-blue matrix style) so page flow,
// fonts and borders match the surrounding RLE sections. The data comes
// from the report's rleHardnessData JSON blob (the editor persists it).
const renderRleHardnessBody = () => {
    startBodyOnFreshPage(160);

    const rleHardBranch = makeTocBranch("Hardness Testing");
    currentTestBranch = rleHardBranch;

    // The hardness section data — a missing or malformed blob falls back to
    // the blank shape (empty fields, one joint group with one blank reading
    // row); the section never breaks the PDF.
    let hard: {
      instrument: { makeModel: string; slNo: string; type: string; typeCustom: string };
      summary: { moc: string; acceptanceCriteria: string; acceptanceValue: string; unit: string; unitCustom: string };
      resultGroups: HardnessResultGroup[];
    } = {
      instrument: { makeModel: "", slNo: "", type: "", typeCustom: "" },
      summary: { moc: "", acceptanceCriteria: "", acceptanceValue: "", unit: "", unitCustom: "" },
      resultGroups: [],
    };
    try {
      const rawJson = (report as any).rleHardnessData;
      if (typeof rawJson === "string" && rawJson.trim() !== "") {
        const raw = JSON.parse(rawJson);
        if (raw && (raw.instrument || raw.summary || Array.isArray(raw.resultGroups))) {
          hard = {
            instrument: {
              makeModel: String(raw.instrument?.makeModel ?? ""),
              slNo: String(raw.instrument?.slNo ?? ""),
              type: String(raw.instrument?.type ?? ""),
              typeCustom: String(raw.instrument?.typeCustom ?? ""),
            },
            summary: {
              moc: String(raw.summary?.moc ?? ""),
              acceptanceCriteria: String(raw.summary?.acceptanceCriteria ?? ""),
              acceptanceValue: String(raw.summary?.acceptanceValue ?? ""),
              unit: String(raw.summary?.unit ?? ""),
              unitCustom: String(raw.summary?.unitCustom ?? ""),
            },
            resultGroups: Array.isArray(raw.resultGroups) ? raw.resultGroups : [],
          };
        }
      }
    } catch { /* malformed JSON → blank section */ }

    // ─── 5a. HARDNESS TESTING PARAMETERS (the Instrument Used table) ───
    {
      const paramRows: Array<[string, string | null]> = [
        ["Instrument Make & Model", hard.instrument.makeModel],
        ["Instrument Sl. No.", hard.instrument.slNo],
        ["Type of Instrument", hardnessInstrumentType(hard as unknown as HardnessFormState)],
      ];
      y = drawDptProcedureTable(
        doc, paramRows,
        `${rleHardBranch.sub("Hardness Testing Parameters")} Hardness Testing Parameters`,
        DPT_ACCENT, y, pageW, pageMaxY, addNewPage, { fontSize: FONT_SIZE_BODY },
      );
      y += 8;
    }

    // ─── 5b. HARDNESS TESTING DETAILS ───
    // Summary info rows (MOC / Acceptance Criteria / Value), then the joint
    // readings matrix — the EXACT column set of the Hardness Testing
    // module: Sl.No. | Description | Joint No. | Parent Metal-1 | HAZ-1 |
    // Weld | HAZ-2 | Parent Metal-2 | Result (+ auto Average row).
    const rleUnitStr = hardnessUnit(hard as unknown as HardnessFormState);
    {
      const valueStr = [hard.summary.acceptanceValue, rleUnitStr].filter(Boolean).join(" ");
      const summaryRows: Array<[string, string | null]> = [
        ["MOC", hard.summary.moc],
        ["Acceptance Criteria", hard.summary.acceptanceCriteria],
        ["Value", valueStr || null],
      ];
      y = drawDptProcedureTable(
        doc, summaryRows,
        `${rleHardBranch.sub("Hardness Testing Details")} Hardness Testing Details`,
        DPT_ACCENT, y, pageW, pageMaxY, addNewPage, { fontSize: FONT_SIZE_BODY },
      );
      y += 4;
    }

    // The readings matrix — same layout constants as the Hardness Testing
    // PDF (hardness-layout.ts: column widths, row heights, fonts).
    if (hard.resultGroups.length > 0) {
      const usable = pageW - 2 * MARGIN;
      const { widths, measW } = matrixWidths(usable);
      const idW = widths[0];
      const descW = widths[1];
      const jointW = widths[2];
      const resultW2 = widths[widths.length - 1];
      const matFontSz = HARDNESS_FONTS.table;      // 12 — same as the module
      const matLineH = HARDNESS_FONTS.cellLineH;   // 13
      const matPad = HARDNESS_TABLE.cellPad;       // 5
      const unitSuffix = rleUnitStr ? ` (${rleUnitStr})` : "";
      const headers = [
        "Sl.No.", "Description", "Joint No.",
        ...HARDNESS_MEASUREMENT_COLUMNS.map((c) => `${c.label}${unitSuffix}`),
        "Result",
      ];
      const headFontSize = HARDNESS_FONTS.matrixHead;       // 9
      const headLineH = HARDNESS_FONTS.matrixHeadLineH;     // 11
      const headH = Math.max(
        HARDNESS_TABLE.matrixMinRowH,
        Math.max(...headers.map((h, c) =>
          wrapPdfCellLines(doc, h, widths[c] - 2 * matPad, TABLE_FONT_BOLD, headFontSize).length,
        )) * headLineH + 2 * matPad,
      );
      const freshPageAvail = pageMaxY - contentTopY;

      const drawMatrixHeaderRow = (): void => {
        let x = MARGIN;
        for (let c = 0; c < headers.length; c++) {
          doc.rect(x, y, widths[c], headH).fillAndStroke(DPT_LABEL_BG, TABLE_OUTER_BORDER);
          doc.font(TABLE_FONT_BOLD).fontSize(headFontSize).fillColor("#000");
          const hs = wrapPdfCellLines(doc, headers[c], widths[c] - 2 * matPad, TABLE_FONT_BOLD, headFontSize);
          let hy = y + (headH - hs.length * headLineH) / 2 + 1;
          for (const ln of hs) {
            doc.text(ln, x + matPad, hy, { width: widths[c] - 2 * matPad, align: "center", lineBreak: false });
            hy += headLineH;
          }
          x += widths[c];
        }
        doc.fillColor("#000");
        y += headH;
      };

      const rowHeightOf = (row: { values: Record<string, string> }): number => {
        const measLines = HARDNESS_MEASUREMENT_COLUMNS.map((c) =>
          wrapPdfCellLines(doc, row.values[c.key] ?? "", measW - 2 * matPad, TABLE_FONT_REGULAR, matFontSz).length);
        return Math.max(HARDNESS_TABLE.matrixMinRowH, Math.max(...measLines) * matLineH + 2 * matPad);
      };

      // The joint-level Result cell — ONE Accept / Reject decision per
      // joint, spanning all of the joint's reading rows (and the Average
      // row for whole blocks — same presentation as the module's PDF).
      const drawHardResultCell = (group: HardnessResultGroup, height: number, withText: boolean): void => {
        const x = MARGIN + idW + descW + jointW + measW * HARDNESS_MEASUREMENT_COLUMNS.length;
        doc.rect(x, y, resultW2, height).stroke(TABLE_INNER_BORDER);
        const resLines = withText
          ? wrapPdfCellLines(doc, group.result ?? "", resultW2 - 2 * matPad, TABLE_FONT_BOLD, matFontSz)
          : [""];
        doc.font(TABLE_FONT_BOLD).fontSize(matFontSz).fillColor("#000");
        let rly = y + (height - resLines.length * matLineH) / 2 + 1;
        for (const ln of resLines) {
          doc.text(ln, x + matPad, rly, { width: resultW2 - 2 * matPad, align: "center", lineBreak: false });
          rly += matLineH;
        }
        doc.fillColor("#000");
      };

      // Identification cells (Sl.No. / Description / Joint No.) as one
      // rowspan block beside `height` worth of reading rows.
      const drawHardIdentification = (group: HardnessResultGroup, height: number, withText: boolean): void => {
        const idLines = withText ? wrapPdfCellLines(doc, group.slNo, idW - 2 * matPad, TABLE_FONT_REGULAR, matFontSz) : [""];
        const descLines = withText ? wrapPdfCellLines(doc, group.description, descW - 2 * matPad, TABLE_FONT_REGULAR, matFontSz) : [""];
        const jointLines = withText ? wrapPdfCellLines(doc, group.jointNo, jointW - 2 * matPad, TABLE_FONT_REGULAR, matFontSz) : [""];
        const cells = [
          { w: idW, lines: idLines, align: "center" as const },
          { w: descW, lines: descLines, align: "left" as const },
          { w: jointW, lines: jointLines, align: "center" as const },
        ];
        let x = MARGIN;
        for (const cell of cells) {
          doc.rect(x, y, cell.w, height).stroke(TABLE_INNER_BORDER);
          doc.font(TABLE_FONT_REGULAR).fontSize(matFontSz).fillColor("#000");
          let ly = y + (height - cell.lines.length * matLineH) / 2 + 1;
          for (const ln of cell.lines) {
            doc.text(ln, x + matPad, ly, { width: cell.w - 2 * matPad, align: cell.align, lineBreak: false });
            ly += matLineH;
          }
          x += cell.w;
        }
        doc.fillColor("#000");
      };

      const drawHardAverageRow = (group: HardnessResultGroup, withResultCell = false): void => {
        const avgSpanW = idW + descW + jointW;
        if (y + HARDNESS_TABLE.avgRowH > pageMaxY) y = addNewPage();
        doc.rect(MARGIN, y, avgSpanW, HARDNESS_TABLE.avgRowH).stroke(TABLE_INNER_BORDER);
        doc.font(TABLE_FONT_BOLD).fontSize(matFontSz).fillColor("#000");
        doc.text("Average", MARGIN + matPad, y + 8, { width: avgSpanW - 2 * matPad, lineBreak: false });
        let x = MARGIN + avgSpanW;
        for (const col of HARDNESS_MEASUREMENT_COLUMNS) {
          doc.rect(x, y, measW, HARDNESS_TABLE.avgRowH).stroke(TABLE_INNER_BORDER);
          doc.font(TABLE_FONT_BOLD).fontSize(matFontSz).fillColor("#000");
          const avg = hardnessColumnAverage(group, col.key);
          doc.text(avg, x + matPad, y + 8, { width: measW - 2 * matPad, align: "center", lineBreak: false });
          x += measW;
        }
        if (withResultCell) {
          doc.rect(x, y, resultW2, HARDNESS_TABLE.avgRowH).stroke(TABLE_INNER_BORDER);
        }
        doc.fillColor("#000");
        y += HARDNESS_TABLE.avgRowH;
      };

      // One reading row WITHOUT the identification / result columns (both
      // are rowspan cells drawn separately).
      const drawHardReadingRowOnly = (row: { values: Record<string, string> }, rowH: number): void => {
        let x = MARGIN + idW + descW + jointW;
        for (const col of HARDNESS_MEASUREMENT_COLUMNS) {
          doc.rect(x, y, measW, rowH).stroke(TABLE_INNER_BORDER);
          doc.font(TABLE_FONT_REGULAR).fontSize(matFontSz).fillColor("#000");
          const lines = wrapPdfCellLines(doc, row.values[col.key] ?? "", measW - 2 * matPad, TABLE_FONT_REGULAR, matFontSz);
          let ly = y + (rowH - lines.length * matLineH) / 2 + 1;
          for (const ln of lines) {
            doc.text(ln, x + matPad, ly, { width: measW - 2 * matPad, align: "center", lineBreak: false });
            ly += matLineH;
          }
          x += measW;
        }
        doc.fillColor("#000");
        y += rowH;
      };

      const drawHardWholeBlock = (group: HardnessResultGroup): void => {
        drawMatrixHeaderRow();
        const rows = group.readings;
        const rowHs = rows.map((r) => rowHeightOf(r));
        const identH = rowHs.reduce((a, b) => a + b, 0);
        drawHardIdentification(group, identH, true);
        rows.forEach((row, r) => {
          drawHardReadingRowOnly(row, rowHs[r]);
        });
        // The joint Result spans the reading rows AND the Average row (no
        // separating line — the reference layout). Drawn last so its x
        // position sits after the five reading columns.
        y -= identH;
        drawHardResultCell(group, identH + HARDNESS_TABLE.avgRowH, true);
        y += identH;
        drawHardAverageRow(group);
        y += HARDNESS_TABLE.blockGap;
      };

      const drawHardSplitBlock = (group: HardnessResultGroup): void => {
        // Block taller than a full page: split at reading-row boundaries,
        // headings repeat per fragment, identification text and the joint
        // Result ride the first fragment only.
        let idx = 0;
        let firstFragment = true;
        while (idx < group.readings.length) {
          if (pageMaxY - y < headH + rowHeightOf(group.readings[idx]) + HARDNESS_TABLE.avgRowH + 8) {
            y = addNewPage();
          }
          drawMatrixHeaderRow();
          if (firstFragment) {
            let fitH = 0;
            let r = idx;
            while (r < group.readings.length && fitH + rowHeightOf(group.readings[r]) <= pageMaxY - y - HARDNESS_TABLE.avgRowH) {
              fitH += rowHeightOf(group.readings[r]);
              r += 1;
            }
            if (r === idx) { r = idx + 1; }
            const identH = group.readings.slice(idx, r).reduce((a, rr) => a + rowHeightOf(rr), 0);
            drawHardIdentification(group, identH, true);
            for (let i = idx; i < r; i++) {
              drawHardReadingRowOnly(group.readings[i], rowHeightOf(group.readings[i]));
            }
            y -= identH;
            drawHardResultCell(group, identH, true);
            y += identH;
            idx = r;
            firstFragment = false;
          } else {
            while (idx < group.readings.length && y + rowHeightOf(group.readings[idx]) + HARDNESS_TABLE.avgRowH <= pageMaxY) {
              drawHardReadingRowOnly(group.readings[idx], rowHeightOf(group.readings[idx]));
              idx += 1;
            }
          }
          if (idx >= group.readings.length) {
            drawHardAverageRow(group, true);
            y += HARDNESS_TABLE.blockGap;
          }
        }
      };

      for (const group of hard.resultGroups) {
        const rows = group.readings.length > 0
          ? group.readings
          : [{ id: "", values: { pm1: "", haz1: "", weld: "", haz2: "", pm2: "" }, result: "" }];
        const rowHs = rows.map((r) => rowHeightOf(r));
        const blockH = headH + rowHs.reduce((a, b) => a + b, 0) + HARDNESS_TABLE.avgRowH + HARDNESS_TABLE.blockGap;
        if (blockH <= pageMaxY - y) {
          drawHardWholeBlock({ ...group, readings: rows });
        } else if (blockH <= freshPageAvail) {
          // Move the joint to the next page WHOLE — its readings are never
          // separated from each other or from their identification.
          y = addNewPage();
          drawHardWholeBlock({ ...group, readings: rows });
        } else {
          drawHardSplitBlock({ ...group, readings: rows });
        }
      }
      y += 2;
    }
};

'''
marker = "const renderPhotosGallery = async ("
assert s.count(marker) == 1, "gallery marker"
s = s.replace(marker, RENDERER + marker)

# ─── 3. RLE body dispatch branch (after the VESSEL_COMBINED branch) ───
old = '''    await renderVesselDptBody();
    await renderPhotosGallery(dptGalleryPhotos, "DPT Photograph", true);
  }
'''
new = '''    await renderVesselDptBody();
    await renderPhotosGallery(dptGalleryPhotos, "DPT Photograph", true);
  } else if (reportType === "RLE") {
    // ─── RLE (REMAINING LIFE EVALUATION) BODY ───
    // ONE report composing FIVE sections in the exact client-specified
    // order. Sections 1-4 are the UNTOUCHED Vessel renderers (the same
    // functions the Combined NDT report calls); section 5 reuses the
    // Hardness Testing module's tables. Each method's photographs are
    // drawn directly after its tables, grouped by their category tags
    // (UT / WELD_SCAN / MPT / DPT / HARDNESS); unclassified legacy photos
    // appear in the DPT gallery so nothing is ever dropped.
    //   1. UT Thickness (table + photographs)
    //   2. Weld Scan (table + photographs)
    //   3. MPT (table + photographs)
    //   4. DPT (table + photographs)
    //   5. Hardness Testing (parameters + details + photographs)
    const utGalleryPhotos = allPhotos.filter((p) => p.category === "UT");
    const wsGalleryPhotos = allPhotos.filter((p) => p.category === "WELD_SCAN");
    const mptGalleryPhotos = allPhotos.filter((p) => p.category === "MPT");
    const dptGalleryPhotos = allPhotos.filter(
      (p) => p.category === "DPT" || p.category === "INSPECTION",
    );
    const hardGalleryPhotos = allPhotos.filter((p) => p.category === "HARDNESS");
    await renderVesselUtmBody();
    await renderPhotosGallery(utGalleryPhotos, "UT Thickness Measurement Photographs", false);
    await renderVesselWeldScanBody();
    await renderPhotosGallery(wsGalleryPhotos, "UT Weld Scan Photographs", false);
    await renderVesselMptBody();
    await renderPhotosGallery(mptGalleryPhotos, "MPT Photographs", true);
    await renderVesselDptBody();
    await renderPhotosGallery(dptGalleryPhotos, "DPT Photographs", true);
    renderRleHardnessBody();
    await renderPhotosGallery(hardGalleryPhotos, "Hardness Testing Photographs", true);
  }
'''
assert s.count(old) == 1, "combined branch tail"
s = s.replace(old, new)

# ─── 4. Shared gallery gate excludes RLE ───
old = '''  if (reportType !== "VESSEL_COMBINED") {
    const photoTitle ='''
new = '''  if (reportType !== "VESSEL_COMBINED" && reportType !== "RLE") {
    const photoTitle ='''
assert s.count(old) == 1, "gallery gate"
s = s.replace(old, new)

open(p, "w").write(s)
print("PDF RLE branch + hardness renderer inserted")
