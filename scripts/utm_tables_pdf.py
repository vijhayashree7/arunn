#!/usr/bin/env python3
"""UT thickness tables (round 32), part 1: data layer + PDF.

- vutm-rows.ts: BOTH orientations now parse/normalize/persist as the
  unified clock-row shape (c12=12/North, c3=3/East, c6=6/South, c9=9/West
  — the pre-existing DIRECTION_TO_CLOCK mapping). Legacy vertical
  direction rows convert transparently on load (clockRowFromDirectionRow).
- PDF VESSEL_UTM: one table implementation for both orientations —
  horizontal keeps "12/3/6/9 O'clock", vertical shows North/East/South/West.
- PDF TANK_UTM: table matches the vessel horizontal table (MOC | Component
  Type | Component ID | Pipe Size | Schedule | Nominal | clock readings |
  Minimum Thickness | Wall Loss gated by tutmWallLossInReport)."""

FAIL = []

def rep(src, old, new, count, tag):
    n = src.count(old)
    if n != count:
        FAIL.append(f"{tag}: expected {count}, found {n}")
        return src
    return src.replace(old, new)

# ═══ 1. src/lib/vutm-rows.ts ═══
P = "src/lib/vutm-rows.ts"
s = open(P).read()

def rep_or_skip(src, old, new, tag="edit"):
    if src.count(old) == 0:
        if src.count(new) == 1:
            print(f"{tag}: already applied, skipping")
            return src
        FAIL.append(f"{tag}: neither old nor new text found")
        return src
    return src.replace(old, new, 1)

# 1a. normalizeVutmRows: vertical also normalizes to clock rows (legacy
# direction rows map north→c12, east→c3, south→c6, west→c9 via
# clockRowFromDirectionRow).
s = rep_or_skip(s, """  const vertical = orientation === "VERTICAL";

  let rows: VutmRow[];
  if (vertical) {
    const dirRows = records.flatMap((r): VutmDirectionRow[] => {
      if (isClockRowLike(r)) return directionRowsFromClockRow(r);
      if (isLegacyNozzleRow(r)) {
        // Legacy nozzle spots → one direction row per spot (N/E/S/W).
        const base = normalizeDirectionRow(r);
        const spots = legacySpotsToReadings(r).filter((s) => s !== "");
        if (spots.length === 0) return [{ ...base, direction: "", readings: [""], min: "" }];
        const order = ["North", "East", "South", "West"];
        return spots.map((s, i) => ({
          ...base,
          direction: order[i] ?? "",
          readings: [s],
          min: vutmMinOfSpots(s),
        }));
      }
      return [normalizeDirectionRow(r)];
    });
    rows = mergeDirectionRows(dirRows);
  } else {
    const clockRows = records.map((r): VutmClockRow => {
      if (isClockRowLike(r)) return normalizeClockRow(r);
      if (isLegacyDirectionRow(r) || isLegacyDishRow(r) || isLegacyNozzleRow(r)) {
        return clockRowFromDirectionRow(r);
      }
      return normalizeClockRow(r);
    });
    rows = mergeClockRows(clockRows);
  }""",
"""  // Both orientations use the ONE clock-row shape. The reading columns
  // are displayed as 12/3/6/9 O'clock (HORIZONTAL) or North/East/South/
  // West (VERTICAL) — same underlying c12/c3/c6/c9 fields and the same
  // mapping the report has always used (north = 12 o'clock, east = 3
  // o'clock, south = 6 o'clock, west = 9 o'clock). Legacy vertical
  // direction rows convert transparently via clockRowFromDirectionRow.
  const rows: VutmRow[] = mergeClockRows(records.map((r): VutmClockRow => {
    if (isClockRowLike(r)) return normalizeClockRow(r);
    if (isLegacyDirectionRow(r) || isLegacyDishRow(r) || isLegacyNozzleRow(r)) {
      return clockRowFromDirectionRow(r);
    }
    return normalizeClockRow(r);
  }));""")

# 1b. emptyVutmRow: vertical returns a clock row too.
s = rep_or_skip(s, """export function emptyVutmRow(orientation?: VesselOrientation | null): VutmRow {
  if (orientation === "VERTICAL") {
    return {
      moc: "",
      componentType: "",
      componentId: "",
      nominalThickness: "",
      size: "",
      schedule: "",
      direction: "",
      readings: [""],
      min: "",
    };
  }
  return {""",
"""export function emptyVutmRow(_orientation?: VesselOrientation | null): VutmRow {
  // ONE row shape for both orientations (HORIZONTAL and VERTICAL both
  // use the clock-position grid; vertical labels the columns
  // North/East/South/West).
  return {""")

open(P, "w").write(s)

# ═══ 2. src/lib/pdf/pipeline-report.ts ═══
P = "src/lib/pdf/pipeline-report.ts"
lines = open(P).read().split("\n")

def splice(ln_start, ln_end, tag, expect_start=None, expect_end=None):
    """Remove lines ln_start..ln_end (1-based, inclusive) after checking anchors."""
    a = lines[ln_start - 1]
    b = lines[ln_end - 1]
    ok = True
    if expect_start and not a.lstrip().startswith(expect_start):
        FAIL.append(f"{tag} start anchor mismatch @ {ln_start}: {a!r}")
        ok = False
    if expect_end and not b.lstrip().startswith(expect_end):
        FAIL.append(f"{tag} end anchor mismatch @ {ln_end}: {b!r}")
        ok = False
    if ok:
        del lines[ln_start - 1:ln_end]

# 2a. Delete the vessel VERTICAL direction-row block, located by anchors
# (line numbers drift between rounds): from `if (utmIsVertical) {` up to
# and including the `} else {` that precedes the horizontal comment, plus
# the else-block's closing `}` before the TANK_DPT branch.
def find_line(pred, tag):
    for i, ln in enumerate(lines):
        if pred(ln.rstrip()):
            return i
    FAIL.append(f"anchor not found: {tag}")
    return -1

i_start = find_line(lambda ln: ln.lstrip().startswith("if (utmIsVertical) {"), "utmIsVertical open")
i_else = -1
if i_start >= 0:
    for i in range(i_start, len(lines) - 1):
        if lines[i].rstrip() == "      } else {" and "HORIZONTAL: clock-position table" in lines[i + 1]:
            i_else = i
            break
    if i_else < 0:
        FAIL.append("anchor not found: vertical else-close")
i_tank = find_line(lambda ln: ln.lstrip().startswith('} else if (reportType === "TANK_DPT") {'), "TANK_DPT branch")
if i_start >= 0 and i_else > i_start and i_tank > i_else:
    i_else_close = i_tank - 4  # else-close `      }` sits 4 lines above the branch
    if lines[i_else_close].rstrip() != "      }":
        FAIL.append(f"else-close anchor mismatch @ {i_else_close + 1}: {lines[i_else_close]!r}")
    else:
        del lines[i_start:i_else + 1]        # `if (...) {` … `} else {`
        # the else-close `      }` shifted up by the deleted span
        del lines[i_else_close - (i_else - i_start + 1)]
s = "\n".join(lines)

# 2b. Clock labels per orientation + section heading text.
s = rep(s, """        const uHeadDefs: Array<[string, number]> = [
          ["MOC", uInfoW.moc],
          ["Component\\nType", uInfoW.comp],
          ["Component\\nID", uInfoW.id],
          ["Nominal\\nThickness\\n(mm)", uInfoW.nom],
          ["12 O'clock", uClockW],
          ["3 O'clock", uClockW],
          ["6 O'clock", uClockW],
          ["9 O'clock", uClockW],
          ["Minimum\\nThickness\\n(mm)", uInfoW.min],
        ];""",
"""        // Reading-column labels follow the orientation: clock positions
        // (HORIZONTAL) or compass directions (VERTICAL) over the same
        // c12/c3/c6/c9 fields (north=12, east=3, south=6, west=9).
        const utmClockLabels = utmIsVertical
          ? ["North", "East", "South", "West"]
          : ["12 O'clock", "3 O'clock", "6 O'clock", "9 O'clock"];
        const uHeadDefs: Array<[string, number]> = [
          ["MOC", uInfoW.moc],
          ["Component\\nType", uInfoW.comp],
          ["Component\\nID", uInfoW.id],
          ["Nominal\\nThickness\\n(mm)", uInfoW.nom],
          [utmClockLabels[0], uClockW],
          [utmClockLabels[1], uClockW],
          [utmClockLabels[2], uClockW],
          [utmClockLabels[3], uClockW],
          ["Minimum\\nThickness\\n(mm)", uInfoW.min],
        ];""", 1, "uHeadDefs labels")

s = rep(s, """        doc.text("Component Measurements (Clock Positions)", MARGIN, y);
        doc.fillColor("#000");
        y += 16;
        if (utmRows.length > 0) {
          drawUtmRowsHeader(y);""",
"""        doc.text(utmIsVertical
          ? "Component Measurements (Directions)"
          : "Component Measurements (Clock Positions)", MARGIN, y);
        doc.fillColor("#000");
        y += 16;
        if (utmRows.length > 0) {
          drawUtmRowsHeader(y);""", 1, "vessel section heading")

# 2c. Remove the now-unused VutmDirectionRow import.
s = rep(s, """  type VutmClockRow,
  type VutmDirectionRow,""", """  type VutmClockRow,""", 1, "VutmDirectionRow import")

# 2d. TANK_UTM table → vessel-horizontal structure.
s = rep(s, """    const tutmUsableW = pageW - 2 * MARGIN;
    const tutmAccent = "#1f2937"; // dark neutral slate — unified light-blue theme""",
"""    const tutmUsableW = pageW - 2 * MARGIN;
    const tutmAccent = "#1f2937"; // dark neutral slate — unified light-blue theme
    // Wall Loss (%) column appears only when the "Include in Final
    // Report" checkbox is enabled (default: included, same as Vessel UT).
    const tutmShowWallLoss = (tutmReport as { tutmWallLossInReport?: boolean }).tutmWallLossInReport !== false;""", 1, "tutmShowWallLoss")

s = rep(s, """      const tInfoW = orientation === "landscape"
        ? { moc: 62, comp: 80, id: 60, nom: 46, min: 48 }
        : { moc: 46, comp: 58, id: 44, nom: 34, min: 38 };
      const tInfoSum = tInfoW.moc + tInfoW.comp + tInfoW.id + tInfoW.nom + tInfoW.min;""",
"""      const tInfoW = orientation === "landscape"
        ? { moc: 62, comp: 80, id: 52, size: 50, sched: 44, nom: 46, min: 48, wl: 40 }
        : { moc: 46, comp: 58, id: 40, size: 44, sched: 38, nom: 34, min: 38, wl: 34 };
      const tInfoSum = tInfoW.moc + tInfoW.comp + tInfoW.id + tInfoW.size + tInfoW.sched
        + tInfoW.nom + tInfoW.min + (tutmShowWallLoss ? tInfoW.wl : 0);""", 1, "tInfoW")

s = rep(s, """      const tHeadDefs: Array<[string, number]> = [
        ["MOC", tInfoW.moc],
        ["Course / Section", tInfoW.comp],
        ["Plate / Location ID", tInfoW.id],
        ["Nominal\\nThickness\\n(mm)", tInfoW.nom],
        ["12 O'clock", tClockW],
        ["3 O'clock", tClockW],
        ["6 O'clock", tClockW],
        ["9 O'clock", tClockW],
        ["Minimum\\nMeasured\\n(mm)", tInfoW.min],
      ];""",
"""      // Same column set as the Vessel UT horizontal table (MOC |
      // Component Type | Component ID | Pipe Size | Schedule | Nominal |
      // clock readings | Minimum Thickness | Wall Loss).
      const tHeadDefs: Array<[string, number]> = [
        ["MOC", tInfoW.moc],
        ["Component\\nType", tInfoW.comp],
        ["Component\\nID", tInfoW.id],
        ["Pipe Size", tInfoW.size],
        ["Schedule", tInfoW.sched],
        ["Nominal\\nThickness\\n(mm)", tInfoW.nom],
        ["12 O'clock", tClockW],
        ["3 O'clock", tClockW],
        ["6 O'clock", tClockW],
        ["9 O'clock", tClockW],
        ["Minimum\\nThickness\\n(mm)", tInfoW.min],
      ];
      if (tutmShowWallLoss) tHeadDefs.push(["Wall\\nLoss\\n(%)", tInfoW.wl]);""", 1, "tHeadDefs")

s = rep(s, """      doc.text("Course / Plate Measurements (Clock Positions)", MARGIN, y);""",
"""      doc.text("Component Measurements (Clock Positions)", MARGIN, y);""", 1, "tank section heading")

s = rep(s, """        const infoDefs: Array<[string, number]> = [
          [tCellText(row.moc) || "—", tInfoW.moc],
          [tCellText(row.componentType) || "—", tInfoW.comp],
          [tCellText(row.componentId) || "—", tInfoW.id],
          [tCellText(row.nominalThickness) || "—", tInfoW.nom],
        ];""",
"""        const infoDefs: Array<[string, number]> = [
          [tCellText(row.moc) || "—", tInfoW.moc],
          [tCellText(row.componentType) || "—", tInfoW.comp],
          [tCellText(row.componentId) || "—", tInfoW.id],
          [tCellText(row.size) || "—", tInfoW.size],
          [tCellText(row.schedule) || "—", tInfoW.sched],
          [tCellText(row.nominalThickness) || "—", tInfoW.nom],
        ];""", 1, "tank infoDefs")

s = rep(s, """        const infoCells: Array<[string, number, "left" | "center", boolean]> = [
          [tCellText(row.moc), tInfoW.moc, "left", false],
          [tCellText(row.componentType), tInfoW.comp, "left", false],
          [tCellText(row.componentId), tInfoW.id, "left", false],
          [tCellText(row.nominalThickness), tInfoW.nom, "center", false],
        ];""",
"""        const infoCells: Array<[string, number, "left" | "center", boolean]> = [
          [tCellText(row.moc), tInfoW.moc, "left", false],
          [tCellText(row.componentType), tInfoW.comp, "left", false],
          [tCellText(row.componentId), tInfoW.id, "left", false],
          [tCellText(row.size), tInfoW.size, "left", false],
          [tCellText(row.schedule), tInfoW.sched, "left", false],
          [tCellText(row.nominalThickness), tInfoW.nom, "center", false],
        ];""", 1, "tank infoCells")

s = rep(s, """        drawTutmCell(minVal || "—", cx, y, tInfoW.min, rowH, "center", true);
        doc.fillColor("#000");
        y += rowH;
      }
      y += 8;""",
"""        drawTutmCell(minVal || "—", cx, y, tInfoW.min, rowH, "center", true);
        if (tutmShowWallLoss) {
          cx += tInfoW.min;
          doc.moveTo(cx, y).lineTo(cx, y + rowH).stroke(TABLE_INNER_BORDER);
          drawTutmCell(
            vutmWallLossDisplay(vutmWallLossPct(String(row.nominalThickness ?? ""), minVal)),
            cx, y, tInfoW.wl, rowH, "center", true,
          );
        }
        doc.fillColor("#000");
        y += rowH;
      }
      y += 8;""", 1, "tank wall-loss cell")

open(P, "w").write(s)

if FAIL:
    print("\n".join(FAIL))
    raise SystemExit(1)
print("part 1 (vutm-rows + PDF) applied OK")
