#!/usr/bin/env python3
"""Round 17 — P/V/T only: handwritten model list, centred figure captions,
efficient gallery pagination, table widow rule. No Metro changes."""
FP = "src/components/views/pipeline-report-form-view.tsx"
fs = open(FP).read()
PP = "src/lib/pdf/pipeline-report.ts"
ps = open(PP).read()


def rep(s, old, new, count=1):
    n = s.count(old)
    assert n == count, f"expected {count}, found {n}: {old[:80]!r}"
    return s.replace(old, new)


# ── 3B: Equipment Model options from the handwritten reference ──
fs = rep(fs, '''export const WS_MACHINE_MODELS = [
  { value: "Epoch 600", label: "Epoch 600" },
  { value: "Epoch 650", label: "Epoch 650" },
  { value: "USM Go", label: "USM Go" },
  { value: "MasterScan", label: "MasterScan" },
];''',
    '''export const WS_MACHINE_MODELS = [
  // The four models written on the handwritten reference sheet (EPOCH 600 →
  // 130491802, EPOCH 650 → 160233008, Arjun 30 → AJ0229-0118, Einstein II
  // DGS → E3012-0611). "Other / Custom" reveals a free-text input; legacy
  // saved values that no longer match a preset open in Custom mode with
  // their stored text, so nothing is lost.
  { value: "EPOCH 600", label: "EPOCH 600" },
  { value: "EPOCH 650", label: "EPOCH 650" },
  { value: "Arjun 30", label: "Arjun 30" },
  { value: "Einstein II DGS", label: "Einstein II DGS" },
];''')

fs = rep(fs, '["Equipment Model", "vwsEquipmentModel", "e.g. EPOCH 650 / USM Go"],',
    '["Equipment Model", "vwsEquipmentModel", "e.g. EPOCH 650 / Arjun 30"],')
fs = rep(fs, '["Equipment Model", "twsEquipmentModel", "e.g. EPOCH 650 / USM Go"],',
    '["Equipment Model", "twsEquipmentModel", "e.g. EPOCH 650 / Arjun 30"],')

# ── 9C: uniform two-line CENTRED caption strip on P/V/T galleries ──
ps = rep(ps, '    const captionH_photos = isDptReport ? 22 : 16; // caption strip ABOVE each photo box (DPT: taller so the caption never touches the image)',
    '    // Two-line centred caption strip (figure number on its own line,\n'
    '    // caption centred beneath it) — one uniform height across every\n'
    '    // Piping / Vessel / Tank gallery so all three categories align.\n'
    '    const captionH_photos = 36;')

ps = rep(ps, '''        const tvGalleryOpts = isTankOrVesselLayout
          ? { figureNo, hideFilenameFallback: true, combinedBorder: true }
          : isPipelineLayout
            ? { figureNo, hideFilenameFallback: true, captionStripH: captionH_photos, combinedBorder: true, autoFigureCaption: true }
            : undefined;
        drawPhotoCell(doc, group[g], px, py, cellW_photos, photoBoxH, FONT_REGULAR, photoBufs[start + g],
          isDptGallery
            ? isPipelineLayout
              ? { figureNo, hideFilenameFallback: true, captionStripH: captionH_photos, combinedBorder: true, autoFigureCaption: true }
              : { figureNo: start + g + 1, hideFilenameFallback: true, captionStripH: captionH_photos, combinedBorder: isTankOrVesselLayout }
            : tvGalleryOpts);''',
    '''        const tvGalleryOpts = isTankOrVesselLayout
          ? { figureNo, hideFilenameFallback: true, combinedBorder: true, centeredCaption: true, captionStripH: captionH_photos }
          : isPipelineLayout
            ? { figureNo, hideFilenameFallback: true, captionStripH: captionH_photos, combinedBorder: true, autoFigureCaption: true, centeredCaption: true }
            : undefined;
        drawPhotoCell(doc, group[g], px, py, cellW_photos, photoBoxH, FONT_REGULAR, photoBufs[start + g],
          isDptGallery
            ? isPipelineLayout
              ? { figureNo, hideFilenameFallback: true, captionStripH: captionH_photos, combinedBorder: true, autoFigureCaption: true, centeredCaption: true }
              : { figureNo: start + g + 1, hideFilenameFallback: true, captionStripH: captionH_photos, combinedBorder: isTankOrVesselLayout, centeredCaption: true }
            : tvGalleryOpts);''')

# ── 9C in drawPhotoCell: opt-in centred layout (Metro call sites keep the
#    existing left-aligned layout — they never pass centeredCaption) ──
ps = rep(ps, '''  opts?: { figureNo?: number; hideFilenameFallback?: boolean; captionStripH?: number; combinedBorder?: boolean; autoFigureCaption?: boolean },
) {''',
    '''  opts?: { figureNo?: number; hideFilenameFallback?: boolean; captionStripH?: number; combinedBorder?: boolean; autoFigureCaption?: boolean; centeredCaption?: boolean },
) {''')

ps = rep(ps, '''  if (opts?.figureNo) {
    const numText = `Figure ${opts.figureNo}`;
    const numW = doc.widthOfString(numText);''',
    '''  if (opts?.figureNo) {
    const numText = `Figure ${opts.figureNo}`;
    if (opts?.centeredCaption) {
      // Centred two-line strip: the figure number centred on its own line
      // and the caption centred beneath it (Title Case). Long captions
      // truncate with an ellipsis; the photograph below stays unchanged.
      doc.font(FONT_BOLD).fontSize(FONT_SIZE_BODY).fillColor("#333");
      doc.text(numText, x + (photoW - doc.widthOfString(numText)) / 2, y + 3, { lineBreak: false });
      if (caption) {
        doc.font(fontRegular).fontSize(FONT_SIZE_BODY).fillColor("#333");
        let disp = caption;
        if (doc.widthOfString(disp) > photoW - 8) {
          const charsToKeep = Math.floor(
            ((photoW - 8) / Math.max(1, doc.widthOfString(disp))) * disp.length,
          );
          disp = disp.slice(0, Math.max(1, charsToKeep - 1)) + "…";
        }
        doc.text(disp, x + (photoW - doc.widthOfString(disp)) / 2, y + 18, { lineBreak: false });
      }
      doc.fillColor("#000");
    } else {
    const numW = doc.widthOfString(numText);''')

# close the new else branch at the end of the figureNo block
ps = rep(ps, '''    } else {
      // No caption entered: only the automatic figure number — centred,
      // never a filename or a placeholder.
      doc.text(numText, x + (maxCaptionW - numW) / 2, y + 3, { lineBreak: false });
    }
    doc.fillColor("#000");
  } else {''',
    '''    } else {
      // No caption entered: only the automatic figure number — centred,
      // never a filename or a placeholder.
      doc.text(numText, x + (maxCaptionW - numW) / 2, y + 3, { lineBreak: false });
    }
    doc.fillColor("#000");
    }
  } else {''')

# ── 13: gallery first page flows onto the page that just ended ──
ps = rep(ps, '''    for (let start = 0; start < allPhotos.length; start += PHOTOS_PER_PAGE) {
      if (start === 0) {
        // First gallery page: keep the full grid together (a fresh page is
        // used whenever the remaining space cannot hold all three rows).
        if (y + preHeadingGap + headingH_photos + gridH > pageMaxY) {
          y = addNewPage();
        }
        y += preHeadingGap;''',
    '''    // First gallery page: the heading plus as many photo rows as fit flow
    // onto the page that just ended — a fresh page is used only when not
    // even one photo row fits (no more pages holding just a small table
    // with a large empty area below). Continuation pages keep the uniform
    // 2×3 grid.
    if (y + preHeadingGap + headingH_photos + rowH_photos > pageMaxY) {
      y = addNewPage();
    }
    const firstPageRows = Math.max(
      1,
      Math.min(GRID_ROWS, Math.floor((pageMaxY - y - preHeadingGap - headingH_photos + gapY) / (rowH_photos + gapY))),
    );
    const chunkSizes: number[] = [firstPageRows * GRID_COLS];
    for (let i = chunkSizes[0]; i < allPhotos.length; i += PHOTOS_PER_PAGE) chunkSizes.push(PHOTOS_PER_PAGE);
    let chunkStart = 0;
    for (let ci = 0; ci < chunkSizes.length; ci++) {
      const size = chunkSizes[ci];
      const start = chunkStart;
      chunkStart += size;
      if (ci === 0) {
        y += preHeadingGap;''')

ps = rep(ps, '''      } else {
        // Continuation page: same 2×3 grid, nothing but photos, starting at
        // exactly the same offset as the first page (uniform layout).
        y = addNewPage() + preHeadingGap;
      }

      const group = allPhotos.slice(start, start + PHOTOS_PER_PAGE);''',
    '''      } else {
        // Continuation page: same 2×3 grid, nothing but photos, starting at
        // exactly the same offset as the first page (uniform layout).
        y = addNewPage() + preHeadingGap;
      }

      const group = allPhotos.slice(start, start + size);''')

ps = rep(ps, '      y += gridH + 8;\n    }\n  }',
    '''      // Advance by the rows actually drawn on this page (the first page
      // may hold fewer than three rows when it shares the page with the
      // preceding table).
      const rowsDrawn = Math.ceil(group.length / GRID_COLS);
      y += rowsDrawn * rowH_photos + (rowsDrawn - 1) * gapY + 8;
    }
  }''')

# ── 13: table widow rule — a continuation page never holds a single row ──
# Vessel Weld Scan testing details (fixed row height)
ps = rep(ps, '''      for (let ri = 0; ri < vwsObs.length; ri++) {
        const obs = vwsObs[ri];
        if (y + dRowH > pageMaxY) {
          // New page: repeat the table header so multi-page tables stay
          // readable, then continue with the current row.
          addNewPage();
          drawDetailsHeader(MARGIN);
          y = contentTopY + dHeaderH;
        }''',
    '''      for (let ri = 0; ri < vwsObs.length; ri++) {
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
        }''')

# Tank Weld Scan testing details (fixed row height)
ps = rep(ps, '''      for (let ri = 0; ri < twsObs.length; ri++) {
        const obs = twsObs[ri];
        if (y + dRowH > pageMaxY) {
          addNewPage();
          drawTwsDetailsHeader(MARGIN);
          y = contentTopY + dHeaderH;
        }''',
    '''      for (let ri = 0; ri < twsObs.length; ri++) {
        const obs = twsObs[ri];
        // Widow rule (same as the Vessel table): never leave one data row
        // alone on a continuation page.
        const rowsAfter = twsObs.length - ri - 1;
        const widowBreak = rowsAfter === 1 && y + 2 * dRowH > pageMaxY;
        if (y + dRowH > pageMaxY || widowBreak) {
          addNewPage();
          drawTwsDetailsHeader(MARGIN);
          y = contentTopY + dHeaderH;
        }''')

# Vessel UTM clock-position rows (variable row height — next height estimated)
ps = rep(ps, '''          if (y + rowH > pageMaxY) {
            addNewPage();
            drawUtmRowsHeader(MARGIN);
            y = contentTopY + uHeaderH;
          }''',
    '''        if (y + rowH > pageMaxY || (utmRows.length - utmRows.indexOf(row) - 1 === 1 && y + 2 * rowH > pageMaxY)) {
            // Widow rule: the next (last) row would sit alone under the
            // repeated header — move this row over so the continuation page
            // keeps at least two data rows.
            addNewPage();
            drawUtmRowsHeader(MARGIN);
            y = contentTopY + uHeaderH;
          }''')

# Tank UTM clock-position rows (Course / Plate Measurements)
ps = rep(ps, '''        if (y + rowH > pageMaxY) {
          addNewPage();
          drawTutmRowsHeader(MARGIN);''',
    '''        if (y + rowH > pageMaxY || (tutmRows.length - tutmRows.indexOf(row) - 1 === 1 && y + 2 * rowH > pageMaxY)) {
          // Widow rule: never leave a single data row on a continuation page.
          addNewPage();
          drawTutmRowsHeader(MARGIN);''')

open(FP, "w").write(fs)
open(PP, "w").write(ps)
print("patched both files")
