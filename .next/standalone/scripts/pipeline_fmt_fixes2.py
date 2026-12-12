#!/usr/bin/env python3
"""Part 2: pipeline tables → 10pt (MPT / Weld Scan / UT; DPT already 10pt),
UT row-overlap fix, and vessel-style figure formatting with automatic
FIGURE-N captions. Occurrence-based replacements keep Vessel/Tank branches
untouched (file order: VESSEL_MPT < PIPELINE_MPT < TANK_MPT)."""
import sys

def patch(path, replacements, label):
    s = open(path).read()
    for i, (old, new, cnt) in enumerate(replacements):
        n = s.count(old)
        if n == 0 and s.count(new) >= cnt:
            continue  # already applied in a previous run
        if n != cnt:
            print(f"[{label}] anchor #{i}: found {n}x, want {cnt}: {old[:90]!r}")
            sys.exit(1)
        s = s.replace(old, new)
    open(path, "w").write(s)
    print(f"[{label}] {len(replacements)} edits applied")

def patch_nth(path, anchor, new, nth, label):
    """Replace only the nth (1-based) occurrence of anchor; skips when done."""
    s = open(path).read()
    if new in s and s.count(anchor) < nth:
        print(f"[{label}] already applied, skipping")
        return
    n = s.count(anchor)
    if n < nth:
        print(f"[{label}] anchor found {n}x, need occurrence {nth}: {anchor[:80]!r}")
        sys.exit(1)
    idx = -1
    for _ in range(nth):
        idx = s.index(anchor, idx + 1)
    s = s[:idx] + new + s[idx + len(anchor):]
    open(path, "w").write(s)
    print(f"[{label}] occurrence {nth}/{n} replaced")

PDF = "src/lib/pdf/pipeline-report.ts"

# ─── UT thickness table: header 7.5 → 10, row cells 8 → 10 + row-height fix ──
patch(PDF, [
    ('''  let x = MARGIN;
  doc.font(FONT_BOLD).fontSize(7.5).fillColor(TABLE_HEADER_FG);
  for (let i = 0; i < columns.length; i++) {
    const c = columns[i];
    const w = colWidths[i];
    if (i > 0) {
      // Vertical separator between columns
      doc.moveTo(x, y).lineTo(x, y + headerH).stroke(TABLE_INNER_BORDER);
    }
    if (c.vertical) {''',
     '''  let x = MARGIN;
  doc.font(FONT_BOLD).fontSize(10).fillColor(TABLE_HEADER_FG);
  for (let i = 0; i < columns.length; i++) {
    const c = columns[i];
    const w = colWidths[i];
    if (i > 0) {
      // Vertical separator between columns
      doc.moveTo(x, y).lineTo(x, y + headerH).stroke(TABLE_INNER_BORDER);
    }
    if (c.vertical) {''', 1),
    ('''      const lines = c.header.split("\\n");
      // Vertically centre multi-line headings inside the header row
      const lineH = 9;''',
     '''      const lines = c.header.split("\\n");
      // Vertically centre multi-line headings inside the header row
      const lineH = 10.5;''', 1),
    ('''function drawMeasurementRow(
  doc: Doc,
  m: ThicknessMeasurement,
  columns: Column[],
  colWidths: number[],
  y: number,
  _report: any,
  _customCols: any[],
) {
  const rowH = 28;''',
     '''function drawMeasurementRow(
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
  void _report;''', 1),
    ('''  const cellPad = 4;
  doc.font(FONT_REGULAR).fontSize(8).fillColor("#000");

  for (let i = 0; i < columns.length; i++) {
    const c = columns[i];
    const w = colWidths[i];
    let text = "";
    switch (c.key) {''',
     '''  const cellPad = 4;
  doc.font(FONT_REGULAR).fontSize(10).fillColor("#000");

  for (let i = 0; i < columns.length; i++) {
    const c = columns[i];
    const w = colWidths[i];
    let text = "";
    switch (c.key) {''', 1),
    ('''          drawMeasurementRow(doc, m, allCols, colWidths, y, report, customCols);''',
     '''          drawMeasurementRow(doc, m, allCols, colWidths, y, rowH2, report, customCols);''', 1),
], "ut-tables")

# ─── Piping MPT: procedure table 8.5 → 10 (rows 18 → 22, like the DPT one) ──
patch_nth(PDF, '''    // ─── 5.1 MAGNETIC PARTICLE TESTING PARAMETERS ───
    {
      const procRowH = 18;''',
     '''    // ─── 5.1 MAGNETIC PARTICLE TESTING PARAMETERS ───
    {
      const procRowH = 22;''', 1, "mpt-proc-rowH")
patch(PDF, [
    ('''        doc.font(FONT_BOLD).fontSize(8.5).fillColor("#000");
        doc.text(label, MARGIN + 4, y + 5, { width: labelW - 8 });
        doc.font(FONT_REGULAR).fontSize(8.5).fillColor("#000");''',
     '''        doc.font(FONT_BOLD).fontSize(10).fillColor("#000");
        doc.text(label, MARGIN + 4, y + 5, { width: labelW - 8 });
        doc.font(FONT_REGULAR).fontSize(10).fillColor("#000");''', 1),
], "mpt-proc-font")

# ─── Piping MPT consumables: measure + rows 8 → 10, taller wrap lines ──
patch_nth(PDF, '''      doc.font(FONT_BOLD).fontSize(8);
      const consRowHs = consumableRows.map(([label]) => {''',
     '''      doc.font(FONT_BOLD).fontSize(10);
      const consRowHs = consumableRows.map(([label]) => {''', 2, "mpt-cons-measure")
patch_nth(PDF, '''        return Math.max(18, lines * 11 + 7);''',
     '''        return Math.max(20, lines * 13 + 8);''', 2, "mpt-cons-rowh")
patch_nth(PDF, '''      drawDptTableHeader(doc, consHeaders, consColWidths, y, pageW);''',
     '''      drawDptTableHeader(doc, consHeaders, consColWidths, y, pageW, DPT_TABLE_FONT);''', 2, "mpt-cons-header")
patch_nth(PDF, '''          drawDptTableHeader(doc, consHeaders, consColWidths, contentTopY, pageW);''',
     '''          drawDptTableHeader(doc, consHeaders, consColWidths, contentTopY, pageW, DPT_TABLE_FONT);''', 2, "mpt-cons-header2")
patch_nth(PDF, '''          doc.font(i === 0 ? FONT_BOLD : FONT_REGULAR).fontSize(8).fillColor("#000");''',
     '''          doc.font(i === 0 ? FONT_BOLD : FONT_REGULAR).fontSize(10).fillColor("#000");''', 2, "mpt-cons-cells")
patch_nth(PDF, '''          shown.forEach((ln, li) => doc.text(ln, cx + 4, y + 5 + li * 10, { width: maxW, align: "left" }));''',
     '''          shown.forEach((ln, li) => doc.text(ln, cx + 4, y + 5 + li * 12.5, { width: maxW, align: "left" }));''', 2, "mpt-cons-lines")

# ─── Piping MPT results: header + rows 10pt (drawDptRow is piping-only) ──
patch(PDF, [
    ('drawDptTableHeader(doc, colHeaders, colWidths, y, pageW);',
     'drawDptTableHeader(doc, colHeaders, colWidths, y, pageW, DPT_TABLE_FONT);', 1),
    ('drawDptTableHeader(doc, colHeaders, colWidths, contentTopY, pageW);',
     'drawDptTableHeader(doc, colHeaders, colWidths, contentTopY, pageW, DPT_TABLE_FONT);', 1),
    ('''    if (isResult) {
      doc.fillColor(obs.result === "Reject" ? DPT_RESULT_REJECT_FG : DPT_RESULT_ACCEPT_FG);
      doc.font(FONT_BOLD).fontSize(8);
    } else {
      doc.fillColor("#000");
      doc.font(FONT_REGULAR).fontSize(8);
    }''',
     '''    if (isResult) {
      doc.fillColor(obs.result === "Reject" ? DPT_RESULT_REJECT_FG : DPT_RESULT_ACCEPT_FG);
      doc.font(FONT_BOLD).fontSize(10);
    } else {
      doc.fillColor("#000");
      doc.font(FONT_REGULAR).fontSize(10);
    }''', 1),
], "mpt-results")

# ─── Weld Scan: multi-col table headers 6 → 10, rows 6.5 → 10 ──
patch(PDF, [
    ('''      doc.font(FONT_BOLD).fontSize(6);
      let maxHeadH = 0;''',
     '''      doc.font(FONT_BOLD).fontSize(10);
      let maxHeadH = 0;''', 1),
    ('''        doc.font(FONT_BOLD).fontSize(6).fillColor(TABLE_HEADER_FG);''',
     '''        doc.font(FONT_BOLD).fontSize(10).fillColor(TABLE_HEADER_FG);''', 1),
    ('''          doc.font(FONT_REGULAR).fontSize(6.5).fillColor("#000");
          let disp =''',
     '''          doc.font(FONT_REGULAR).fontSize(10).fillColor("#000");
          let disp =''', 1),
], "ws-tables")

# ─── Weld Scan scanning-details grid: 7 → 10 (shrink loop floor adapts) ──
patch(PDF, [
    ('''        doc.font(FONT_BOLD).fontSize(7).fillColor("#000");
        doc.text(left[0], MARGIN + 3, y + 5, { width: labelW - 6 });''',
     '''        doc.font(FONT_BOLD).fontSize(10).fillColor("#000");
        doc.text(left[0], MARGIN + 3, y + 5, { width: labelW - 6 });''', 1),
    ('''        doc.font(FONT_REGULAR).fontSize(7).fillColor("#000");
        let lv = left[1]''',
     '''        doc.font(FONT_REGULAR).fontSize(10).fillColor("#000");
        let lv = left[1]''', 1),
    ('''        doc.font(FONT_REGULAR).fontSize(7);
        let lvSize = 7;
        while (lv && lvSize > 5.2 && doc.widthOfString(lv) > valueW - 8) {''',
     '''        doc.font(FONT_REGULAR).fontSize(10);
        let lvSize = 10;
        while (lv && lvSize > 8 && doc.widthOfString(lv) > valueW - 8) {''', 1),
    ('''        doc.fontSize(7);
        doc.rect(MARGIN + labelW + valueW, y, labelW, rowH).fill("#f1f4f9");
        doc.font(FONT_BOLD).fontSize(7).fillColor("#000");
        doc.text(right[0], MARGIN + labelW + valueW + 3, y + 5, { width: labelW - 6 });''',
     '''        doc.fontSize(10);
        doc.rect(MARGIN + labelW + valueW, y, labelW, rowH).fill("#f1f4f9");
        doc.font(FONT_BOLD).fontSize(10).fillColor("#000");
        doc.text(right[0], MARGIN + labelW + valueW + 3, y + 5, { width: labelW - 6 });''', 1),
    ('''        doc.font(FONT_REGULAR).fontSize(7).fillColor("#000");
        const rv = right[1]''',
     '''        doc.font(FONT_REGULAR).fontSize(10).fillColor("#000");
        const rv = right[1]''', 1),
], "ws-grid")

# ─── Figures: drawPhotoCell gains autoFigureCaption ──
patch(PDF, [
    ('''  opts?: { figureNo?: number; hideFilenameFallback?: boolean; captionStripH?: number; combinedBorder?: boolean },
) {''',
     '''  opts?: { figureNo?: number; hideFilenameFallback?: boolean; captionStripH?: number; combinedBorder?: boolean; autoFigureCaption?: boolean },
) {''', 1),
    ('''  let caption = (photo.caption ?? "").trim();
  if (caption && opts?.figureNo) caption = `Figure ${opts.figureNo}: ${caption}`;
  if (!caption && !opts?.hideFilenameFallback) caption = photo.fileName || "";''',
     '''  let caption = (photo.caption ?? "").trim();
  if (caption && opts?.figureNo) caption = `Figure ${opts.figureNo}: ${caption}`;
  if (!caption && !opts?.hideFilenameFallback) caption = photo.fileName || "";
  // Automatic sequential caption when the user entered none — never a
  // filename, never a blank strip for reports that opt in.
  if (!caption && opts?.autoFigureCaption && opts?.figureNo) caption = `FIGURE ${opts.figureNo}`;''', 1),
], "photo-cell")

# ─── Front page: pipeline primary photo uses the combined bordered box ──
patch(PDF, [
    ('''  const primaryPhotoPath = (report as any).primaryPhotoPath ?? null;''',
     '''  // Figure numbering source for the report: the front-page primary photo
  // (when displayed) consumes FIGURE 1; gallery photos continue from there.
  let figureCounter = 0;
  const primaryPhotoPath = (report as any).primaryPhotoPath ?? null;''', 1),
    ('''          } else {
          const ratio = Math.min(photoAvailW / imgW, photoAvailH / imgH);
          const drawW = imgW * ratio;
          const drawH = imgH * ratio;

          // Center horizontally within the usable width, and VERTICALLY
          // within the band between the details grid and the sign-off block,
          // so whitespace is split evenly instead of pooling between the
          // image and the footer area.
          const drawX = MARGIN + (photoAvailW - drawW) / 2;
          const drawY = imageTopY + Math.max(0, (photoAvailH - drawH) / 2);

          // Primary-photo caption ABOVE the image (never below the grid).
          // The upload route stores the DEFAULT caption "Primary inspection
          // photo" — per spec no default labels are drawn, so only a
          // user-edited caption is shown.
          if (primaryPhotoCaption && primaryPhotoCaption !== "Primary inspection photo") {
            doc.font(FONT_BOLD).fontSize(9).fillColor("#444");
            const capY = Math.max(drawY - 14, cursorY);
            doc.text(String(primaryPhotoCaption), MARGIN, capY, {
              width: usableW, align: "center", lineBreak: false,
            });
            doc.fillColor("#000");
          }

          // Draw a faint border around the image area for a professional look
          doc.rect(drawX - 2, drawY - 2, drawW + 4, drawH + 4).stroke("#e0e0e0");

          // Draw the image using pdfkit's fit option (more reliable than
          // manual width+height for preserving aspect ratio)
          doc.image(photoBuf, drawX, drawY, {
            fit: [drawW, drawH],
            align: "center",
            valign: "top",
          });

          cursorY = drawY + drawH + 4;
          }''',
     '''          } else {
            // Pipeline reports use the same combined bordered box as
            // Tank / Vessel: caption strip on top, photograph fitted below
            // at its original aspect ratio (fit — never stretched). The
            // primary photo is FIGURE 1 (manual caption shown as
            // "Figure 1: …"); gallery numbering continues from 2.
            figureCounter = 1;
            const capText = primaryPhotoCaption && primaryPhotoCaption !== "Primary inspection photo"
              ? `Figure 1: ${String(primaryPhotoCaption)}`
              : "FIGURE 1";
            const capStripH = 18;
            const boxY = imageTopY;
            const boxH = photoAvailH;
            const innerH = boxH - capStripH - 4;
            const ratio = Math.min((photoAvailW - 8) / imgW, innerH / imgH);
            const drawW = imgW * ratio;
            const drawH = imgH * ratio;
            const drawX = MARGIN + (photoAvailW - drawW) / 2;
            const drawY = boxY + capStripH + 2 + Math.max(0, (innerH - drawH) / 2);

            // White fill first (transparent PNGs), then caption, image and
            // the single border around the WHOLE box.
            doc.rect(MARGIN, boxY, photoAvailW, boxH).fill("#ffffff");
            doc.font(FONT_BOLD).fontSize(9).fillColor("#333");
            doc.text(capText, MARGIN, boxY + 4, {
              width: photoAvailW, align: "center", lineBreak: false,
            });
            doc.fillColor("#000");
            doc.image(photoBuf, drawX, drawY, {
              fit: [drawW, drawH],
              align: "center",
              valign: "center",
            });
            doc.rect(MARGIN, boxY, photoAvailW, boxH).stroke(TABLE_OUTER_BORDER);
            cursorY = boxY + boxH + 4;
          }''', 1),
], "primary-photo")

# ─── Gallery: pipeline cells get vessel/tank combined style + numbering ──
patch(PDF, [
    ('''        const tvGalleryOpts = isTankOrVesselLayout
          ? { hideFilenameFallback: true, combinedBorder: true }
          : undefined;
        drawPhotoCell(doc, group[g], px, py, cellW_photos, photoBoxH, FONT_REGULAR, photoBufs[start + g],
          isDptGallery
            ? { figureNo: start + g + 1, hideFilenameFallback: true, captionStripH: captionH_photos, combinedBorder: isTankOrVesselLayout }
            : tvGalleryOpts);''',
     '''        // Pipeline reports adopt the Tank/Vessel combined bordered cell and
        // always number their figures: a manual caption prints as
        // "Figure N: …", an empty one gets the automatic "FIGURE N" label —
        // never a filename. Vessel / Tank keep their existing behaviour.
        const isPipelineLayout = reportType.startsWith("PIPELINE_");
        const figureNo = figureCounter + start + g + 1;
        const tvGalleryOpts = isTankOrVesselLayout
          ? { hideFilenameFallback: true, combinedBorder: true }
          : isPipelineLayout
            ? { figureNo, hideFilenameFallback: true, captionStripH: captionH_photos, combinedBorder: true, autoFigureCaption: true }
            : undefined;
        drawPhotoCell(doc, group[g], px, py, cellW_photos, photoBoxH, FONT_REGULAR, photoBufs[start + g],
          isDptGallery
            ? isPipelineLayout
              ? { figureNo, hideFilenameFallback: true, captionStripH: captionH_photos, combinedBorder: true, autoFigureCaption: true }
              : { figureNo: start + g + 1, hideFilenameFallback: true, captionStripH: captionH_photos, combinedBorder: isTankOrVesselLayout }
            : tvGalleryOpts);''', 1),
], "gallery")

print("PART 2 OK")
