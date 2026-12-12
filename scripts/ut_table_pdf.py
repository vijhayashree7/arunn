#!/usr/bin/env python3
"""UT thickness tables (round 34, part 3): PDF (covers the saved report and
the preview, which render this file) — mm unit on Nominal Thickness values
and subtle separators between readings, for BOTH the Vessel UT and Tank UT
tables. Headings already carry (mm).
"""

FAIL = []

def rep(src, old, new, count, tag):
    n = src.count(old)
    if n != count:
        FAIL.append(f"{tag}: expected {count}, found {n}")
        return src
    return src.replace(old, new)

F = "src/lib/pdf/pipeline-report.ts"
s = open(F).read()

# ── 3a. import utmFormatMm ──
s = rep(s, '''import {
  vutmMinOfSpots,
  vutmRowsFromReport,
  vutmWallLossPct,
  vutmWallLossDisplay,
  type VutmClockRow,
  type VesselOrientation,
} from "@/lib/vutm-rows";''', '''import {
  vutmMinOfSpots,
  vutmRowsFromReport,
  vutmWallLossPct,
  vutmWallLossDisplay,
  utmFormatMm,
  type VutmClockRow,
  type VesselOrientation,
} from "@/lib/vutm-rows";''', 1, "pdf import")

# ── 3b. VESSEL: separator gap constant ──
s = rep(s, '''        const uMinRowH = 22;
        const uPad = 5;''', '''        const uMinRowH = 22;
        const uPad = 5;
        // Extra vertical gap between readings inside a clock cell — the
        // separator line is drawn in the middle of this gap.
        const uSepGap = 6;''', 1, "vessel sep gap")

# ── 3c. VESSEL: nominal mm in infoDefs ──
s = rep(s, '''          const infoDefs: Array<[string, number]> = [
            [uCellText(clkRow.moc) || "—", uInfoW.moc],
            [uCellText(clkRow.componentType) || "—", uInfoW.comp],
            [uCellText(clkRow.componentId) || "—", uInfoW.id],
            [uCellText(clkRow.nominalThickness) || "—", uInfoW.nom],
          ];''', '''          const infoDefs: Array<[string, number]> = [
            [uCellText(clkRow.moc) || "—", uInfoW.moc],
            [uCellText(clkRow.componentType) || "—", uInfoW.comp],
            [uCellText(clkRow.componentId) || "—", uInfoW.id],
            [utmFormatMm(uCellText(clkRow.nominalThickness)) || "—", uInfoW.nom],
          ];''', 1, "vessel infoDefs mm")

# ── 3d. VESSEL: row height accounts for separator gaps ──
s = rep(s, '''          const clockLines = cells.map((g) =>
            Math.max(1, g.reduce((n, line) => n + wrapPdfCellLines(doc, line, Math.max(14, uClockW - 6), TABLE_FONT_REGULAR, TABLE_BODY_FONT).length, 0)));
          const rowH = Math.max(uMinRowH, uPad * 2 + Math.max(infoLines, ...clockLines) * TABLE_BODY_LINE_H);''', '''          const clockRowH = cells.map((g) => {
            const ln = g.reduce((n, line) => n + wrapPdfCellLines(doc, line, Math.max(14, uClockW - 6), TABLE_FONT_REGULAR, TABLE_BODY_FONT).length, 0);
            return ln * TABLE_BODY_LINE_H + Math.max(0, g.length - 1) * uSepGap;
          });
          const rowH = Math.max(uMinRowH, uPad * 2 + Math.max(infoLines * TABLE_BODY_LINE_H, ...clockRowH));''', 1, "vessel rowH")

# ── 3e. VESSEL: nominal mm in infoCells ──
s = rep(s, '''          const infoCells: Array<[string, number, "left" | "center", boolean]> = [
            [uCellText(clkRow.moc), uInfoW.moc, "left", false],
            [uCellText(clkRow.componentType), uInfoW.comp, "left", false],
            [uCellText(clkRow.componentId), uInfoW.id, "left", false],
            [uCellText(clkRow.nominalThickness), uInfoW.nom, "center", false],
          ];''', '''          const infoCells: Array<[string, number, "left" | "center", boolean]> = [
            [uCellText(clkRow.moc), uInfoW.moc, "left", false],
            [uCellText(clkRow.componentType), uInfoW.comp, "left", false],
            [uCellText(clkRow.componentId), uInfoW.id, "left", false],
            [utmFormatMm(uCellText(clkRow.nominalThickness)), uInfoW.nom, "center", false],
          ];''', 1, "vessel infoCells mm")

# ── 3f. VESSEL: per-reading separator lines ──
s = rep(s, '''            } else {
              // One reading per line (wrapped), vertically centred in the cell.
              doc.font(TABLE_FONT_REGULAR).fontSize(TABLE_BODY_FONT).fillColor("#000");
              const wrapped = lines.map((line) => wrapPdfCellLines(doc, line, Math.max(14, uClockW - 6), TABLE_FONT_REGULAR, TABLE_BODY_FONT)).flat();
              const blockH = wrapped.length * TABLE_BODY_LINE_H;
              let ly = y + Math.max(2, (rowH - blockH) / 2);
              for (const disp of wrapped) {
                doc.text(disp, cx + 3, ly, { width: Math.max(14, uClockW - 6), align: "center" });
                ly += TABLE_BODY_LINE_H;
              }
              doc.fillColor("#000");
            }''', '''            } else {
              // One reading per visual row (wrapped), vertically centred in
              // the cell, with a subtle separator line between consecutive
              // readings so individual values are easy to distinguish.
              doc.font(TABLE_FONT_REGULAR).fontSize(TABLE_BODY_FONT).fillColor("#000");
              const groups = lines.map((line) => wrapPdfCellLines(doc, line, Math.max(14, uClockW - 6), TABLE_FONT_REGULAR, TABLE_BODY_FONT));
              const blockH = groups.reduce((n, g) => n + g.length * TABLE_BODY_LINE_H, 0)
                + Math.max(0, groups.length - 1) * uSepGap;
              let ly = y + Math.max(2, (rowH - blockH) / 2);
              groups.forEach((g, gi) => {
                if (gi > 0) {
                  const sepY = ly - uSepGap / 2;
                  doc.save().moveTo(cx + 3, sepY).lineTo(cx + uClockW - 3, sepY)
                    .lineWidth(0.5).strokeColor("#d4d4d8").stroke().restore();
                }
                for (const disp of g) {
                  doc.text(disp, cx + 3, ly, { width: Math.max(14, uClockW - 6), align: "center" });
                  ly += TABLE_BODY_LINE_H;
                }
                if (gi < groups.length - 1) ly += uSepGap;
              });
              doc.fillColor("#000");
            }''', 1, "vessel reading separators")

# ── 3g. TANK: separator gap constant ──
s = rep(s, '''      const tMinRowH = 22;
      const tPad = 5;''', '''      const tMinRowH = 22;
      const tPad = 5;
      // Extra vertical gap between readings inside a clock cell — the
      // separator line is drawn in the middle of this gap.
      const tSepGap = 6;''', 1, "tank sep gap")

# ── 3h. TANK: nominal mm in infoDefs ──
s = rep(s, '''        const infoDefs: Array<[string, number]> = [
          [tCellText(row.moc) || "—", tInfoW.moc],
          [tCellText(row.componentType) || "—", tInfoW.comp],
          [tCellText(row.componentId) || "—", tInfoW.id],
          [tCellText(row.size) || "—", tInfoW.size],
          [tCellText(row.schedule) || "—", tInfoW.sched],
          [tCellText(row.nominalThickness) || "—", tInfoW.nom],
        ];''', '''        const infoDefs: Array<[string, number]> = [
          [tCellText(row.moc) || "—", tInfoW.moc],
          [tCellText(row.componentType) || "—", tInfoW.comp],
          [tCellText(row.componentId) || "—", tInfoW.id],
          [tCellText(row.size) || "—", tInfoW.size],
          [tCellText(row.schedule) || "—", tInfoW.sched],
          [utmFormatMm(tCellText(row.nominalThickness)) || "—", tInfoW.nom],
        ];''', 1, "tank infoDefs mm")

# ── 3i. TANK: row height accounts for separator gaps ──
s = rep(s, '''        const clockLines = cells.map((g) =>
          Math.max(1, g.reduce((n, line) => n + wrapPdfCellLines(doc, line, Math.max(14, tClockW - 6), TABLE_FONT_REGULAR, TABLE_BODY_FONT).length, 0)));
        const rowH = Math.max(tMinRowH, tPad * 2 + Math.max(infoLines, ...clockLines) * TABLE_BODY_LINE_H);''', '''        const clockRowH = cells.map((g) => {
          const ln = g.reduce((n, line) => n + wrapPdfCellLines(doc, line, Math.max(14, tClockW - 6), TABLE_FONT_REGULAR, TABLE_BODY_FONT).length, 0);
          return ln * TABLE_BODY_LINE_H + Math.max(0, g.length - 1) * tSepGap;
        });
        const rowH = Math.max(tMinRowH, tPad * 2 + Math.max(infoLines * TABLE_BODY_LINE_H, ...clockRowH));''', 1, "tank rowH")

# ── 3j. TANK: nominal mm in infoCells ──
s = rep(s, '''        const infoCells: Array<[string, number, "left" | "center", boolean]> = [
          [tCellText(row.moc), tInfoW.moc, "left", false],
          [tCellText(row.componentType), tInfoW.comp, "left", false],
          [tCellText(row.componentId), tInfoW.id, "left", false],
          [tCellText(row.size), tInfoW.size, "left", false],
          [tCellText(row.schedule), tInfoW.sched, "left", false],
          [tCellText(row.nominalThickness), tInfoW.nom, "center", false],
        ];''', '''        const infoCells: Array<[string, number, "left" | "center", boolean]> = [
          [tCellText(row.moc), tInfoW.moc, "left", false],
          [tCellText(row.componentType), tInfoW.comp, "left", false],
          [tCellText(row.componentId), tInfoW.id, "left", false],
          [tCellText(row.size), tInfoW.size, "left", false],
          [tCellText(row.schedule), tInfoW.sched, "left", false],
          [utmFormatMm(tCellText(row.nominalThickness)), tInfoW.nom, "center", false],
        ];''', 1, "tank infoCells mm")

# ── 3k. TANK: per-reading separator lines ──
s = rep(s, '''          } else {
            // One reading per line (wrapped), vertically centred in the cell.
            doc.font(TABLE_FONT_REGULAR).fontSize(TABLE_BODY_FONT).fillColor("#000");
            const wrapped = lines.map((line) => wrapPdfCellLines(doc, line, Math.max(14, tClockW - 6), TABLE_FONT_REGULAR, TABLE_BODY_FONT)).flat();
            const blockH = wrapped.length * TABLE_BODY_LINE_H;
            let ly = y + Math.max(2, (rowH - blockH) / 2);
            for (const disp of wrapped) {
              doc.text(disp, cx + 3, ly, { width: Math.max(14, tClockW - 6), align: "center" });
              ly += TABLE_BODY_LINE_H;
            }
            doc.fillColor("#000");
          }''', '''          } else {
            // One reading per visual row (wrapped), vertically centred in
            // the cell, with a subtle separator line between consecutive
            // readings so individual values are easy to distinguish.
            doc.font(TABLE_FONT_REGULAR).fontSize(TABLE_BODY_FONT).fillColor("#000");
            const groups = lines.map((line) => wrapPdfCellLines(doc, line, Math.max(14, tClockW - 6), TABLE_FONT_REGULAR, TABLE_BODY_FONT));
            const blockH = groups.reduce((n, g) => n + g.length * TABLE_BODY_LINE_H, 0)
              + Math.max(0, groups.length - 1) * tSepGap;
            let ly = y + Math.max(2, (rowH - blockH) / 2);
            groups.forEach((g, gi) => {
              if (gi > 0) {
                const sepY = ly - tSepGap / 2;
                doc.save().moveTo(cx + 3, sepY).lineTo(cx + tClockW - 3, sepY)
                  .lineWidth(0.5).strokeColor("#d4d4d8").stroke().restore();
              }
              for (const disp of g) {
                doc.text(disp, cx + 3, ly, { width: Math.max(14, tClockW - 6), align: "center" });
                ly += TABLE_BODY_LINE_H;
              }
              if (gi < groups.length - 1) ly += tSepGap;
            });
            doc.fillColor("#000");
          }''', 1, "tank reading separators")

open(F, "w").write(s)
if FAIL:
    print("\n".join(FAIL))
    raise SystemExit(1)
print("pdf part applied OK")
