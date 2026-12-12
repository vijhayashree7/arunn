#!/usr/bin/env python3
"""Round 15 — project-wide standardization.

R9  Shared footer image on every PDF page (both generators), space reserved.
R10 Metro headers: address row removed on all four Metro reports; the logo
    box border (the line crossing the logo area) removed.
R4  Metro UT UFD Machine Make/Model → shared restricted dropdowns
    (Olympus / Modsonic + Epoch 600 / Epoch 650 / USM Go / MasterScan +
    Other / Custom) reusing the existing ConsumableSelector.
R5  Vessel/Tank Weld Scan parameter text raised 8.5pt → 10pt (reference
    size) with the same shrink-to-fit safety.
R6  Figure numbering drawn as a SEPARATE element from the caption;
    captions print in Title Case ("Camel Case"); Metro galleries numbered
    from Figure 1 with caption-only strips (no filenames).
R1  Page-number font Geist (was Helvetica in the Piping/Vessel/Tank
    generator); monospace removed from report form fields so every report
    surface uses the one reference family (Geist Sans).
"""
import re, sys

def patch(path, pairs, replace_all=False):
    s = open(path).read()
    for old, new in pairs:
        n = s.count(old)
        if replace_all:
            assert n >= 1, f"{path}: none found: {old[:70]!r}"
            s = s.replace(old, new)
        else:
            assert n == 1, f"{path}: expected 1, found {n}: {old[:70]!r}"
            s = s.replace(old, new)
    open(path, "w").write(s)
    print(f"patched {path} ({len(pairs)} edits)")

FOOTER_ASSET = "/home/z/my-project/src/assets/report-footer-band.png"

FOOTER_CODE = '''
// ─── Shared report footer image (every page) ──────────────────────────
// The client-supplied standard footer band, printed on EVERY page at a
// fixed size: horizontally centred, bottom-anchored just above the page
// number, aspect ratio preserved (never stretched). Content areas reserve
// FOOTER_RESERVE so the band can never overlap tables, photographs or
// page numbers.
const FOOTER_IMG_PATH = "/home/z/my-project/src/assets/report-footer-band.png";
const FOOTER_IMG_H = 34; // pt — same height on every page, portrait or landscape
const FOOTER_IMG_ASPECT = 2260 / 518; // intrinsic pixel aspect of the band
const FOOTER_IMG_W = Math.round(FOOTER_IMG_H * FOOTER_IMG_ASPECT);
const FOOTER_BAND_GAP_ABOVE_PAGENUM = 6;

/** Draw the shared footer band on the CURRENT page (aspect preserved). */
function drawFooterImage(doc: Doc) {
  if (!existsSync(FOOTER_IMG_PATH)) return;
  try {
    const pageH = doc.page.height;
    const pageW = doc.page.width;
    const bandTop = pageH - 22 - FOOTER_IMG_H;
    doc.image(FOOTER_IMG_PATH, (pageW - FOOTER_IMG_W) / 2, bandTop, {
      width: FOOTER_IMG_W,
      height: FOOTER_IMG_H,
      fit: [FOOTER_IMG_W, FOOTER_IMG_H],
    });
  } catch { /* the footer band is decorative — never block the report */ }
}
'''

# ── metro-report.ts ──────────────────────────────────────────────────
M = "src/lib/pdf/metro-report.ts"
s = open(M).read()

# 1. Footer consts + helper after CONTENT_W
old = 'const CONTENT_W = PAGE_W - 2 * M;'
assert s.count(old) == 1
s = s.replace(old, old + "\n" + FOOTER_CODE)

# 2. Content bottom limit — every Metro content area now reserves the band.
# Band occupies [pageH-56, pageH-22]; content must stop 6pt above its top.
n = s.count("PAGE_H - M - 20")
assert n == 9, n
s = s.replace("PAGE_H - M - 20", "METRO_CONTENT_BOTTOM")
# define METRO_CONTENT_BOTTOM inside the inserted block
old = 'const FOOTER_BAND_GAP_ABOVE_PAGENUM = 6;'
assert s.count(old) == 1
s = s.replace(old, old + "\n// Metro content (tables, approvals band, photo galleries) stops 6pt above\n// the footer band: band bottom = pageH-22, band height 34pt, 6pt gap.\nconst METRO_CONTENT_BOTTOM = PAGE_H - FOOTER_IMG_H - 28;")

# 3. DPT pinned approvals band sits on the reserved bottom line
old = "  const footerTop = PAGE_H - M - APPROVALS_BLOCK_H;"
assert s.count(old) == 1
s = s.replace(old, "  const footerTop = METRO_CONTENT_BOTTOM - APPROVALS_BLOCK_H;")

# 4. Page-number loop draws the band on every Metro page
old = """  for (let i = range.start; i < range.start + range.count; i++) {
    doc.switchToPage(i);
    const footW = doc.page.width - 2 * M;"""
assert s.count(old) == 1
s = s.replace(old, """  for (let i = range.start; i < range.start + range.count; i++) {
    doc.switchToPage(i);
    drawFooterImage(doc);
    const footW = doc.page.width - 2 * M;""")

# 5. Header: no address row on any Metro report
for head in ["MAGNETIC PARTICLE INSPECTION REPORT", "DYE PENETRANT INSPECTION REPORT",
             "ULTRASONIC TEST REPORT", "WELDING PERFORMANCE QUALIFICATION TEST"]:
    old = f'headerBlock(doc, M, "{head}", true);'
    assert s.count(old) == 1, head
    s = s.replace(old, f'headerBlock(doc, M, "{head}", false);')

# 6. Logo box: drop the border rect — the logo prints clean, no lines
old = """function logoBox(doc: Doc, x: number, y: number, w: number, h: number) {
  doc.rect(x, y, w, h).stroke("#555");
  const logoPath = findServiceLogo();"""
assert s.count(old) == 1
s = s.replace(old, """function logoBox(doc: Doc, x: number, y: number, w: number, h: number) {
  // No border box around the logo (reference layout): the logo prints
  // clean with no rule lines crossing or framing it.
  const logoPath = findServiceLogo();""")

# 7. Metro photo galleries: figures numbered from Figure 1, caption-only
old = "      drawPhotoCell(doc, group[g] as never, px, py, cellW, photoBoxH, FONT_REGULAR, bufs[start + g]);"
assert s.count(old) == 1
s = s.replace(old, """      // Every Metro gallery photo is a numbered figure: "Figure N" label
      // (separate element) plus the user caption in Title Case — never a
      // filename. Numbering starts at Figure 1 and runs sequentially.
      drawPhotoCell(doc, group[g] as never, px, py, cellW, photoBoxH, FONT_REGULAR, bufs[start + g],
        { figureNo: start + g + 1, hideFilenameFallback: true, captionStripH });""")

open(M, "w").write(s)
print(f"patched {M}")

# ── pipeline-report.ts ───────────────────────────────────────────────
P = "src/lib/pdf/pipeline-report.ts"
s = open(P).read()

# 1. Footer consts + helper before the Geist font registration block
old = "// ─── Font registration: Geist Sans ───"
assert s.count(old) == 1
s = s.replace(old, FOOTER_CODE + "\n" + old)

# 2. Page footer: Geist font + the shared band on every page
old = """  const drawFooter = () => {
    pageNo += 1;
    doc.fontSize(7).fillColor("#666").font("Helvetica");"""
assert s.count(old) == 1
s = s.replace(old, """  const drawFooter = () => {
    pageNo += 1;
    // Shared footer band on every page — same size and position as the
    // Metro reports; drawn before the page number so the number stays
    // visible below the band.
    drawFooterImage(doc);
    doc.fontSize(7).fillColor("#666").font(FONT_REGULAR);""")

# 3. Content limits reserve the band (portrait AND landscape pages)
old = "  const bottomSignOffY = pageH - MARGIN - signOffBlockH - 8; // 8pt gap above footer"
assert s.count(old) == 1
s = s.replace(old, "  const bottomSignOffY = pageH - FOOTER_IMG_H - 28 - signOffBlockH - 6; // above the footer band")
old = "  const pageMaxY = pageH - MARGIN - 8;"
assert s.count(old) == 1
s = s.replace(old, "  const pageMaxY = pageH - FOOTER_IMG_H - 28; // above the shared footer band")

# 4. Figure caption: separate "Figure N" element + Title Case caption
old = """  doc.font(fontRegular).fontSize(FONT_SIZE_BODY).fillColor("#333");
  let caption = (photo.caption ?? "").trim();
  if (caption && opts?.figureNo) caption = `Figure ${opts.figureNo}: ${caption}`;
  if (!caption && !opts?.hideFilenameFallback) caption = photo.fileName || "";
  // Automatic sequential caption when the user entered none — never a
  // filename, never a blank strip for reports that opt in.
  if (!caption && opts?.autoFigureCaption && opts?.figureNo) caption = `FIGURE ${opts.figureNo}`;
  const maxCaptionW = photoW;
  if (doc.widthOfString(caption) > maxCaptionW) {
    const charsToKeep = Math.floor(
      (maxCaptionW / Math.max(1, doc.widthOfString(caption))) * caption.length,
    );
    caption = caption.slice(0, Math.max(1, charsToKeep - 1)) + "…";
  }
  // Center manually and draw WITHOUT `width`/LineWrapper: a caption near the
  // page bottom must never trigger pdfkit's automatic page-break (which
  // would silently move the current page and misplace the following cells).
  const capW = doc.widthOfString(caption);
  const capX = capW >= maxCaptionW ? x : x + (maxCaptionW - capW) / 2;
  doc.text(caption, capX, y + 3, { lineBreak: false });
  doc.fillColor("#000");"""
assert s.count(old) == 1
s = s.replace(old, """  doc.font(fontRegular).fontSize(FONT_SIZE_BODY).fillColor("#333");
  // Captions print in Title Case ("Camel Case"); the stored caption text
  // is never modified — this is display formatting only.
  let caption = titleCaseCaption((photo.caption ?? "").trim());
  if (!caption && !opts?.hideFilenameFallback) caption = photo.fileName || "";
  const maxCaptionW = photoW;
  // Figure numbering is a SEPARATE element from the caption: "Figure N" is
  // drawn as its own label and the caption text beside it, so changing the
  // figure number never alters the caption text itself. All text is drawn
  // WITHOUT `width`/LineWrapper: a caption near the page bottom must never
  // trigger pdfkit's automatic page-break (which would silently move the
  // current page and misplace the following cells).
  if (opts?.figureNo) {
    const numText = `Figure ${opts.figureNo}`;
    const numW = doc.widthOfString(numText);
    if (caption) {
      const capLeft = x + 4 + numW + 10;
      const capMaxW = Math.max(20, maxCaptionW - (capLeft - x) - 4);
      let disp = caption;
      if (doc.widthOfString(disp) > capMaxW) {
        const charsToKeep = Math.floor(
          (capMaxW / Math.max(1, doc.widthOfString(disp))) * disp.length,
        );
        disp = disp.slice(0, Math.max(1, charsToKeep - 1)) + "…";
      }
      doc.text(numText, x + 4, y + 3, { lineBreak: false });
      const dispW = doc.widthOfString(disp);
      const capX2 = dispW >= capMaxW ? capLeft : capLeft + Math.max(0, (capMaxW - dispW) / 2);
      doc.text(disp, capX2, y + 3, { lineBreak: false });
    } else {
      // No caption entered: only the automatic figure number — centred,
      // never a filename or a placeholder.
      doc.text(numText, x + (maxCaptionW - numW) / 2, y + 3, { lineBreak: false });
    }
    doc.fillColor("#000");
  } else {
    if (doc.widthOfString(caption) > maxCaptionW) {
      const charsToKeep = Math.floor(
        (maxCaptionW / Math.max(1, doc.widthOfString(caption))) * caption.length,
      );
      caption = caption.slice(0, Math.max(1, charsToKeep - 1)) + "…";
    }
    const capW = doc.widthOfString(caption);
    const capX = capW >= maxCaptionW ? x : x + (maxCaptionW - capW) / 2;
    doc.text(caption, capX, y + 3, { lineBreak: false });
    doc.fillColor("#000");
  }""")

# 5. Title Case helper before drawPhotoCell
old = "export function drawPhotoCell("
assert s.count(old) == 1
s = s.replace(old, """/** Title Case ("Camel Case") for display: first letter of every word
 *  capitalised, the rest of each word kept exactly as typed (acronyms like
 *  UT / DAC are preserved). */
function titleCaseCaption(s: string): string {
  return s.replace(/\\S+/g, (w) => w.charAt(0).toUpperCase() + w.slice(1));
}

export function drawPhotoCell(""")

# 6. Vessel + Tank Weld Scan parameter text: 8.5pt → 10pt (reference size)
vws_start = s.index('} else if (reportType === "VESSEL_WELD_SCAN") {')
vws_end = s.index('} else if (reportType === "TANK_WELD_SCAN") {')
vws = s[vws_start:vws_end]
nv = vws.count("fontSize(8.5)")
vws = vws.replace("fontSize(8.5)", "fontSize(10)").replace("dvSize > 5.4", "dvSize > 6.5").replace("let dvSize = 8.5;", "let dvSize = 10;")
s = s[:vws_start] + vws + s[vws_end:]
print(f"  vessel WS: {nv} font sizes -> 10pt")

tws_start = s.index('} else if (reportType === "TANK_WELD_SCAN") {')
tws_end = s.index("  // ═══", tws_start)
tws = s[tws_start:tws_end]
nt = tws.count("fontSize(8.5)")
tws = tws.replace("fontSize(8.5)", "fontSize(10)").replace("dvSize > 5.4", "dvSize > 6.5").replace("let dvSize = 8.5;", "let dvSize = 10;")
s = s[:tws_start] + tws + s[tws_end:]
print(f"  tank WS: {nt} font sizes -> 10pt")

open(P, "w").write(s)
print(f"patched {P}")
