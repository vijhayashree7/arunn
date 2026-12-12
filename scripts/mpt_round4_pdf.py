#!/usr/bin/env python3
"""Round-4 MPT overhaul — PDF branches (Piping / Vessel / Tank).

- Parameter rows: Type of Instrument (dropdown field) + Instrument Serial No.
  + Type of Magnetization; Yoke Lifting Capacity only for the electromagnetic
  yoke; units (°C / mm / minutes) for the piping branch; "Lightning" typo fix.
- Empty fields are omitted instead of printing a "—" filler row.
- Consumables: 3-column table (Consumable | Make | Product / Description),
  Lot Number / Expiry Date columns removed, second row renamed to
  "Wet Magnetic Particle Ink / Suspension", adaptive row height so the long
  label wraps. Piping's single-text consumables get the same Make / Product
  table (legacy combined text falls back into the Make column).
"""
import sys

PDF = "src/lib/pdf/pipeline-report.ts"
s = open(PDF).read()

def rep(old, new, count=1):
    global s
    if old not in s and (new in s if isinstance(new, str) else False):
        print(f"skip (already applied): {old[:70]!r}")
        return
    n = s.count(old)
    if n != count:
        print(f"ANCHOR FAIL ({n}x, want {count}): {old[:90]!r}")
        sys.exit(1)
    s = s.replace(old, new)

def param_list(rep_var: str, indent: str = "        ") -> str:
    return f'''{indent}["Surface Preparation", {rep_var}.{"{"}p{"}"}SurfacePreparation],
{indent}["Surface Temperature", formatWithUnit({rep_var}.{"{"}p{"}"}SurfaceTemperature, "°C")],
{indent}["Type of Instrument", {rep_var}.{"{"}p{"}"}TypeOfInstrument],
{indent}["Instrument Serial No.", {rep_var}.{"{"}p{"}"}InstrumentSerialNo],
{indent}["Type of Magnetization", {rep_var}.{"{"}p{"}"}TypeOfMagnetization],
{indent}...(({rep_var}.{"{"}p{"}"}TypeOfInstrument ?? "") === "" || {rep_var}.{"{"}p{"}"}TypeOfInstrument === "Electromagnetic Yoke"
{indent}  ? [["Yoke Lifting Capacity", {rep_var}.{"{"}p{"}"}AcYokeLiftingCapacity] as [string, string | null]]
{indent}  : []),
{indent}["Pole Spacing", formatWithUnit({rep_var}.{"{"}p{"}"}AcYokePoleSpacing, "mm")],
{indent}["MPT Method", {rep_var}.{"{"}p{"}"}Method],
{indent}["Type of Current", {rep_var}.{"{"}p{"}"}TypeOfCurrent],
{indent}["Contrast Medium", {rep_var}.{"{"}p{"}"}ContrastMedium],
{indent}["Method of Pre-cleaning", {rep_var}.{"{"}p{"}"}MethodOfPreCleaning],
{indent}["Method of Applying White Contrast", {rep_var}.{"{"}p{"}"}MethodOfApplyingWhiteContrast],
{indent}["Magnetic Medium", {rep_var}.{"{"}p{"}"}MagneticMedium],
{indent}["Method of Applying Magnetic Medium", {rep_var}.{"{"}p{"}"}MethodOfApplyingMagneticMedium],
{indent}["Development Time", formatWithUnit({rep_var}.{"{"}p{"}"}DevelopmentTime, "minutes")],
{indent}["Interpretation Time", formatWithUnit({rep_var}.{"{"}p{"}"}InterpretationTime, "minutes")],
{indent}["Lighting Equipment", {rep_var}.{"{"}p{"}"}LightingEquipment],
{indent}["Post Cleaning", {rep_var}.{"{"}p{"}"}PostCleaning],
'''

def expand(t: str, rep_var: str, p: str) -> str:
    return t.replace("{rep_var}", rep_var).replace("{p}", p)

# ─── 1. VESSEL parameter rows ──────────────────────────────────────
VESSEL_OLD = '''        ["Surface Preparation", vmptReport.mptSurfacePreparation],
        ["Surface Temperature", formatWithUnit(vmptReport.mptSurfaceTemperature, "°C")],
        ["Type of Instrument / Sl. No.", vmptReport.mptInstrumentSerialNo],
        ["MPT Method", vmptReport.mptMethod],
        ["Type of Current", vmptReport.mptTypeOfCurrent],
        ["AC Yoke Lifting Capacity", vmptReport.mptAcYokeLiftingCapacity],
        ["Contrast Medium", vmptReport.mptContrastMedium],
        ["Method of Pre-cleaning", vmptReport.mptMethodOfPreCleaning],
        ["Method of Applying White Contrast", vmptReport.mptMethodOfApplyingWhiteContrast],
        ["AC Yoke Pole Spacing", formatWithUnit(vmptReport.mptAcYokePoleSpacing, "mm")],
        ["Magnetic Medium", vmptReport.mptMagneticMedium],
        ["Method of Applying Magnetic Medium", vmptReport.mptMethodOfApplyingMagneticMedium],
        ["Development Time", formatWithUnit(vmptReport.mptDevelopmentTime, "minutes")],
        ["Interpretation Time", formatWithUnit(vmptReport.mptInterpretationTime, "minutes")],
        ["Lighting Equipment", vmptReport.mptLightingEquipment],
        ["Post Cleaning", vmptReport.mptPostCleaning],
'''
rep(VESSEL_OLD, expand(param_list("vmptReport"), "vmptReport", "mpt"))

# ─── 2. TANK parameter rows ────────────────────────────────────────
TANK_OLD = VESSEL_OLD.replace("vmptReport.mpt", "tmptReport.tmpt")
rep(TANK_OLD, expand(param_list("tmptReport"), "tmptReport", "tmpt"))

# ─── 3. PIPING parameter rows (flat labels + missing units) ────────
PIPE_OLD = '''        ["Surface preparation", mptReport.mptSurfacePreparation],
        ["Surface temperature", mptReport.mptSurfaceTemperature],
        ["Type of Instrument / SI.No", mptReport.mptInstrumentSerialNo],
        ["Instrument / Calibration Date", mptReport.mptCalibrationDate
          ? new Date(mptReport.mptCalibrationDate).toISOString().slice(0, 10)
          : null],
        ["MPT Method", mptReport.mptMethod],
        ["Type of Current", mptReport.mptTypeOfCurrent],
        ["AC Yoke Lifting Capacity", mptReport.mptAcYokeLiftingCapacity],
        ["Contrast Medium", mptReport.mptContrastMedium],
        ["Method of Pre cleaning", mptReport.mptMethodOfPreCleaning],
        ["Method of applying White Contrast", mptReport.mptMethodOfApplyingWhiteContrast],
        ["AC Yoke Pole Spacing", mptReport.mptAcYokePoleSpacing],
        ["Magnetic Medium", mptReport.mptMagneticMedium],
        ["Method of applying Magnetic Medium", mptReport.mptMethodOfApplyingMagneticMedium],
        ["Development time", mptReport.mptDevelopmentTime],
        ["Interpretation time", mptReport.mptInterpretationTime],
        ["Lightning Equipment", mptReport.mptLightingEquipment],
        ["Post cleaning", mptReport.mptPostCleaning],
'''
PIPE_NEW = '''        ["Surface Preparation", mptReport.mptSurfacePreparation],
        ["Surface Temperature", formatWithUnit(mptReport.mptSurfaceTemperature, "°C")],
        ["Type of Instrument", mptReport.mptTypeOfInstrument],
        ["Instrument Serial No.", mptReport.mptInstrumentSerialNo],
        ["Instrument / Calibration Date", mptReport.mptCalibrationDate
          ? new Date(mptReport.mptCalibrationDate).toISOString().slice(0, 10)
          : null],
        ["Type of Magnetization", mptReport.mptTypeOfMagnetization],
        ...((mptReport.mptTypeOfInstrument ?? "") === "" || mptReport.mptTypeOfInstrument === "Electromagnetic Yoke"
          ? [["Yoke Lifting Capacity", mptReport.mptAcYokeLiftingCapacity] as [string, string | null]]
          : []),
        ["Pole Spacing", formatWithUnit(mptReport.mptAcYokePoleSpacing, "mm")],
        ["MPT Method", mptReport.mptMethod],
        ["Type of Current", mptReport.mptTypeOfCurrent],
        ["Contrast Medium", mptReport.mptContrastMedium],
        ["Method of Pre-cleaning", mptReport.mptMethodOfPreCleaning],
        ["Method of Applying White Contrast", mptReport.mptMethodOfApplyingWhiteContrast],
        ["Magnetic Medium", mptReport.mptMagneticMedium],
        ["Method of Applying Magnetic Medium", mptReport.mptMethodOfApplyingMagneticMedium],
        ["Development Time", formatWithUnit(mptReport.mptDevelopmentTime, "minutes")],
        ["Interpretation Time", formatWithUnit(mptReport.mptInterpretationTime, "minutes")],
        ["Lighting Equipment", mptReport.mptLightingEquipment],
        ["Post Cleaning", mptReport.mptPostCleaning],
'''
rep(PIPE_OLD, PIPE_NEW)

# ─── 4. Skip-empty rows in the three parameter loops ───────────────
LOOP_OLD = '''      for (const [label, value] of procedureRows) {
        if (y + procRowH > pageMaxY) { y = addNewPage(); }
'''
LOOP_NEW = '''      for (const [label, value] of procedureRows) {
        // Empty fields are omitted entirely — no "—" filler rows.
        if (!value || !String(value).trim()) continue;
        if (y + procRowH > pageMaxY) { y = addNewPage(); }
'''
rep(LOOP_OLD, LOOP_NEW, count=2)

PIPE_LOOP_OLD = '''      for (const [label, value] of mptParams) {
        if (y + procRowH > pageMaxY) { y = addNewPage(); }
'''
PIPE_LOOP_NEW = '''      for (const [label, value] of mptParams) {
        // Empty fields are omitted entirely — no "—" filler rows.
        if (!value || !String(value).trim()) continue;
        if (y + procRowH > pageMaxY) { y = addNewPage(); }
'''
rep(PIPE_LOOP_OLD, PIPE_LOOP_NEW)

# ─── 5. Shared 3-column consumables renderer (new) ─────────────────
def consumables_block(rep_var: str, legacy_ink: str, accent: str, branch: str, comment: str, ink_prefix: str = '') -> str:
    return f'''    // ─── 2. CONSUMABLE DETAILS ───
    // 2 rows (White Contrast / Wet Magnetic Particle Ink / Suspension) ×
    // 3 columns (Consumable | Make | Product / Description). Lot Number and
    // Expiry Date were removed from the report (the DB keeps the legacy
    // columns for old records). {comment}
    {{
      const consHeaderH = 36;
      if (y + 24 + consHeaderH + 18 > pageMaxY) {{ y = addNewPage(); }}
      y += 4;
      doc.font(FONT_BOLD).fontSize(FONT_SIZE_SUB).fillColor({accent});
      doc.text(`${{{branch}.sub("Consumable Details")}} Consumable Details`, MARGIN, y);
      doc.fillColor("#000");
      y += 18;

      const consUsable = pageW - 2 * MARGIN;
      const consColWidths = orientation === "landscape"
        ? [110, 160, Math.max(160, consUsable - 110 - 160)]
        : [90, 110, Math.max(120, consUsable - 90 - 110)];
      const consHeaders = ["Consumable", "Make", "Product / Description"];

      drawDptTableHeader(doc, consHeaders, consColWidths, y, pageW);
      y += consHeaderH;

      const consumableRows: Array<[string, string | null, string | null]> = [
        ["White Contrast", {rep_var}.WhiteContrastMake, {rep_var}.WhiteContrastProduct],
        ["Wet Magnetic Particle Ink / Suspension", {rep_var}{ink_prefix}InkMake, {rep_var}{ink_prefix}InkProduct],
      ];

      // Adaptive row height: wrap the bold label into its column and take
      // the tallest requirement — the long second-row label wraps cleanly
      // across two lines instead of being ellipsized.
      doc.font(FONT_BOLD).fontSize(8);
      const consRowHs = consumableRows.map(([label]) => {{
        const labelW = consColWidths[0] - 8;
        const words = label.split(" ");
        let lines = 1;
        let line = "";
        for (const w of words) {{
          const cand = line ? `${{line}} ${{w}}` : w;
          if (doc.widthOfString(cand) <= labelW) line = cand;
          else {{ if (line) lines++; line = w; }}
        }}
        return Math.max(18, lines * 11 + 7);
      }});

      consumableRows.forEach((row, rIdx) => {{
        const rh = consRowHs[rIdx];
        if (y + rh > pageMaxY) {{
          addNewPage();
          drawDptTableHeader(doc, consHeaders, consColWidths, contentTopY, pageW);
          y = contentTopY + consHeaderH;
        }}
        doc.rect(MARGIN, y, consUsable, rh).stroke(TABLE_OUTER_BORDER);
        let cx = MARGIN;
        for (let i = 0; i < consHeaders.length; i++) {{
          const w = consColWidths[i];
          if (i > 0) {{
            doc.moveTo(cx, y).lineTo(cx, y + rh).stroke(TABLE_INNER_BORDER);
          }}
          doc.font(i === 0 ? FONT_BOLD : FONT_REGULAR).fontSize(8).fillColor("#000");
          const cellText = (row[i] && String(row[i]).trim()) ? String(row[i]).trim() : (i === 0 ? "" : "—");
          const maxW = w - 8;
          const words = cellText.split(" ");
          const lines: string[] = [];
          let line = "";
          for (const wd of words) {{
            const cand = line ? `${{line}} ${{wd}}` : wd;
            if (doc.widthOfString(cand) <= maxW) line = cand;
            else {{ if (line) lines.push(line); line = wd; }}
          }}
          if (line) lines.push(line);
          const shown = lines.length ? lines : [""];
          shown.forEach((ln, li) => doc.text(ln, cx + 4, y + 5 + li * 10, {{ width: maxW, align: "left" }}));
          cx += w;
        }}
        doc.fillColor("#000");
        y += rh;
      }});
      y += 10;
    }}
'''

# Vessel: strip the vmpt prefix on the consumable vars used in the template
VESSEL_CONS_OLD_START = '''    // ─── 2. CONSUMABLE DETAILS ───
    // 2 rows (White Contrast / Wet Particle Iron Ink) × 5 columns
    // (Consumable | Make | Product / Description | Lot Number | Expiry Date).
    {'''
VESSEL_CONS_OLD_END = '''        doc.fillColor("#000");
        y += consRowH;
      }
      y += 10;
    }
'''
def replace_block(start_marker: str, end_marker: str, new_block: str, label: str, already_sig: str = ""):
    global s
    if start_marker not in s and (already_sig or new_block[:400]) in s:
        print(f"[{label}] skip (already applied)")
        return
    i0 = s.find(start_marker)
    if i0 < 0:
        print(f"[{label}] start marker missing"); sys.exit(1)
    i1 = s.find(end_marker, i0)
    if i1 < 0:
        print(f"[{label}] end marker missing"); sys.exit(1)
    i1 += len(end_marker)
    s = s[:i0] + new_block + s[i1:]

VESSEL_NEW = consumables_block(
    "vmptReport.vmpt", "Ink", "DPT_ACCENT", "vmptBranch",
    "Vessel uses the vmpt* Make / Product columns.")
replace_block(VESSEL_CONS_OLD_START, VESSEL_CONS_OLD_END, VESSEL_NEW, "vessel-cons")

TANK_CONS_OLD_START = '''    // ─── 2. CONSUMABLE DETAILS ───
    // 2 rows (White Contrast / Wet Particle Iron Ink) × 5 columns.
    {'''
TANK_NEW = consumables_block(
    "tmptReport.tmpt", "Ink", "tmptAccent", "tmptBranch",
    "Tank uses the tmpt* Make / Product columns.")
replace_block(TANK_CONS_OLD_START, VESSEL_CONS_OLD_END, TANK_NEW, "tank-cons")

# ─── 6. PIPING consumables: key-value rows → 3-column table ────────
PIPE_CONS_OLD_START = '''    // ─── CONSUMABLE DETAILS ───
    {
'''
PIPE_NEW_CONS = consumables_block(
    "consSrc", "", "DPT_ACCENT", "pmptBranch",
    "Piping's legacy single-text consumables fall back into the Make column.")
# The template reads {rep_var}.WhiteContrastMake — build a small source object
# so piping's legacy combined text works as a fallback.
PIPE_NEW_CONS = PIPE_NEW_CONS.replace("consSrc.Make", "consSrc.InkMake").replace("consSrc.Product", "consSrc.InkProduct")
PIPE_NEW_CONS = PIPE_NEW_CONS.replace(
    "      drawDptTableHeader(doc, consHeaders, consColWidths, y, pageW);",
    '''      const consSrc = {
        WhiteContrastMake: mptReport.mptWhiteContrastMake ?? mptReport.mptWhiteContrast ?? null,
        WhiteContrastProduct: mptReport.mptWhiteContrastProduct ?? null,
        InkMake: mptReport.mptInkMake ?? mptReport.mptWetParticleIronInk ?? null,
        InkProduct: mptReport.mptInkProduct ?? null,
      };

      drawDptTableHeader(doc, consHeaders, consColWidths, y, pageW);''')
replace_block(PIPE_CONS_OLD_START, '''        doc.text(displayText, MARGIN + labelW + 4, y + 5, { width: maxW });
        y += consRowH;
      }
      y += 10;
    }
''', PIPE_NEW_CONS, "pipe-cons", already_sig="const consSrc = {")

open(PDF, "w").write(s)
print("PDF SURGERY OK — all anchors matched")
