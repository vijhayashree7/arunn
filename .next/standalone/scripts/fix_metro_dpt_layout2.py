#!/usr/bin/env python3
"""Round 14 fix-up v2: revert the misplaced MPT edits; restructure the DPT
generator so the Approvals footer is pinned at the bottom of PAGE 1 only."""
P = "src/lib/pdf/metro-report.ts"
s = open(P).read()


def rep(old, new, count=1):
    global s
    n = s.count(old)
    assert n == count, f"expected {count}, found {n}: {old[:80]!r}"
    s = s.replace(old, new)


# ── 1. Revert MPT: remove the pinned-approvals insertion ──
rep('''  const maxRowY = PAGE_H - M - 20;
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
  // Hidden removable columns''',
    '''  const maxRowY = PAGE_H - M - 20;
  // Hidden removable columns''')

# ── 2. Revert MPT: restore uniform table limit + plain conclusion strip ──
rep('''  for (const c of mptCols) c.w = c.w * wScale;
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
  );''',
    '''  for (const c of mptCols) c.w = c.w * wScale;
  y = dataTable(doc, y, mptCols, tableRows, {
    maxRowY,
    onNewPage: () => {
      doc.addPage();
      return M;
    },
  });

  // Conclusion strip
  y = noteStrip(doc, y + 2, S(state, "conclusion") || "During Magnetic Particle Inspection of above items, no significant defect was noticed.");''')

# ── 3. DPT: approvals pinned at the bottom of PAGE 1 (before the table) ──
rep('''  // Reserve the approvals footer band at the bottom of the page: the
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
  }, { pinned: true });
  void y;
}''',
    '''  // Approvals footer: PINNED at the bottom of PAGE 1 only — drawn first
  // so the results table reserves the band and flows around it. Extra rows
  // continue on Page 2+ at full page height; the block itself is one
  // unbroken band (never split) and is never repeated on any later page.
  const footerTop = PAGE_H - M - APPROVALS_BLOCK_H;
  drawApprovalsFooter(doc, footerTop, {
    inspectedOrg: "Arun Tech Industrial Services Pvt Ltd",
    approvedOrg: clientName,
    inspectedName: S(state, "inspectedName"),
    approvedName: S(state, "approvedName"),
    inspectedDate: fmtDateHuman(S(state, "approvalDate")),
    approvedDate: fmtDateHuman(S(state, "approvalDate")),
  }, { pinned: true });
  let tableOnFirstPage = true;
  y = dataTable(doc, y, cols, tableRows, {
    maxRowYFor: (p) => (p === 0 ? footerTop - 8 : PAGE_H - M - 20),
    onNewPage: () => {
      tableOnFirstPage = false;
      doc.addPage();
      return M;
    },
  });

  // Inspection Photographs follow the results table (one gallery page
  // after another). If the table ended on Page 1, the gallery starts on a
  // fresh page so no photo can intrude into the pinned Approvals band.
  if (photos.length) {
    if (tableOnFirstPage) {
      doc.addPage();
    }
    y = await photoGallery(doc, y + 4, photos, "Inspection Photographs", () => doc.addPage());
  }
  void y;
}''')

open(P, "w").write(s)
print("MPT reverted; DPT approvals pinned to Page 1")
