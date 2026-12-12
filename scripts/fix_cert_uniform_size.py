#!/usr/bin/env python3
"""Uniform certificate geometry (req 2, "same consistent size"):

Every certificate slot now reserves the SAME overhead (category sub-heading
band + certificate heading + caption band) whether or not a sub-heading is
drawn, and every certificate image area gets the same FIXED height
(imgHStd) computed from the first page's available band (the tightest
case). Result: every certificate renders at the same size on every page,
a lone final certificate sits in the top half at that same size, and
nothing is ever enlarged or stretched (fit preserves aspect ratio).
"""
P = "src/lib/pdf/pipeline-report.ts"
src = open(P).read()


def rep(old, new, count=1):
    global src
    n = src.count(old)
    assert n == count, f"expected {count}, found {n}: {old[:70]!r}"
    src = src.replace(old, new)


# ── 1. uniform geometry constants ──
rep(
    '    const CERT_SUBHEAD_H = 22; // category sub-heading line (bold 14pt) — first cert of a category only\n'
    '    const CERT_HEADING_H = 18; // per-certificate heading line (bold 11pt)\n'
    '    const CERT_CAPTION_H = 18; // manual caption line (italic 10pt); reserved even when blank\n'
    '    const CERT_GAP = 24;       // vertical gap between the two certificates\n',
    '    const CERT_SUBHEAD_H = 22; // category sub-heading line (bold 14pt) — first cert of a category only\n'
    '    const CERT_HEADING_H = 18; // per-certificate heading line (bold 11pt)\n'
    '    const CERT_CAPTION_H = 18; // manual caption line (italic 10pt); reserved even when blank\n'
    '    const CERT_GAP = 24;       // vertical gap between the two certificates\n'
    '    // UNIFORM SLOT GEOMETRY: the overhead below is reserved in EVERY slot\n'
    '    // (even when the category sub-heading is absent) and the image area is\n'
    '    // a fixed height, so every certificate renders at the SAME size on\n'
    '    // every page — including a lone final certificate in the top half.\n'
    '    const CERT_SLOT_OVERHEAD = CERT_SUBHEAD_H + CERT_HEADING_H + CERT_CAPTION_H; // 58\n'
    '    const certFirstPageTop = contentTopY + 44; // page 1 also carries the section main heading\n'
    '    const certSlotH = Math.floor((pageMaxY - certFirstPageTop - CERT_GAP) / 2); // half-page slot\n'
    '    const certImgH = Math.max(40, certSlotH - CERT_SLOT_OVERHEAD); // fixed image height\n',
)

# ── 2. drawCertSlot: fixed image area, heading band always reserved ──
rep(
    """    const drawCertSlot = async (
      cert: typeof certificates[0],
      slotX: number,
      slotY: number,
      slotW: number,
      slotH: number,
      sectionHeading: string | null,
    ): Promise<number> => {
      let cy = slotY;
      if (sectionHeading) {
        doc.font(FONT_BOLD).fontSize(FONT_SIZE_SUB).fillColor("#000");
        doc.text(sectionHeading, slotX, cy, { width: slotW });
        cy += CERT_SUBHEAD_H;
      }
      // The certificate's own heading — immediately above it, centred.
      doc.font(FONT_BOLD).fontSize(11).fillColor("#000");
      doc.text(certHeadingLabel(cert), slotX, cy, { width: slotW, align: "center" });
      cy += CERT_HEADING_H;
      // Manual caption only — never the filename; when no caption was
      // entered the area stays blank but remains reserved so slots stay
      // aligned.
      const certCaption = (cert.caption ?? "").trim();
      if (certCaption) {
        doc.font(FONT_ITALIC).fontSize(10).fillColor("#000");
        doc.text(certCaption, slotX, cy + 1, { width: slotW, align: "center" });
        doc.fillColor("#000");
      }
      cy += CERT_CAPTION_H;

      const imgY = cy;
      const imgH = Math.max(40, slotY + slotH - imgY);
      // Light border around the certificate's image area
      doc.rect(slotX, imgY, slotW, imgH).stroke("#ddd");""",
    """    const drawCertSlot = async (
      cert: typeof certificates[0],
      slotX: number,
      slotY: number,
      slotW: number,
      imgH: number,
      sectionHeading: string | null,
    ): Promise<number> => {
      // The category sub-heading (when this is the first certificate of its
      // category) sits in a band that is RESERVED in every slot — slots
      // without a sub-heading keep the band blank so every certificate's
      // heading, caption and image line up at identical offsets.
      if (sectionHeading) {
        doc.font(FONT_BOLD).fontSize(FONT_SIZE_SUB).fillColor("#000");
        doc.text(sectionHeading, slotX, slotY, { width: slotW });
      }
      // The certificate's own heading — immediately above it, centred.
      doc.font(FONT_BOLD).fontSize(11).fillColor("#000");
      doc.text(certHeadingLabel(cert), slotX, slotY + CERT_SUBHEAD_H, { width: slotW, align: "center" });
      // Manual caption only — never the filename; when no caption was
      // entered the area stays blank but remains reserved so slots stay
      // aligned.
      const certCaption = (cert.caption ?? "").trim();
      if (certCaption) {
        doc.font(FONT_ITALIC).fontSize(10).fillColor("#000");
        doc.text(certCaption, slotX, slotY + CERT_SUBHEAD_H + CERT_HEADING_H + 1, { width: slotW, align: "center" });
        doc.fillColor("#000");
      }

      // FIXED image area — identical for every certificate in the report.
      const imgY = slotY + CERT_SLOT_OVERHEAD;
      const imageH = Math.max(40, imgH);
      // Light border around the certificate's image area
      doc.rect(slotX, imgY, slotW, imageH).stroke("#ddd");""",
)

# image placements inside drawCertSlot now use imageH
rep(
    "        doc.text(`[File missing: ${cert.fileName}]`, slotX, imgY + imgH / 2, { width: slotW, align: \"center\" });",
    "        doc.text(`[File missing: ${cert.fileName}]`, slotX, imgY + imageH / 2, { width: slotW, align: \"center\" });",
)
rep(
    '          doc.text("[Could not rasterize PDF certificate]", slotX, imgY + imgH / 2, { width: slotW, align: "center" });',
    '          doc.text("[Could not rasterize PDF certificate]", slotX, imgY + imageH / 2, { width: slotW, align: "center" });',
)
rep(
    "          doc.image(pageBuffers[0], slotX, imgY, { fit: [slotW, imgH], align: \"center\", valign: \"center\" });",
    "          doc.image(pageBuffers[0], slotX, imgY, { fit: [slotW, imageH], align: \"center\", valign: \"center\" });",
)
rep(
    "          doc.text(\"[Could not embed image]\", slotX, imgY + imgH / 2, { width: slotW, align: \"center\" });",
    "          doc.text(\"[Could not embed image]\", slotX, imgY + imageH / 2, { width: slotW, align: \"center\" });",
)
rep(
    "          doc.image(imgBuf, slotX, imgY, { fit: [slotW, imgH], align: \"center\", valign: \"center\" });",
    "          doc.image(imgBuf, slotX, imgY, { fit: [slotW, imageH], align: \"center\", valign: \"center\" });",
)

# ── 3. the flow loop: fixed slot geometry everywhere ──
rep(
    """    for (let start = 0; start < flowCerts.length; start += 2) {
      addNewPage();
      let top = contentTopY;
      if (start === 0) {
        // Section main heading on the FIRST certificate page (never alone).
        doc.font(FONT_BOLD).fontSize(FONT_SIZE_MAIN).fillColor("#000");
        doc.text(`${certBranch.main()}. Certification`, MARGIN, contentTopY, { width: usableW });
        top = contentTopY + 44;
      }
      const availH = pageMaxY - top;
      const pair = flowCerts.slice(start, start + 2);
      const twoUp = pair.length === 2;
      // EVERY certificate — in a pair or alone — gets the same
      // half-page slot, so a final lone certificate keeps exactly the
      // size of the certificates above it (bottom half stays empty).
      const slotH = Math.floor((availH - CERT_GAP) / 2);

      // First certificate of the pair (upper half)
      const extraPages = await drawCertSlot(pair[0], MARGIN, top, usableW, slotH, sectionHeadingFor(pair[0]));
      if (!twoUp) continue; // odd total → final certificate alone in the upper half
      if (extraPages > 0) {
        // The first certificate's extra PDF pages consumed the rest of this
        // page — the second certificate starts on a fresh page.
        addNewPage();
        await drawCertSlot(pair[1], MARGIN, contentTopY, usableW, Math.floor((pageMaxY - contentTopY - CERT_GAP) / 2), sectionHeadingFor(pair[1]));
      } else {
        // Second certificate (lower half)
        const slot2Y = top + slotH + CERT_GAP;
        await drawCertSlot(pair[1], MARGIN, slot2Y, usableW, slotH, sectionHeadingFor(pair[1]));
      }
    }""",
    """    for (let start = 0; start < flowCerts.length; start += 2) {
      addNewPage();
      const isFirstPage = start === 0;
      if (isFirstPage) {
        // Section main heading on the FIRST certificate page (never alone).
        doc.font(FONT_BOLD).fontSize(FONT_SIZE_MAIN).fillColor("#000");
        doc.text(`${certBranch.main()}. Certification`, MARGIN, contentTopY, { width: usableW });
      }
      // Slot tops: page 1 starts below the main heading; later pages start
      // at contentTopY. The slot size and image height are FIXED constants,
      // so a certificate never changes size between (or within) pages — a
      // lone final certificate occupies the TOP half at the same size as
      // every other certificate and the bottom half stays empty.
      const slotTop = isFirstPage ? certFirstPageTop : contentTopY;
      const pair = flowCerts.slice(start, start + 2);
      const twoUp = pair.length === 2;

      // First certificate of the pair (upper half)
      const extraPages = await drawCertSlot(pair[0], MARGIN, slotTop, usableW, certImgH, sectionHeadingFor(pair[0]));
      if (!twoUp) continue; // odd total → final certificate alone in the upper half
      if (extraPages > 0) {
        // The first certificate's extra PDF pages consumed the rest of this
        // page — the second certificate starts on a fresh page, top half,
        // same fixed size.
        addNewPage();
        await drawCertSlot(pair[1], MARGIN, contentTopY, usableW, certImgH, sectionHeadingFor(pair[1]));
      } else {
        // Second certificate (lower half)
        const slot2Y = slotTop + certSlotH + CERT_GAP;
        await drawCertSlot(pair[1], MARGIN, slot2Y, usableW, certImgH, sectionHeadingFor(pair[1]));
      }
    }""",
)

open(P, "w").write(src)
print("uniform certificate geometry applied")
for probe in ("certSlotH", "certImgH", "CERT_SLOT_OVERHEAD", "imgHStd"):
    print(f"  {probe}: {src.count(probe)} refs")
