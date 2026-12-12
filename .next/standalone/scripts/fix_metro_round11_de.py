#!/usr/bin/env python3
"""Round 11 — Metro PDF (DPT header/tables/times) + preview mirror."""
P = "src/lib/pdf/metro-report.ts"
s = open(P).read()


def rep(old, new, count=1):
    global s
    n = s.count(old)
    assert n == count, f"expected {count}, found {n}: {old[:90]!r}"
    s = s.replace(old, new)


# ── D1. fmtMinutes: numeric entry → "<n> MIN"; legacy "10 MIN" unchanged; empty → empty ──
rep('''function fmtDateHuman(v: string): string {''',
    '''/** Penetrant/Developing Time display: users enter just the number; the
 *  unit is added here. Legacy values that already carry a unit pass through
 *  unchanged; empty stays empty. */
function fmtMinutes(v: string): string {
  const t = (v ?? "").trim();
  if (!t) return "";
  if (/^\\d+(\\.\\d+)?$/.test(t)) return `${t} MIN`;
  return t;
}

function fmtDateHuman(v: string): string {''')

# ── D2. DPT header without the company address ──
rep('let y = headerBlock(doc, M, "DYE PENETRANT INSPECTION REPORT", true);',
    'let y = headerBlock(doc, M, "DYE PENETRANT INSPECTION REPORT", false);')

# ── D3. headerBlock: no border ever crosses the logo cell ──
rep('''function headerBlock(doc: Doc, y: number, heading: string, withAddress: boolean, logoW = 92): number {
  const nameH = 22;
  const addrH = withAddress ? 20 : 0;
  const headH = 20;
  const totalH = nameH + addrH + headH;
  logoBox(doc, M, y, logoW, totalH);
  cell(doc, M + logoW, y, CONTENT_W - logoW, nameH, COMPANY_NAME, { bold: true, size: 11 });
  if (withAddress) {
    cell(doc, M + logoW, y + nameH, CONTENT_W - logoW, addrH, COMPANY_ADDRESS, { size: 8 });
  }
  cell(doc, M, y + nameH + addrH, CONTENT_W, headH, heading, { bold: true, size: 10.5 });
  return y + totalH;
}''',
    '''function headerBlock(doc: Doc, y: number, heading: string, withAddress: boolean, logoW = 92): number {
  const nameH = 22;
  const addrH = withAddress ? 20 : 0;
  const headH = 20;
  // With the address (MPT / UT): the logo cell spans the name + address
  // rows and the heading row runs full-width BELOW the logo, exactly like
  // the reference sheet. Without the address (DPT / WPQT): the logo cell
  // spans the name + heading rows and both text rows sit beside it. In
  // both variants no row border is drawn through the logo cell.
  const logoH = withAddress ? nameH + addrH : nameH + headH;
  logoBox(doc, M, y, logoW, logoH);
  cell(doc, M + logoW, y, CONTENT_W - logoW, nameH, COMPANY_NAME, { bold: true, size: 11 });
  if (withAddress) {
    cell(doc, M + logoW, y + nameH, CONTENT_W - logoW, addrH, COMPANY_ADDRESS, { size: 8 });
    cell(doc, M, y + nameH + addrH, CONTENT_W, headH, heading, { bold: true, size: 10.5 });
  } else {
    cell(doc, M + logoW, y + nameH, CONTENT_W - logoW, headH, heading, { bold: true, size: 10.5 });
  }
  return y + logoH;
}''')

# ── D4. time values print with the fixed unit ──
rep('cell(doc, M + 240, y, 90, r3, S(state, "penetrantTime"), { size: infoSize });',
    'cell(doc, M + 240, y, 90, r3, fmtMinutes(S(state, "penetrantTime")), { size: infoSize });')
rep('cell(doc, M + 240, y, 90, r4, S(state, "developingTime"), { size: infoSize });',
    'cell(doc, M + 240, y, 90, r4, fmtMinutes(S(state, "developingTime")), { size: infoSize });')

# ── D5. Location / Date of Inspection label column 55 → 72 (no mid-word wrap) ──
rep('const r3 = Math.max(30, cellH(doc, locVal, CONTENT_W - 70 - 80 - 90 - 6, { size: infoSize }));',
    'const r3 = Math.max(30, cellH(doc, locVal, CONTENT_W - 408, { size: infoSize }));')
rep('cell(doc, M + 330, y, 55, r3, "Location", { bold: true, size: infoSize, fill: TABLE_HEADER_BG });',
    'cell(doc, M + 330, y, 72, r3, "Location", { bold: true, size: infoSize, fill: TABLE_HEADER_BG });')
rep('cell(doc, M + 385, y, CONTENT_W - 385, r3, locVal, { size: infoSize, align: "left" });',
    'cell(doc, M + 402, y, CONTENT_W - 402, r3, locVal, { size: infoSize, align: "left" });')
rep('''    cellH(doc, S(state, "dateOfInspection"), CONTENT_W - 385 - 6, { size: infoSize }),
    cellH(doc, "Date of Inspection", 55, { bold: true, size: infoSize }),''',
    '''    cellH(doc, S(state, "dateOfInspection"), CONTENT_W - 408, { size: infoSize }),
    cellH(doc, "Date of Inspection", 72, { bold: true, size: infoSize }),''')
rep('cell(doc, M + 330, y, 55, r4, "Date of Inspection", { bold: true, size: infoSize, fill: TABLE_HEADER_BG });',
    'cell(doc, M + 330, y, 72, r4, "Date of Inspection", { bold: true, size: infoSize, fill: TABLE_HEADER_BG });')
rep('cell(doc, M + 385, y, CONTENT_W - 385, r4, fmtDate(S(state, "dateOfInspection")), { size: infoSize, align: "left" });',
    'cell(doc, M + 402, y, CONTENT_W - 402, r4, fmtDate(S(state, "dateOfInspection")), { size: infoSize, align: "left" });')

# ── D6. Surface condition grid: key cells fit "Machined", right labels wrap cleanly ──
rep('const labelW = 105;', 'const labelW = 100;')
rep('["Weld Type/ Configuration", S(state, "weldTypeConfiguration")],',
    '["Weld Type/\\nConfiguration", S(state, "weldTypeConfiguration")],')
rep('Math.max(cellH(doc, l, 100, { size: infoSize }), cellH(doc, v, 60, { size: infoSize })',
    'Math.max(cellH(doc, l, 82, { size: infoSize }), cellH(doc, v, 58, { size: infoSize })')
rep('cell(doc, gx, gy, colW3 / 2, scRowH, key, { size: infoSize });',
    'cell(doc, gx, gy, 58, scRowH, key, { size: infoSize });')
rep('cell(doc, gx + colW3 / 2, gy, colW3 / 2, scRowH, scVal(key), { size: infoSize });',
    'cell(doc, gx + 58, gy, colW3 - 58, scRowH, scVal(key), { size: infoSize });')
rep('cell(doc, M + labelW + gridW, gy, 80, scRowH, rl, { bold: true, size: infoSize });',
    'cell(doc, M + labelW + gridW, gy, 82, scRowH, rl, { bold: true, size: infoSize });')
rep('cell(doc, M + labelW + gridW + 80, gy, 50, scRowH, rv, { size: infoSize });',
    'cell(doc, M + labelW + gridW + 82, gy, 58, scRowH, rv, { size: infoSize });')

# ── D7. Stage grid: labels fit on one line ──
rep('cell(doc, M, y, 260, stTotalH, "STAGE OF EXAMINATION", { bold: true, size: infoSize, fill: TABLE_HEADER_BG });',
    'cell(doc, M, y, 245, stTotalH, "STAGE OF EXAMINATION", { bold: true, size: infoSize, fill: TABLE_HEADER_BG });')
rep('const stColW = (CONTENT_W - 260) / 4;', 'const stColW = (CONTENT_W - 245) / 4;')
rep('cell(doc, M + 260, gy, stColW, stRowH, l1, { size: infoSize });',
    'cell(doc, M + 245, gy, stColW, stRowH, l1, { size: infoSize });')
rep('cell(doc, M + 260 + stColW, gy, stColW, stRowH, v1, { size: infoSize });',
    'cell(doc, M + 245 + stColW, gy, stColW, stRowH, v1, { size: infoSize });')
rep('cell(doc, M + 260 + stColW * 2, gy, stColW, stRowH, l2, { size: infoSize });',
    'cell(doc, M + 245 + stColW * 2, gy, stColW, stRowH, l2, { size: infoSize });')
rep('cell(doc, M + 260 + stColW * 3, gy, stColW, stRowH, v2, { size: infoSize });',
    'cell(doc, M + 245 + stColW * 3, gy, stColW, stRowH, v2, { size: infoSize });')

# ── D8. Results: Sl.No header fits without breaking ──
# DPT only (UT has its own cols block with the same sl key — untouched here)
rep('''    { key: "sl", label: "Sl.No", w: 30 },
    { key: "walerLevel", label: "Waler Level", w: 88, merge: true },''',
    '''    { key: "sl", label: "Sl.No", w: 38 },
    { key: "walerLevel", label: "Waler Level", w: 80, merge: true },''')
rep('''    { key: "qty", label: "Qty", w: 28 },
    { key: "description", label: "Description", w: 92, align: "left" },''',
    '''    { key: "qty", label: "Qty", w: 28 },
    { key: "description", label: "Description", w: 84, align: "left" },''')

open(P, "w").write(s)
print("D. metro-report.ts updated")

# ── E. preview mirror ──
P = "src/components/views/metro-report-detail-view.tsx"
s = open(P).read()
rep = None  # noqa
old = '''        ["Penetrant Time", S(state, "penetrantTime")],'''
assert s.count(old) == 1
s = s.replace(old, '''        ["Penetrant Time", fmtMinutes(state.penetrantTime as string)],''')
old = '''        ["Developing Time", S(state, "developingTime")],'''
assert s.count(old) == 1
s = s.replace(old, '''        ["Developing Time", fmtMinutes(state.developingTime as string)],''')

# fmtMinutes helper next to fmtHuman
old = "function fmtHuman(v: string): string {"
assert s.count(old) == 1
s = s.replace(old, '''/** Minutes display — mirrors fmtMinutes in the PDF: numeric entry shown
 *  with the fixed MIN unit, legacy values unchanged, empty stays empty. */
function fmtMinutes(v: string): string {
  const t = (v ?? "").trim();
  if (!t) return "";
  if (/^\\d+(\\.\\d+)?$/.test(t)) return `${t} MIN`;
  return t;
}

function fmtHuman(v: string): string {''')

# header address only where the PDF still prints it (MPT / UT)
old = '''              {reportType !== "METRO_WPQT" ? (
                <div className="text-[10px] text-zinc-500">No.249, Second Main Road, East Avenue, Korattur, Chennai - 600 080</div>
              ) : null}'''
assert s.count(old) == 1
s = s.replace(old, '''              {reportType === "METRO_MPT" || reportType === "METRO_UT" ? (
                <div className="text-[10px] text-zinc-500">No.249, Second Main Road, East Avenue, Korattur, Chennai - 600 080</div>
              ) : null}''')
open(P, "w").write(s)
print("E. preview mirror updated")
