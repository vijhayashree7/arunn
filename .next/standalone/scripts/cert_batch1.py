#!/usr/bin/env python3
"""Batch C2 — PDF builder (pipeline-report.ts):
- certificate captions: manual caption only (never filename) drawn ABOVE the
  certificate; blank caption area when empty; multi-page PDF certificates
  continue with caption + "Page x of y" (no filename)
- Inspection Photographs heading re-added above the photo layout for ALL
  report types (styled like the other subsection headings; TOC unchanged)
- rasterizePdfPages: cache poppler output per file (mtime+size key) so the
  two-pass TOC generation and repeat downloads skip re-rasterization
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

# ── 1. gallery: heading for ALL report types ────────────────────────
s = rep(s,
"""        if (y + preHeadingGap + (isDptGallery ? 0 : headingH_photos) + gridH > pageMaxY) {
          y = addNewPage();
        }
        y += preHeadingGap;
        if (isDptGallery) {
          // Per spec the "Inspection Photographs" heading is NOT drawn
          // above the six-image layout on the photograph page. The TOC
          // entry and its page number are still registered so the Table
          // of Contents stays complete.
          if (currentTestBranch) currentTestBranch.sub(photoTitle);
        } else {
          if (currentTestBranch) {
            doc.font(FONT_BOLD).fontSize(FONT_SIZE_SUB).fillColor("#000");
            doc.text(`${currentTestBranch.sub(photoTitle)} ${photoTitle}`, MARGIN, y);
          } else {
            doc.font(FONT_BOLD).fontSize(FONT_SIZE_SUB).fillColor("#000");
            doc.text(photoTitle, MARGIN, y);
          }
          y += headingH_photos;
        }
      } else {""",
"""        if (y + preHeadingGap + headingH_photos + gridH > pageMaxY) {
          y = addNewPage();
        }
        y += preHeadingGap;
        // "Inspection Photographs" heading above the photo layout — same
        // subsection style (bold, sub-heading size) as every other report
        // section. The TOC entry and its page number are registered here.
        if (currentTestBranch) {
          doc.font(FONT_BOLD).fontSize(FONT_SIZE_SUB).fillColor("#000");
          doc.text(`${currentTestBranch.sub(photoTitle)} ${photoTitle}`, MARGIN, y);
        } else {
          doc.font(FONT_BOLD).fontSize(FONT_SIZE_SUB).fillColor("#000");
          doc.text(photoTitle, MARGIN, y);
        }
        y += headingH_photos;
      } else {""")

s = rep(s,
"""    const gridTopY = contentTopY + preHeadingGap + (isDptGallery ? 0 : headingH_photos);""",
"""    const gridTopY = contentTopY + preHeadingGap + headingH_photos;""")

s = rep(s,
"""        // drawPhotoCell draws the caption strip in the top of the cell and
        // fits the image below it (px, py + strip, cellW, photoBox),
        // preserving aspect ratio. DPT cells show only the user caption
        // (blank strip when empty) with "Figure N:" numbering.
        drawPhotoCell(doc, group[g], px, py, cellW_photos, photoBoxH, FONT_REGULAR, photoBufs[start + g],
          isDptGallery ? { figureNo: start + g + 1, hideFilenameFallback: true } : undefined);""",
"""        // drawPhotoCell draws the caption strip in the top of the cell and
        // fits the image below it (px, py + strip, cellW, photoBox),
        // preserving aspect ratio. DPT cells show only the user caption
        // (blank strip when empty) with "Figure N:" numbering.
        drawPhotoCell(doc, group[g], px, py, cellW_photos, photoBoxH, FONT_REGULAR, photoBufs[start + g],
          isDptGallery ? { figureNo: start + g + 1, hideFilenameFallback: true } : undefined);""")

# ── 2. certificate type + collection carry the caption ──────────────
s = rep(s,
"""    certificates?: Array<{
      id: string;
      category: string;
      title: string;
      fileName: string;""",
"""    certificates?: Array<{
      id: string;
      category: string;
      title: string;
      caption?: string | null;
      fileName: string;""")

s = rep(s,
"""  const certificates: Array<{
    id: string; category: string; title: string; fileName: string;
    filePath: string; fileExtension: string; mimeType: string; sortOrder: number;
  }> = (report as any).certificates ?? [];""",
"""  const certificates: Array<{
    id: string; category: string; title: string; caption?: string | null; fileName: string;
    filePath: string; fileExtension: string; mimeType: string; sortOrder: number;
  }> = (report as any).certificates ?? [];""")

# ── 3. certificate slot: manual caption only, blank when empty ──────
s = rep(s,
"""    const CERT_CAPTION_H = 34; // title (11pt bold) + file name (8pt) + gaps""",
"""    const CERT_CAPTION_H = 20; // manual caption line (11pt bold); reserved even when blank""")

s = rep(s,
"""      // Caption: certificate title + uploaded file name
      doc.font(FONT_BOLD).fontSize(11).fillColor("#000");
      doc.text(cert.title || "Certificate", slotX, slotY, { width: slotW, align: "center" });
      doc.font(FONT_REGULAR).fontSize(8).fillColor("#444");
      doc.text(`File: ${cert.fileName}`, slotX, slotY + 16, { width: slotW, align: "center" });
      doc.fillColor("#000");""",
"""      // Caption ABOVE the certificate: ONLY the manually-entered caption.
      // Never the certificate title auto-derived from the upload filename,
      // and never the file name itself — when no caption was entered the
      // caption area stays blank.
      const certCaption = (cert.caption ?? "").trim();
      if (certCaption) {
        doc.font(FONT_BOLD).fontSize(11).fillColor("#000");
        doc.text(certCaption, slotX, slotY, { width: slotW, align: "center" });
        doc.fillColor("#000");
      }""")

s = rep(s,
"""        // Remaining pages of the SAME PDF certificate: full-area pages
        for (let p = 1; p < pageBuffers.length; p++) {
          addNewPage();
          doc.font(FONT_BOLD).fontSize(11).fillColor("#000");
          doc.text(cert.title || "Certificate", MARGIN, contentTopY, { width: usableW, align: "center" });
          doc.font(FONT_REGULAR).fontSize(8).fillColor("#444");
          doc.text(`File: ${cert.fileName}  |  Page ${p + 1} of ${pageBuffers.length}`, MARGIN, contentTopY + 16, { width: usableW, align: "center" });
          doc.fillColor("#000");""",
"""        // Remaining pages of the SAME PDF certificate: full-area pages
        for (let p = 1; p < pageBuffers.length; p++) {
          addNewPage();
          if (certCaption) {
            doc.font(FONT_BOLD).fontSize(11).fillColor("#000");
            doc.text(certCaption, MARGIN, contentTopY, { width: usableW, align: "center" });
            doc.fillColor("#000");
          }
          doc.font(FONT_REGULAR).fontSize(8).fillColor("#444");
          doc.text(`Page ${p + 1} of ${pageBuffers.length}`, MARGIN, contentTopY + 16, { width: usableW, align: "center" });
          doc.fillColor("#000");""")

# ── 4. rasterize cache (poppler output reused across passes/requests) ──
s = rep(s,
"""async function rasterizePdfPages(pdfPath: string): Promise<Buffer[]> {
  if (!existsSync(pdfPath)) return [];
  const tmpDir = mkdtempSync(join(tmpdir(), "pdf-raster-"));""",
"""// Rasterized PDF-certificate pages, cached per file (path + mtime + size).
// The report is rendered twice per download (two-pass TOC) and PDF
// certificates are rasterized with poppler at 150 DPI — by far the most
// expensive step. Caching keeps the second pass instant and makes repeat
// downloads of unchanged reports much faster. Bounded to 12 certificate
// files (oldest evicted first).
const rasterCache = new Map<string, Buffer[]>();
const RASTER_CACHE_MAX = 12;

async function rasterizePdfPages(pdfPath: string): Promise<Buffer[]> {
  if (!existsSync(pdfPath)) return [];
  try {
    const st = statSync(pdfPath);
    const key = `${pdfPath}:${st.mtimeMs}:${st.size}`;
    const hit = rasterCache.get(key);
    if (hit) {
      // LRU-ish refresh: delete + re-insert to keep recency order.
      rasterCache.delete(key);
      rasterCache.set(key, hit);
      return hit;
    }
    const pages = await rasterizePdfPagesUncached(pdfPath);
    if (pages.length > 0) {
      rasterCache.set(key, pages);
      while (rasterCache.size > RASTER_CACHE_MAX) {
        const oldest = rasterCache.keys().next().value as string;
        rasterCache.delete(oldest);
      }
    }
    return pages;
  } catch {
    return rasterizePdfPagesUncached(pdfPath);
  }
}

async function rasterizePdfPagesUncached(pdfPath: string): Promise<Buffer[]> {
  if (!existsSync(pdfPath)) return [];
  const tmpDir = mkdtempSync(join(tmpdir(), "pdf-raster-"));""")

open(P, "w", encoding="utf-8").write(s)
print("pipeline-report.ts C2 edits:", len(AP))
for a in AP: print("  ✓", a)
