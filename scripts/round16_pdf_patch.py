#!/usr/bin/env python3
"""Round 16 — Piping/Vessel/Tank standardization (NO Metro changes).

R9  Galleries start at Figure 1; the primary inspection photograph shows
    only its caption (no Figure 1 label), caption size raised to the
    reference body size.
R2  Paragraph content (Inspection Description / Site Observations /
    Results / Conclusion) is justified in the PDFs — plain text via
    pdfkit's justify and editor-formatted (rich) text via space-chunk
    stretching on non-final lines. Table cells, numbers and dates are
    never stretched.
R7  Headings sit closer to their content: paragraph gap-after 14pt → 8pt
    (the same helper serves Piping, Vessel and Tank).
R11 The logo container border is no longer drawn when a logo exists — no
    line can overlap or cross either logo. The placeholder box remains
    for missing logos.
R4+5 (forms) Weld Scan Surface Preparation uses the DPT dropdown options
    (Grinding / Buffing / Wire Brushing + Custom) and Surface Temperature
    becomes a numeric-only input with a fixed non-editable °C suffix —
    same widgets as DPT. PDF display of both was already correct
    (formatWithUnit).
"""
P = "src/lib/pdf/pipeline-report.ts"
s = open(P).read()


def rep(old, new, count=1):
    global s
    n = s.count(old)
    assert n == count, f"expected {count}, found {n}: {old[:90]!r}"
    s = s.replace(old, new)


# ── R2+R7: drawHeadingAndBody — justify + tighter heading/body gap ──
rep('''  const drawHeadingAndBody = (
    headingText: string,
    bodyText: string,
    gapBefore = 8,
    gapAfter = 14,''',
    '''  const drawHeadingAndBody = (
    headingText: string,
    bodyText: string,
    gapBefore = 8,
    gapAfter = 8, // description sits immediately below its heading''')

rep('''    const plainBody = sanitizePlainBody(bodyText);
    if (!plainBody.trim()) return;
    doc.font(FONT_REGULAR).fontSize(bodyFontSize);
    doc.text(plainBody, MARGIN, y, { width: usableW, align: "left" });''',
    '''    const plainBody = sanitizePlainBody(bodyText);
    if (!plainBody.trim()) return;
    doc.font(FONT_REGULAR).fontSize(bodyFontSize);
    // Paragraph content is justified: both edges of every paragraph line
    // up (pdfkit stretches inter-word spaces; the last line stays left).
    doc.text(plainBody, MARGIN, y, { width: usableW, align: "justify" });''')

# call sites: gapAfter 14 → 8 (four paragraph sections)
rep('''      "Inspection Description",
      report.inspectionDescription,
      10,  // larger gap before this section
      14,''',
    '''      "Inspection Description",
      report.inspectionDescription,
      10,  // larger gap before this section
      8,''')
rep('''        "Summary Of Site Observations",
        text,
        8,
        14,''',
    '''        "Summary Of Site Observations",
        text,
        8,
        8,''')
rep('''        "Results",
        text,
        8,
        14,''',
    '''        "Results",
        text,
        8,
        8,''')
rep('''        "Conclusion",
        text,
        8,
        14,''',
    '''        "Conclusion",
        text,
        8,
        8,''')

# ── R2: drawRichBlock justification (space chunks stretched on
#    non-final lines; highlights/underlines follow the new geometry) ──
rep('''  const lineH = opts.lineH;
  const lines = layoutRichLines(doc, w, segs, fontSize);
  let y = startY;
  for (const chunks of lines) {
    if (y + lineH > opts.maxY) y = opts.onPageBreak();
    // Highlight backgrounds first (behind the text).
    let cx = x;''',
    '''  const lineH = opts.lineH;
  const lines = layoutRichLines(doc, w, segs, fontSize);
  let y = startY;
  for (let li = 0; li < lines.length; li++) {
    const chunks = lines[li];
    if (y + lineH > opts.maxY) y = opts.onPageBreak();
    // Justification: on every line except the last, spare width is
    // distributed evenly across the space chunks so both paragraph edges
    // line up (same visual rule as the plain-text justify path).
    const isLastLine = li === lines.length - 1;
    const lineW = chunks.reduce((a, c) => a + c.w, 0);
    const spare = w - lineW;
    if (!isLastLine && spare > 0.5) {
      const spaceIdx = chunks.map((c, i) => (c.text.trim() === "" ? i : -1)).filter((i) => i >= 0);
      if (spaceIdx.length > 0) {
        const add = spare / spaceIdx.length;
        for (const si of spaceIdx) chunks[si] = { ...chunks[si], w: chunks[si].w + add };
      }
    }
    // Highlight backgrounds first (behind the text).
    let cx = x;''')

# ── R9A: galleries start at Figure 1 ──
rep('        const figureNo = figureCounter + start + g + 1;',
    '        // Numbering starts at Figure 1 and runs sequentially — the\n'
    '        // primary photo shows its caption only and takes no number.\n'
    '        const figureNo = start + g + 1;')

# remove the figureCounter declaration + primary assignment
rep('''  let figureCounter = 0;
  const primaryPhotoPath = (report as any).primaryPhotoPath ?? null;''',
    '''  const primaryPhotoPath = (report as any).primaryPhotoPath ?? null;''')
rep('''            // figureCounter still counts the primary as FIGURE 1 so every
            // other gallery keeps its current numbering (FIGURE 2, 3, …).
            figureCounter = 1;
            const userCaption''',
    '''            const userCaption''')

# ── R9B/C: primary photo — caption only, no Figure 1 label, body-size font ──
# (both branches share the same preamble)
rep('''            const capStripH = 18; // strip always present — it carries "Figure 1"
            const figNumText = "Figure 1";''',
    '''            const capStripH = capText ? 18 : 0;''', count=2)
rep('''            // White fill first (transparent PNGs), then the "Figure 1"
            // label and the caption (separate elements, Title Case), image
            // and the single border around the WHOLE box.
            doc.rect(MARGIN, boxY, photoAvailW, boxH).fill("#ffffff");
            doc.font(FONT_BOLD).fontSize(9).fillColor("#333");
            doc.text(figNumText, MARGIN + 4, boxY + 4, { lineBreak: false });
            if (capText) {
              const numW1 = doc.widthOfString(figNumText);
              const capLeft1 = MARGIN + 4 + numW1 + 10;
              const capMaxW1 = photoAvailW - (capLeft1 - MARGIN) - 8;
              let disp1 = titleCaseCaption(capText);
              if (doc.widthOfString(disp1) > capMaxW1) {
                const keep1 = Math.floor((capMaxW1 / Math.max(1, doc.widthOfString(disp1))) * disp1.length);
                disp1 = disp1.slice(0, Math.max(1, keep1 - 1)) + "…";
              }
              doc.text(disp1, capLeft1 + Math.max(0, (capMaxW1 - doc.widthOfString(disp1)) / 2), boxY + 4, { lineBreak: false });
            }
            doc.fillColor("#000");
            doc.image(photoBuf, drawX, drawY, {''',
    '''            // White fill first (transparent PNGs), then the caption —
            // ONLY the caption (Title Case, reference body size): no
            // figure label, no section label, no filename.
            doc.rect(MARGIN, boxY, photoAvailW, boxH).fill("#ffffff");
            if (capText) {
              doc.font(FONT_BOLD).fontSize(FONT_SIZE_BODY).fillColor("#333");
              let disp1 = titleCaseCaption(capText);
              if (doc.widthOfString(disp1) > photoAvailW - 12) {
                const keep1 = Math.floor(((photoAvailW - 12) / Math.max(1, doc.widthOfString(disp1))) * disp1.length);
                disp1 = disp1.slice(0, Math.max(1, keep1 - 1)) + "…";
              }
              const w1 = doc.widthOfString(disp1);
              doc.text(disp1, MARGIN + Math.max(4, (photoAvailW - w1) / 2), boxY + 4, { lineBreak: false });
              doc.fillColor("#000");
            }
            doc.image(photoBuf, drawX, drawY, {''')

rep('''            // White fill first, then the "Figure 1" label + caption
            // (separate elements, Title Case), image and the border.
            doc.rect(MARGIN, boxY, photoAvailW, boxH).fill("#ffffff");
            doc.font(FONT_BOLD).fontSize(9).fillColor("#333");
            doc.text(figNumText, MARGIN + 4, boxY + 4, { lineBreak: false });
            if (capText) {
              const numW1 = doc.widthOfString(figNumText);
              const capLeft1 = MARGIN + 4 + numW1 + 10;
              const capMaxW1 = photoAvailW - (capLeft1 - MARGIN) - 8;
              let disp1 = titleCaseCaption(capText);
              if (doc.widthOfString(disp1) > capMaxW1) {
                const keep1 = Math.floor((capMaxW1 / Math.max(1, doc.widthOfString(disp1))) * disp1.length);
                disp1 = disp1.slice(0, Math.max(1, keep1 - 1)) + "…";
              }
              doc.text(disp1, capLeft1 + Math.max(0, (capMaxW1 - doc.widthOfString(disp1)) / 2), boxY + 4, { lineBreak: false });
            }
            doc.fillColor("#000");
            doc.image(photoBuf, drawX, drawY, {''',
    '''            // White fill first, then the caption — ONLY the caption
            // (Title Case, reference body size): no figure label, no
            // section label, no filename.
            doc.rect(MARGIN, boxY, photoAvailW, boxH).fill("#ffffff");
            if (capText) {
              doc.font(FONT_BOLD).fontSize(FONT_SIZE_BODY).fillColor("#333");
              let disp1 = titleCaseCaption(capText);
              if (doc.widthOfString(disp1) > photoAvailW - 12) {
                const keep1 = Math.floor(((photoAvailW - 12) / Math.max(1, doc.widthOfString(disp1))) * disp1.length);
                disp1 = disp1.slice(0, Math.max(1, keep1 - 1)) + "…";
              }
              const w1 = doc.widthOfString(disp1);
              doc.text(disp1, MARGIN + Math.max(4, (photoAvailW - w1) / 2), boxY + 4, { lineBreak: false });
              doc.fillColor("#000");
            }
            doc.image(photoBuf, drawX, drawY, {''')

# ── R11: no border box around logos that exist ──
rep('''  const drawLogoInBox = (logoPath: string | null, boxX: number, boxY: number, boxW: number, boxH: number, fallbackText: string) => {
    // Draw the container border (light grey)
    doc.rect(boxX, boxY, boxW, boxH).stroke("#ddd");
    if (logoPath && existsSync(logoPath)) {''',
    '''  const drawLogoInBox = (logoPath: string | null, boxX: number, boxY: number, boxW: number, boxH: number, fallbackText: string) => {
    // No container border when a real logo is drawn — the logo prints
    // clean with no line framing or crossing it. The placeholder box is
    // only drawn when the logo file is missing (keeps the slot visible).
    const hasLogo = Boolean(logoPath && existsSync(logoPath));
    if (!hasLogo) doc.rect(boxX, boxY, boxW, boxH).stroke("#ddd");
    if (hasLogo) {''')

open(P, "w").write(s)
print(f"patched {P}")
