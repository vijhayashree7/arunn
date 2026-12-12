#!/usr/bin/env python3
"""Round 15 fixups: Tank/Vessel gallery figure numbers + primary photo
"Figure 1" separate label."""
P = "src/lib/pdf/pipeline-report.ts"
s = open(P).read()


def rep(old, new, count=1):
    global s
    n = s.count(old)
    assert n == count, f"expected {count}, found {n}: {old[:80]!r}"
    s = s.replace(old, new)


# Tank / Vessel galleries: same sequential figure numbering as Piping
rep("""        const tvGalleryOpts = isTankOrVesselLayout
          ? { hideFilenameFallback: true, combinedBorder: true }""",
    """        const tvGalleryOpts = isTankOrVesselLayout
          ? { figureNo, hideFilenameFallback: true, combinedBorder: true }""")

# Primary photo (Tank / Vessel branch): strip always present, "Figure 1"
# label + caption as separate elements.
rep("""            const capText = primaryPhotoCaption && primaryPhotoCaption !== "Primary inspection photo"
              ? String(primaryPhotoCaption)
              : "";
            const capStripH = capText ? 18 : 0;""",
    """            const capText = primaryPhotoCaption && primaryPhotoCaption !== "Primary inspection photo"
              ? String(primaryPhotoCaption)
              : "";
            const capStripH = 18; // strip always present — it carries "Figure 1"
            const figNumText = "Figure 1";""")

rep("""            // White fill first (transparent PNGs), then caption, image and
            // the single border around the WHOLE box.
            doc.rect(MARGIN, boxY, photoAvailW, boxH).fill("#ffffff");
            if (capText) {
              doc.font(FONT_BOLD).fontSize(9).fillColor("#333");
              doc.text(capText, MARGIN, boxY + 4, {
                width: photoAvailW, align: "center", lineBreak: false,
              });
              doc.fillColor("#000");
            }
            doc.image(photoBuf, drawX, drawY, {""",
    """            // White fill first (transparent PNGs), then the "Figure 1"
            // label and the caption (separate elements, Title Case), image
            // and the single border around the WHOLE box.
            doc.rect(MARGIN, boxY, photoAvailW, boxH).fill("#ffffff");
            doc.font(FONT_BOLD).fontSize(9).fillColor("#333");
            doc.text(figNumText, MARGIN + 4, boxY + 4, { lineBreak: false });
            if (capText) {
              const numW1 = doc.widthOfString(figNumText);
              const capLeft1 = MARGIN + 4 + numW1 + 10;
              const capMaxW1 = photoAvailW - (capLeft1 - MARGIN) - 8;
              let disp1 = titleCaseCaption(capText);
              if (doc.widthOfString(disp1) > capMaxW1) {
                const keep1 = Math.floor((capMaxW1 / Math.max(1, doc.widthOfString(disp1))) * disp1.length);
                disp1 = disp1.slice(0, Math.max(1, keep1 - 1)) + "…";
              }
              doc.text(disp1, capLeft1 + Math.max(0, (capMaxW1 - doc.widthOfString(disp1)) / 2), boxY + 4, { lineBreak: false });
            }
            doc.fillColor("#000");
            doc.image(photoBuf, drawX, drawY, {""")

# Primary photo (Piping branch): same treatment.
rep("""            figureCounter = 1;
            const userCaption = String(primaryPhotoCaption ?? "").trim();
            const capText =
              userCaption && userCaption !== "Primary inspection photo"
                ? userCaption
                : "";
            const capStripH = capText ? 18 : 0;""",
    """            figureCounter = 1;
            const userCaption = String(primaryPhotoCaption ?? "").trim();
            const capText =
              userCaption && userCaption !== "Primary inspection photo"
                ? userCaption
                : "";
            const capStripH = 18; // strip always present — it carries "Figure 1"
            const figNumText = "Figure 1";""")

rep("""            // White fill first (transparent PNGs), then caption, image and
            // the single border around the WHOLE box.
            doc.rect(MARGIN, boxY, photoAvailW, boxH).fill("#ffffff");
            doc.font(FONT_BOLD).fontSize(9).fillColor("#333");
            doc.text(capText, MARGIN, boxY + 4, {
              width: photoAvailW, align: "center", lineBreak: false,
            });
            doc.fillColor("#000");
            doc.image(photoBuf, drawX, drawY, {""",
    """            // White fill first, then the "Figure 1" label + caption
            // (separate elements, Title Case), image and the border.
            doc.rect(MARGIN, boxY, photoAvailW, boxH).fill("#ffffff");
            doc.font(FONT_BOLD).fontSize(9).fillColor("#333");
            doc.text(figNumText, MARGIN + 4, boxY + 4, { lineBreak: false });
            if (capText) {
              const numW1 = doc.widthOfString(figNumText);
              const capLeft1 = MARGIN + 4 + numW1 + 10;
              const capMaxW1 = photoAvailW - (capLeft1 - MARGIN) - 8;
              let disp1 = titleCaseCaption(capText);
              if (doc.widthOfString(disp1) > capMaxW1) {
                const keep1 = Math.floor((capMaxW1 / Math.max(1, doc.widthOfString(disp1))) * disp1.length);
                disp1 = disp1.slice(0, Math.max(1, keep1 - 1)) + "…";
              }
              doc.text(disp1, capLeft1 + Math.max(0, (capMaxW1 - doc.widthOfString(disp1)) / 2), boxY + 4, { lineBreak: false });
            }
            doc.fillColor("#000");
            doc.image(photoBuf, drawX, drawY, {""")

open(P, "w").write(s)
print("pipeline-report.ts: gallery numbering unified + primary Figure 1")
