#!/usr/bin/env python3
"""Round 12 — Metro DPT PDF: address on all headers, surface grid cells,
approvals pinned as a fixed footer (mirrors the P/V/T sign-off pattern)."""
P = "src/lib/pdf/metro-report.ts"
s = open(P).read()


def rep(old, new, count=1):
    global s
    n = s.count(old)
    assert n == count, f"expected {count}, found {n}: {old[:90]!r}"
    s = s.replace(old, new)


# ── 1. Company address — exact text from the request, below the name on ALL 4 ──
rep('const COMPANY_ADDRESS = "No.249, Second Main Road, East Avenue, Korattur, Chennai - 600 080";',
    'const COMPANY_ADDRESS = "No.249, 2nd Main Road, East Avenue, Korattur, Chennai - 600080";')
rep('let y = headerBlock(doc, M, "DYE PENETRANT INSPECTION REPORT", false);',
    'let y = headerBlock(doc, M, "DYE PENETRANT INSPECTION REPORT", true);')
rep('let y = headerBlock(doc, M, "WELDING PERFORMANCE QUALIFICATION TEST", false);',
    'let y = headerBlock(doc, M, "WELDING PERFORMANCE QUALIFICATION TEST", true);')

# ── 2. Surface-condition grid: the empty 9th pair still gets bordered cells ──
rep('''    for (let j = 0; j < 3; j++) {
      const key = condKeys[i * 3 + j];
      if (!key) continue;
      const gx = M + labelW + j * colW3;
      cell(doc, gx, gy, 58, scRowH, key, { size: infoSize });
      cell(doc, gx + 58, gy, colW3 - 58, scRowH, scVal(key), { size: infoSize });
    }''',
    '''    for (let j = 0; j < 3; j++) {
      const key = condKeys[i * 3 + j];
      const gx = M + labelW + j * colW3;
      // Missing key → empty bordered cells so the grid never shows an
      // unbordered gap (reference layout keeps the full 3×3 lattice).
      cell(doc, gx, gy, 58, scRowH, key ?? "", { size: infoSize });
      cell(doc, gx + 58, gy, colW3 - 58, scRowH, key ? scVal(key) : "", { size: infoSize });
    }''')

# ── 3. Approvals pinned at the bottom of the page, complete block ──
rep('''  const size = 10;
  const headH = 22;
  const rowH = 24;
  const sigH = 48;
  const labelW = 95;
  const colW = (CONTENT_W - labelW) / 2;
  const maxRowY = PAGE_H - M - 20;
  const totalH = headH + rowH + rowH + sigH + rowH;''',
    '''  const size = 10;
  const headH = 22;
  const rowH = 24;
  const sigH = 48;
  const labelW = 95;
  const colW = (CONTENT_W - labelW) / 2;
  const maxRowY = PAGE_H - M - 20;
  const totalH = APPROVALS_BLOCK_H;''')
rep('''// ─── DPT generator ────────────────────────────────────────────────────''',
    '''/** Fixed height of the approvals block (heading + Organization + Name +
 *  Signature + Date) — callers use it to reserve the footer band. */
const APPROVALS_BLOCK_H = 22 + 24 + 24 + 48 + 24; // 142pt

// ─── DPT generator ────────────────────────────────────────────────────''')

# DPT tail: results table capped above the footer band, photos before the
# footer, approvals pinned at the page bottom (P/V/T sign-off pattern).
rep('''  y = dataTable(doc, y, cols, tableRows, {
    maxRowY: PAGE_H - M - 20,
    onNewPage: () => {
      doc.addPage();
      return M;
    },
  });

  // Approvals footer (reference layout)
  y = drawApprovalsFooter(doc, y + 4, {
    inspectedOrg: "Arun Tech Industrial Services Pvt Ltd",
    approvedOrg: clientName,
    inspectedName: S(state, "inspectedName"),
    approvedName: S(state, "approvedName"),
    inspectedDate: fmtDateHuman(S(state, "approvalDate")),
    approvedDate: fmtDateHuman(S(state, "approvalDate")),
  });

  if (photos.length) {
    doc.addPage();
    await photoGallery(doc, M, photos, "Inspection Photographs", () => doc.addPage());
  }
}''',
    '''  // Reserve the approvals footer band at the bottom of the page: the
  // results table stops 8pt above it (extra rows paginate first), so the
  // footer can never overlap the table or other content.
  const footerTop = PAGE_H - M - APPROVALS_BLOCK_H;
  y = dataTable(doc, y, cols, tableRows, {
    maxRowY: footerTop - 8,
    onNewPage: () => {
      doc.addPage();
      return M;
    },
  });

  // Inspection photographs flow before the footer (one gallery page after
  // another), then the approvals block is pinned at the bottom of the last
  // page as one unbroken block — never split, never overlapping.
  if (photos.length) {
    y = await photoGallery(doc, y + 4, photos, "Inspection Photographs", () => doc.addPage());
  }
  if (y + 8 > footerTop) {
    doc.addPage();
    y = M;
  }
  drawApprovalsFooter(doc, PAGE_H - M - APPROVALS_BLOCK_H, {
    inspectedOrg: "Arun Tech Industrial Services Pvt Ltd",
    approvedOrg: clientName,
    inspectedName: S(state, "inspectedName"),
    approvedName: S(state, "approvedName"),
    inspectedDate: fmtDateHuman(S(state, "approvalDate")),
    approvedDate: fmtDateHuman(S(state, "approvalDate")),
  });
  void y;
}''')

open(P, "w").write(s)
print("metro-report.ts: address + grid + footer done")
