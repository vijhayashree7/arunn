#!/usr/bin/env python3
"""Redesign the NO-primary-photo first page of the downloaded inspection
report PDF (src/lib/pdf/pipeline-report.ts):

- The information table now FILLS the band between the page header and the
  sign-off block: every row grows evenly (capped, with natural floors for
  wrapped rows) so the table occupies a substantial, evenly spaced portion
  of the page and sits in the middle section.
- Cell text is vertically centered inside the grown rows.
- Nothing else changes: header/logos, the WITH-photo layout, the shared
  sign-off block (3 equal columns at the page bottom) and all report
  content are untouched.
"""
P = 'src/lib/pdf/pipeline-report.ts'
src = open(P).read()

start_marker = '  if (!hasPrimaryPhoto) {\n    // ═══ Case 2 — NO primary photograph ═══'
end_marker = '\n  } else if (isTankOrVesselLayout) {'
i = src.find(start_marker)
j = src.find(end_marker, i)
assert i != -1 and j != -1, 'Case 2 block not found'
old_block = src[i:j]
assert 'totalH = measured.reduce' in old_block and 'bandTop = cursorY + 8' in old_block, 'unexpected block content'

NEW_BLOCK = '''  if (!hasPrimaryPhoto) {
    // ═══ Case 2 — NO primary photograph ═══
    // One unified two-column Label | Value table for every report family
    // (Tank / Vessel / Piping). Every report field is shown — a field the
    // form left empty renders as "—", so no report information is omitted.
    //
    // The table FILLS the band between the page header and the sign-off
    // block: row heights are grown evenly (capped so single-line rows are
    // never stretched into slabs; wrapped rows keep their natural height)
    // so the grid spans the full page width and a substantial, evenly
    // spaced portion of the page height. Any room left over after the cap
    // is centered between the header and the sign-off, so the page reads
    // as a balanced, complete report page — header → information table →
    // sign-off — without large blank bands anywhere.
    const tvLabelW = orientation === "landscape" ? 190 : 150;
    const tvValueW = usableW - tvLabelW;
    // Measure pass — natural (content) height of every row, identical
    // math to the draw pass so the distributed heights are exact.
    const measured = infoRows.map(([label, rawValue]) => {
      const prominent = label === "Client" || label === "Plant Name";
      doc.font(FONT_BOLD).fontSize(fontSizeInfo);
      const labelH = doc.heightOfString(label, { width: tvLabelW - 2 * cellPad });
      doc.font(prominent ? FONT_BOLD : FONT_REGULAR)
        .fontSize(prominent ? fontSizeProminent : fontSizeInfo);
      const valStr = String(rawValue ?? "").trim() === "" ? "—" : String(rawValue);
      const valH = doc.heightOfString(valStr, { width: tvValueW - 2 * cellPad });
      return {
        label,
        valStr,
        prominent,
        labelH,
        valH,
        naturalH: Math.max(22, Math.max(labelH, valH) + cellPad * 2),
        rowH: 0,
      };
    });
    // Height distribution: start from the natural heights, then grow every
    // row by the SAME amount toward the available band height. Wrapped rows
    // (e.g. Client Details) keep at least their natural height via the
    // Math.max below; the cap keeps single-line rows from ballooning.
    const gapAbove = 10; // breathing room under the page header band
    const gapBelow = 14; // breathing room above the sign-off separator
    const bandTop = cursorY + gapAbove;
    const bandH = Math.max(0, maxRowY - gapBelow - bandTop);
    const naturalTotal = measured.reduce((acc, m) => acc + m.naturalH, 0);
    const ROW_H_CAP = 44;
    const minNatural = measured.length
      ? Math.min(...measured.map((m) => m.naturalH))
      : 0;
    const grow = measured.length && bandH > naturalTotal
      ? Math.max(
          0,
          Math.min(
            ROW_H_CAP - minNatural,
            Math.floor((bandH - naturalTotal) / measured.length),
          ),
        )
      : 0;
    for (const m of measured) m.rowH = Math.max(m.naturalH, Math.min(ROW_H_CAP, m.naturalH + grow));
    const totalH = measured.reduce((acc, m) => acc + m.rowH, 0);
    // Center whatever room is left (after the cap) between the header and
    // the sign-off, splitting the remaining whitespace evenly.
    cursorY = bandTop + Math.max(0, Math.floor((bandH - totalH) / 2));
    for (const m of measured) {
      // Never let the table overlap the sign-off block.
      if (cursorY + m.rowH > maxRowY) break;
      // Vertically center each cell's text inside its grown row.
      const labelY = cursorY + Math.max(cellPad - 2, (m.rowH - m.labelH) / 2);
      const valueY = cursorY + Math.max(cellPad - 2, (m.rowH - m.valH) / 2);
      doc.font(FONT_BOLD).fontSize(fontSizeInfo).fillColor("#000");
      doc.rect(MARGIN, cursorY, tvLabelW, m.rowH).stroke("#888");
      doc.text(m.label, MARGIN + cellPad, labelY, {
        width: tvLabelW - 2 * cellPad,
        align: "left",
      });
      doc.font(m.prominent ? FONT_BOLD : FONT_REGULAR)
        .fontSize(m.prominent ? fontSizeProminent : fontSizeInfo);
      doc.rect(MARGIN + tvLabelW, cursorY, tvValueW, m.rowH).stroke("#888");
      doc.text(m.valStr, MARGIN + tvLabelW + cellPad, valueY, {
        width: tvValueW - 2 * cellPad,
        align: "left",
      });
      cursorY += m.rowH;
    }'''

open(P, 'w').write(src[:i] + NEW_BLOCK + src[j:])
print('Case 2 block replaced:', len(old_block), '→', len(NEW_BLOCK), 'chars')
