#!/usr/bin/env python3
"""Round 14 — Metro DPT PDF layout fixes.

A. Approvals footer drawn PINNED at the bottom of Page 1 only (never on
   later pages, never split). The results table paginates around the
   reserved band via a new per-page maxRowY hook in dataTable.
B. Surface Condition grid right block was drawn 140pt wide against a
   130pt budget → 10pt past the right margin. Right cells resized to
   72 + 58 = 130 so the grid ends exactly at the report table edge.
"""
P = "src/lib/pdf/metro-report.ts"
s = open(P).read()


def rep(old, new, count=1):
    global s
    n = s.count(old)
    assert n == count, f"expected {count}, found {n}: {old[:80]!r}"
    s = s.replace(old, new)


# ── 1. dataTable: per-page bottom limit (opt-in; other callers unchanged) ──
rep('''  opts: { rowFontSize?: number; maxRowY?: number; onNewPage?: () => number } = {},
): number {
  const size = opts.rowFontSize ?? 10;
  const maxRowY = opts.maxRowY ?? PAGE_H - M - 20;''',
    '''  opts: { rowFontSize?: number; maxRowY?: number; onNewPage?: () => number; maxRowYFor?: (pageIdx: number) => number } = {},
): number {
  const size = opts.rowFontSize ?? 10;
  const maxRowY = opts.maxRowY ?? PAGE_H - M - 20;
  // Per-page bottom limit: lets a caller reserve a fixed band (e.g. the
  // Page-1 Approvals footer) that the table must flow around. Pages the
  // hook doesn't cover fall back to the uniform maxRowY.
  let pageIdx = 0;
  const pageMax = () => (opts.maxRowYFor ? opts.maxRowYFor(pageIdx) : maxRowY);''')

rep('''  let pageTop = 0;
  if (y + headerH + 22 > maxRowY) {''',
    '''  let pageTop = 0;
  if (y + headerH + 22 > pageMax()) {''')

rep('''      const nextH = blockH + heights[i + span];
      if (cursor + nextH > maxRowY) break;''',
    '''      const nextH = blockH + heights[i + span];
      if (cursor + nextH > pageMax()) break;''')

rep('''    if (cursor + blockH > maxRowY && opts.onNewPage) {
      pageTop = opts.onNewPage();
      drawHeader(pageTop);
      cursor = pageTop + headerH;
      continue; // recompute the block on the fresh page
    }''',
    '''    if (cursor + blockH > pageMax() && opts.onNewPage) {
      pageTop = opts.onNewPage();
      pageIdx += 1;
      drawHeader(pageTop);
      cursor = pageTop + headerH;
      continue; // recompute the block on the fresh page
    }''')

# ── 2. noteStrip: optional bottom limit (default unchanged) ──
rep('''function noteStrip(doc: Doc, y: number, text: string, size = 10, bold = false): number {
  const h = cellH(doc, text, CONTENT_W - 6, { size, bold });
  // Long conclusions wrap (cellH grows with the text) — but a strip that
  // no longer fits the page must break instead of crossing the footer.
  const maxRowY = PAGE_H - M - 20;''',
    '''function noteStrip(doc: Doc, y: number, text: string, size = 10, bold = false, bottomLimit?: number): number {
  const h = cellH(doc, text, CONTENT_W - 6, { size, bold });
  // Long conclusions wrap (cellH grows with the text) — but a strip that
  // no longer fits the page must break instead of crossing the footer.
  // bottomLimit lets a caller respect a reserved band (Page-1 Approvals).
  const maxRowY = bottomLimit ?? PAGE_H - M - 20;''')

# ── 3. Surface Condition grid: right block 72 + 58 = 130 (exact budget) ──
rep('''  const scRowH = Math.max(20, ...rightRows.map(([l, v]) => Math.max(cellH(doc, l, 82, { size: infoSize }), cellH(doc, v, 58, { size: infoSize }))));''',
    '''  // Right info column: 72 (label) + 58 (value) = 130 — exactly the width
  // budgeted by gridW above, so the grid ends flush with the report's
  // right table edge (the old 82 + 58 layout overflowed by 10pt).
  const scRowH = Math.max(20, ...rightRows.map(([l, v]) => Math.max(cellH(doc, l, 72, { size: infoSize }), cellH(doc, v, 58, { size: infoSize }))));''')

rep('''    const [rl, rv] = rightRows[i];
    cell(doc, M + labelW + gridW, gy, 82, scRowH, rl, { bold: true, size: infoSize });
    cell(doc, M + labelW + gridW + 82, gy, 58, scRowH, rv, { size: infoSize });''',
    '''    const [rl, rv] = rightRows[i];
    cell(doc, M + labelW + gridW, gy, 72, scRowH, rl, { bold: true, size: infoSize });
    cell(doc, M + labelW + gridW + 72, gy, 58, scRowH, rv, { size: infoSize });''')

# ── 4. DPT: approvals pinned at Page-1 bottom BEFORE the results table ──
rep('''  const maxRowY = PAGE_H - M - 20;
  // Hidden removable columns (formState.hiddenResultColumns): the same list''',
    '''  const maxRowY = PAGE_H - M - 20;
  // Approvals footer: PINNED at the bottom of Page 1 only — drawn first so
  // the results table reserves the band and flows around it (rows continue
  // on Page 2+; the block is never split and never repeated on later pages).
  const approvalsTop = PAGE_H - M - 20 - APPROVALS_BLOCK_H;
  drawApprovalsFooter(doc, approvalsTop, {
    inspectedOrg: "Arun Tech Industrial Services Pvt Ltd",
    approvedOrg: clientName,
    inspectedName: S(state, "signOff.inspectedName"),
    approvedName: S(state, "signOff.approvedName"),
    inspectedDate: fmtDateHuman(S(state, "signOff.inspectedDate")),
    approvedDate: fmtDateHuman(S(state, "signOff.approvedDate")),
  }, { pinned: true });
  // Hidden removable columns (formState.hiddenResultColumns): the same list''')

rep('''  for (const c of mptCols) c.w = c.w * wScale;
  y = dataTable(doc, y, mptCols, tableRows, {
    maxRowY,
    onNewPage: () => {
      doc.addPage();
      return M;
    },
  });

  // Conclusion strip
  y = noteStrip(doc, y + 2, S(state, "conclusion") || "During Magnetic Particle Inspection of above items, no significant defect was noticed.");

  // Approvals footer (reference layout)
  drawApprovalsFooter(doc, y + 4, {
    inspectedOrg: "Arun Tech Industrial Services Pvt Ltd",
    approvedOrg: clientName,
    inspectedName: S(state, "signOff.inspectedName"),
    approvedName: S(state, "signOff.approvedName"),
    inspectedDate: fmtDateHuman(S(state, "signOff.inspectedDate")),
    approvedDate: fmtDateHuman(S(state, "signOff.approvedDate")),
  });''',
    '''  for (const c of mptCols) c.w = c.w * wScale;
  let tableOnFirstPage = true;
  y = dataTable(doc, y, mptCols, tableRows, {
    // Page 1 stops above the pinned Approvals band; later pages use the
    // full content height.
    maxRowYFor: (p) => (p === 0 ? approvalsTop - 6 : maxRowY),
    onNewPage: () => {
      tableOnFirstPage = false;
      doc.addPage();
      return M;
    },
  });

  // Conclusion strip — on Page 1 it must also stay above the Approvals
  // band (breaking to Page 2 if needed); later pages use the full height.
  y = noteStrip(
    doc, y + 2,
    S(state, "conclusion") || "During Magnetic Particle Inspection of above items, no significant defect was noticed.",
    10, false,
    tableOnFirstPage ? approvalsTop - 4 : undefined,
  );''')

open(P, "w").write(s)
print("metro-report.ts: approvals pinned page-1 + SC bounds fixed")
