"""Replace the old drawGrid block (lines 370-475) in ut-gov-report.ts with the clean spanned-grid renderer."""
path = "/home/z/my-project/src/lib/pdf/ut-gov-report.ts"
lines = open(path, encoding="utf8").read().split("\n")
# lines list is 0-based; file lines 370..475 -> idx 369..474
start, end = 369, 475  # idx slice end exclusive covers file line 475
assert lines[369].strip().startswith("const drawGrid = ("), lines[369]
assert "Current y of the page cursor" in lines[476], lines[476]

new_block = '''  const drawGrid = (
    widths: number[],
    rows: GridRow[],
    opts: { size?: number; lineH?: number; minRowH?: number; onNewPage: () => void },
  ): void => {
    const size = opts.size ?? TECH_PT;
    const minRowH = opts.minRowH ?? 0;
    const colX: number[] = [MARGIN];
    for (const w of widths) colX.push(colX[colX.length - 1] + w);
    const totalCols = widths.length;

    const headerCount = rows.findIndex((r) => !r.header);
    const headerRows = headerCount < 0 ? rows : rows.slice(0, headerCount);

    // Row heights: measured from the row's own single-row cells (font-aware);
    // rows fully covered by spans from above keep their measured height.
    const heights = rows.map((r) => {
      if (r.h) return r.h;
      let h = Math.max(minRowH, 2 * GRID_PAD + size * 1.25);
      for (const c of r.cells) {
        if ((c.rowSpan ?? 1) > 1) continue;
        const cSize = c.size ?? size;
        const span = c.colSpan ?? 1;
        const idx = colIndexOf(r, c);
        const cw = widths.slice(idx, idx + span).reduce((a, b) => a + b, 0);
        const cLines = wrapCell(doc, c.text, cw - 2 * GRID_PAD, (c.bold ?? false) ? FONT_BOLD : FONT_REGULAR, cSize);
        h = Math.max(h, cLines.length * (cSize * 1.25) + 2 * GRID_PAD);
      }
      return h;
    });

    function colIndexOf(r: GridRow, target: GridCell): number {
      // Column position = next free column, accounting for spans from the
      // rows above (rowSpan continuation) and colSpans to the left.
      const rowIdx = rows.indexOf(r);
      const covered = new Set<number>();
      for (let i = 0; i < rowIdx; i++) {
        let c = 0;
        for (const cc of rows[i].cells) {
          const rs = cc.rowSpan ?? 1;
          if (rs > 1 && i + rs > rowIdx) {
            for (let k = 0; k < (cc.colSpan ?? 1); k++) covered.add(c + k);
          }
          c += cc.colSpan ?? 1;
        }
      }
      let c = 0;
      for (const cc of r.cells) {
        if (cc === target) {
          while (covered.has(c)) c += 1;
          return c;
        }
        c += cc.colSpan ?? 1;
      }
      while (covered.has(c)) c += 1;
      return c;
    }

    // Enlarge the last spanned row when a rowSpan cell needs more height.
    rows.forEach((r, ri) => {
      for (const c of r.cells) {
        const rs = c.rowSpan ?? 1;
        if (rs <= 1) continue;
        const span = c.colSpan ?? 1;
        const idx = colIndexOf(r, c);
        const cw = widths.slice(idx, idx + span).reduce((a, b) => a + b, 0);
        const cSize = c.size ?? size;
        const cLines = wrapCell(doc, c.text, cw - 2 * GRID_PAD, (c.bold ?? false) ? FONT_BOLD : FONT_REGULAR, cSize);
        const need = cLines.length * (cSize * 1.25) + 2 * GRID_PAD;
        let have = 0;
        for (let k = ri; k < Math.min(ri + rs, heights.length); k++) have += heights[k];
        if (have < need) heights[Math.min(ri + rs - 1, heights.length - 1)] += need - have;
      }
    });

    const drawCell = (c: GridCell, rowIdx: number, x: number, w: number, yTop: number, h: number): void => {
      const cSize = c.size ?? size;
      const cLineH = cSize * 1.25;
      if (c.fill) doc.rect(x, yTop, w, h).fillAndStroke(c.fill, BORDER);
      else doc.rect(x, yTop, w, h).stroke(BORDER);
      const font = (c.bold ?? false) ? FONT_BOLD : FONT_REGULAR;
      const lines = wrapCell(doc, c.text, w - 2 * GRID_PAD, font, cSize);
      doc.font(font).fontSize(cSize).fillColor(c.red ? RED_TEXT : "#000");
      let ly = yTop + (h - lines.length * cLineH) / 2 + 2;
      for (const ln of lines) {
        doc.text(ln, x + GRID_PAD, ly, { width: w - 2 * GRID_PAD, align: c.align ?? "center", lineBreak: false });
        ly += cLineH;
      }
      doc.fillColor("#000");
    };

    const drawRow = (ri: number, yTop: number): void => {
      const r = rows[ri];
      let c = 0;
      for (const cell of r.cells) {
        while (isCovered(ri, c)) c += 1;
        const span = cell.colSpan ?? 1;
        const rs = cell.rowSpan ?? 1;
        const x = colX[c];
        const w = widths.slice(c, c + span).reduce((a, b) => a + b, 0);
        const h = heights.slice(ri, ri + rs).reduce((a, b) => a + b, 0);
        drawCell(cell, ri, x, w, yTop, h);
        c += span;
      }
      function isCovered(ri2: number, col: number): boolean {
        for (let i = 0; i < ri2; i++) {
          let cc = 0;
          for (const cell of rows[i].cells) {
            const rs = cell.rowSpan ?? 1;
            const span = cell.colSpan ?? 1;
            if (rs > 1 && i + rs > ri2 && col >= cc && col < cc + span) return true;
            cc += span;
          }
        }
        return false;
      }
    };

    const drawHeaderBlock = (yTop: number): number => {
      let y = yTop;
      for (let i = 0; i < headerRows.length; i++) {
        drawRow(i, y);
        y += heights[i];
      }
      return y;
    };

    // Data rows split at row boundaries; the header block repeats.
    let y = curY;
    if (headerRows.length > 0) {
      if (y + headerH > CONTENT_BOTTOM) { opts.onNewPage(); y = curY; }
      y = drawHeaderBlock(y);
    }
    for (let i = headerRows.length; i < rows.length; i++) {
      if (y + heights[i] > CONTENT_BOTTOM) {
        opts.onNewPage();
        y = curY;
        if (headerRows.length > 0) y = drawHeaderBlock(y);
      }
      drawRow(i, y);
      y += heights[i];
    }
    const headerH = headerRows.reduce((a, r, i) => a + heights[i], 0);
    void headerH;
    curY = y;
  };'''

lines[start:end] = new_block.split("\n")
open(path, "w", encoding="utf8").write("\n".join(lines))
print("replaced", end - start, "lines with", len(new_block.split(chr(10))), "lines")
