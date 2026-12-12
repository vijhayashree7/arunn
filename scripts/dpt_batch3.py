#!/usr/bin/env python3
"""Batch D1 — PDF (pipeline-report.ts), scoped to DPT reports only:
- light-blue standard: purple/fuchsia DPT accents → dark navy + sampled
  light-blue label fill (table header backgrounds already use the reference
  light blue via TABLE_HEADER_BG)
- Camel Case: drawn heading "DYE PENETRANT PROCEDURE" → "Dye Penetrant
  Procedure" so body headings match the TOC
- gallery (DPT only): no "Inspection Photographs" heading on the first photo
  page (TOC entry + page number still registered); captions show ONLY the
  user-entered text (no filename fallback), blank strip when empty, with a
  "Figure N:" number. MPT/UT/Weld Scan galleries keep their current layout.
"""
AP = []

def rep(s, old, new, n=1):
    global AP
    assert s.count(old) == n, f"anchor ({s.count(old)}x): {old[:90]!r}"
    s = s.replace(old, new, n)
    AP.append(old.strip().splitlines()[0][:64])
    return s

P = "src/lib/pdf/pipeline-report.ts"
s = open(P, encoding="utf-8").read()

# ── 1. DPT colour constants ─────────────────────────────────────────
s = rep(s,
"""const TABLE_OUTER_BORDER = "#374151";     // dark grey outer border""",
"""// DPT standard colours (light-blue scheme sampled from the reference
// screenshot). Table header backgrounds already use TABLE_HEADER_BG, the
// same light blue as the reference; these two cover the remaining DPT
// accent elements: section heading text and the parameter-table label fill.
const DPT_ACCENT = "#1e3a5f";   // dark navy — readable blue replacing purple
const DPT_LABEL_BG = "#f1f4f9"; // light blue fill sampled from the reference
const TABLE_OUTER_BORDER = "#374151";     // dark grey outer border""")

# ── 2. accent swaps: all six "#3a1d4a" literals are DPT accents ────
# (piping + vessel: procedure, consumables, results tables)
assert s.count('"#3a1d4a"') == 6, s.count('"#3a1d4a"')
s = s.replace('"#3a1d4a"', 'DPT_ACCENT')

# tank fuchsia accent
s = rep(s,
"""    const tdptAccent = "#86198f"; // fuchsia-800 — matches the Tank DPT UI accent""",
"""    const tdptAccent = DPT_ACCENT; // light-blue scheme — standard DPT accent""")

# ── 3. parameter-table label fill: lavender → sampled light blue ────
s = rep(s,
"""    doc.rect(MARGIN, y, labelW, rowH).fill("#f3e8fb");""",
"""    doc.rect(MARGIN, y, labelW, rowH).fill(DPT_LABEL_BG);""")

# ── 4. Camel Case: drawn heading matches its TOC entry ──────────────
s = rep(s,
"""`${pdptBranch.sub("Dye Penetrant Procedure")} DYE PENETRANT PROCEDURE`""",
"""`${pdptBranch.sub("Dye Penetrant Procedure")} Dye Penetrant Procedure`""")

# ── 5. drawPhotoCell: caption-only mode + Figure numbering ──────────
s = rep(s,
"""export function drawPhotoCell(
  doc: Doc,
  photo: ReportPhoto,
  x: number,
  y: number,
  photoW: number,
  photoH: number,
  fontRegular: string,
  preBuf?: Buffer | null,
) {""",
"""export function drawPhotoCell(
  doc: Doc,
  photo: ReportPhoto,
  x: number,
  y: number,
  photoW: number,
  photoH: number,
  fontRegular: string,
  preBuf?: Buffer | null,
  opts?: { figureNo?: number; hideFilenameFallback?: boolean },
) {""")

s = rep(s,
"""  // 2. Caption ABOVE the image. Truncate to fit the cell width so long
  //    captions don't bleed into neighbouring cells.
  doc.font(fontRegular).fontSize(FONT_SIZE_BODY).fillColor("#333");
  let caption = photo.caption || photo.fileName || "";""",
"""  // 2. Caption ABOVE the image. DPT galleries pass hideFilenameFallback:
  //    only the user-entered caption is shown (blank strip when empty —
  //    never the filename, a placeholder or a default label), optionally
  //    numbered "Figure N:". Other report types keep the filename fallback.
  doc.font(fontRegular).fontSize(FONT_SIZE_BODY).fillColor("#333");
  let caption = (photo.caption ?? "").trim();
  if (caption && opts?.figureNo) caption = `Figure ${opts.figureNo}: ${caption}`;
  if (!caption && !opts?.hideFilenameFallback) caption = photo.fileName || "";""")

# ── 6. Gallery: DPT heading removal + Figure numbering ──────────────
s = rep(s,
"""  if (allPhotos.length > 0) {""",
"""  // DPT reports (Piping / Vessel / Tank) use the light-blue DPT gallery
  // variant: no "Inspection Photographs" heading on the photo page and
  // caption-only cells with "Figure N:" numbering. Other report types
  // (MPT / UT / Weld Scan) keep their existing gallery layout.
  const isDptGallery =
    reportType === "PIPELINE_DPT" || reportType === "VESSEL_DPT" || reportType === "TANK_DPT";

  if (allPhotos.length > 0) {""")

s = rep(s,
"""    for (let start = 0; start < allPhotos.length; start += PHOTOS_PER_PAGE) {
      if (start === 0) {
        // First gallery page: keep heading + full grid together.
        if (y + headingH_photos + GRID_ROWS * rowH_photos + (GRID_ROWS - 1) * gapY > pageMaxY) {
          y = addNewPage();
        }
        y += preHeadingGap;
        if (currentTestBranch) {
          doc.font(FONT_BOLD).fontSize(FONT_SIZE_SUB).fillColor("#000");
          doc.text(`${currentTestBranch.sub(photoTitle)} ${photoTitle}`, MARGIN, y);
        } else {
          doc.font(FONT_BOLD).fontSize(FONT_SIZE_SUB).fillColor("#000");
          doc.text(photoTitle, MARGIN, y);
        }
        y += headingH_photos;
      } else {
        // Continuation page: same 2×3 grid, nothing but photos.
        y = addNewPage();
      }""",
"""    for (let start = 0; start < allPhotos.length; start += PHOTOS_PER_PAGE) {
      if (start === 0) {
        // First gallery page: keep the full grid together.
        if (y + headingH_photos + GRID_ROWS * rowH_photos + (GRID_ROWS - 1) * gapY > pageMaxY) {
          y = addNewPage();
        }
        if (isDptGallery) {
          // Per spec the "Inspection Photographs" heading is NOT drawn
          // above the six-image layout on the photograph page. The TOC
          // entry and its page number are still registered so the Table
          // of Contents stays complete.
          y += preHeadingGap;
          if (currentTestBranch) currentTestBranch.sub(photoTitle);
        } else {
          y += preHeadingGap;
          if (currentTestBranch) {
            doc.font(FONT_BOLD).fontSize(FONT_SIZE_SUB).fillColor("#000");
            doc.text(`${currentTestBranch.sub(photoTitle)} ${photoTitle}`, MARGIN, y);
          } else {
            doc.font(FONT_BOLD).fontSize(FONT_SIZE_SUB).fillColor("#000");
            doc.text(photoTitle, MARGIN, y);
          }
          y += headingH_photos;
        }
      } else {
        // Continuation page: same 2×3 grid, nothing but photos.
        y = addNewPage();
      }""")

s = rep(s,
"""        // drawPhotoCell draws the caption strip in the top of the cell and
        // fits the image below it (px, py + strip, cellW, photoBox),
        // preserving aspect ratio.
        drawPhotoCell(doc, group[g], px, py, cellW_photos, photoBoxH, FONT_REGULAR, photoBufs[start + g]);""",
"""        // drawPhotoCell draws the caption strip in the top of the cell and
        // fits the image below it (px, py + strip, cellW, photoBox),
        // preserving aspect ratio. DPT cells show only the user caption
        // (blank strip when empty) with "Figure N:" numbering.
        drawPhotoCell(doc, group[g], px, py, cellW_photos, photoBoxH, FONT_REGULAR, photoBufs[start + g],
          isDptGallery ? { figureNo: start + g + 1, hideFilenameFallback: true } : undefined);""")

open(P, "w", encoding="utf-8").write(s)
print("pipeline-report.ts DPT edits:", len(AP))
for a in AP:
    print("  ✓", a)
