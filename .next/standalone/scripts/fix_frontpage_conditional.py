#!/usr/bin/env python3
"""Conditional front-page layout (req: all Piping/Vessel/Tank report types).

Per the user's two reference screenshots:
  - NO inspection photograph → TWO-column Label | Value table, one field per
    row, Sign-Off at the bottom of the first page (Screenshot 1).
  - Inspection photograph(s) uploaded → FOUR-column Label | Value | Label |
    Value compact grid + figure/photo section (Screenshot 2).

The no-photo branch already renders every family that way. The deviation was
the WITH-photo case: Tank / Vessel reports rendered a two-column table while
Piping (and DPT) used the four-column grid. This script removes that branch
so EVERY family uses the four-column grid whenever a primary photograph is
uploaded. Metro reports are a separate generator (metro-report.ts) — untouched.
"""
P = "src/lib/pdf/pipeline-report.ts"
src = open(P).read()


def rep(old, new, count=1):
    global src
    n = src.count(old)
    assert n == count, f"expected {count}, found {n}: {old[:80]!r}"
    src = src.replace(old, new)


# ── 1. drop the now-unused dptFourCol flag ──
rep(
    '  const isDptFrontPage = reportType === "VESSEL_DPT" || reportType === "TANK_DPT";\n'
    "  const dptFourCol = isDptFrontPage && hasPrimaryPhoto;\n",
    '  const isDptFrontPage = reportType === "VESSEL_DPT" || reportType === "TANK_DPT";\n',
)

# ── 2. header comment: describe the conditional layout accurately ──
rep(
    """  // Tank / Vessel reports: a clean two-column Label | Value table — ONE
  // pair per row, consistently aligned label and value columns, compact
  // spacing (no two-pairs grid, no filler cells, no empty values — the
  // shared builder already skips valueless rows).
  // Piping keeps its established two-pairs-per-row grid below, unchanged.
  const isTankOrVesselLayout =
    reportType.startsWith("TANK_") || reportType.startsWith("VESSEL_");""",
    """  // ── CONDITIONAL FRONT-PAGE LAYOUT (all Piping / Vessel / Tank types) ──
  // NO inspection photograph  → two-column Label | Value table, ONE field
  //   per row, rows filling the band, Sign-Off at the bottom of page 1.
  // Inspection photo uploaded → compact FOUR-column Label | Value | Label |
  //   Value grid for EVERY family, followed by the figure/photo section.
  // The photo section and sign-off below are family-agnostic.
  const isTankOrVesselLayout =
    reportType.startsWith("TANK_") || reportType.startsWith("VESSEL_");""",
)

# ── 3. remove the tank/vessel two-column WITH-photo branch ──
rep(
    """  } else if (isTankOrVesselLayout && !dptFourCol) {
    const tvLabelW = orientation === "landscape" ? 190 : 150;
    const tvValueW = usableW - tvLabelW;
    for (const [label, rawValue] of infoRows) {
      doc.font(FONT_BOLD).fontSize(fontSizeInfo);
      const labelH = doc.heightOfString(label, { width: tvLabelW - 2 * cellPad });
      doc.font(FONT_REGULAR).fontSize(fontSizeInfo);
      const valStr = String(rawValue ?? "").trim() === "" ? "—" : String(rawValue);
      const valH = doc.heightOfString(valStr, { width: tvValueW - 2 * cellPad });
      const rowH = Math.max(20, Math.max(labelH, valH) + cellPad * 2);

      // If this row would overlap the sign-off area, stop the info grid here.
      if (cursorY + rowH > maxRowY) break;

      doc.font(FONT_BOLD).fontSize(fontSizeInfo).fillColor("#000");
      doc.rect(MARGIN, cursorY, tvLabelW, rowH).stroke("#888");
      doc.text(label, MARGIN + cellPad, cursorY + cellPad, {
        width: tvLabelW - 2 * cellPad, align: "left", height: rowH - 2 * cellPad,
      });
      doc.font(FONT_REGULAR).fontSize(fontSizeInfo);
      doc.rect(MARGIN + tvLabelW, cursorY, tvValueW, rowH).stroke("#888");
      doc.text(valStr, MARGIN + tvLabelW + cellPad, cursorY + cellPad, {
        width: tvValueW - 2 * cellPad, align: "left", height: rowH - 2 * cellPad,
      });

      cursorY += rowH;
    }
  }
  // Case 1 (photograph present) — Piping keeps its established
  // two-pairs-per-row grid, unchanged.
  if ((!isTankOrVesselLayout || dptFourCol) && hasPrimaryPhoto)""",
    """  }
  // Case 1 (photograph present) — the compact FOUR-column Label | Value |
  // Label | Value grid for EVERY family (Piping, Vessel, Tank), matching
  // the photo-enabled first-page reference layout.
  if (hasPrimaryPhoto)""",
)

open(P, "w").write(src)
print("conditional front-page layout applied")
print("  dptFourCol refs left:", src.count("dptFourCol"))
print("  isTankOrVesselLayout refs kept:", src.count("isTankOrVesselLayout"))
