#!/usr/bin/env python3
"""Primary Inspection Photograph caption correction (Piping / Vessel / Tank).

Requirement: the front-page primary photo must display ONLY the caption the
user entered — no automatic "FIGURE 1" / "Figure 1: …" label, nothing when
blank, never the filename or the stored default caption. Automatic figure
numbering keeps applying to the OTHER photo galleries / figure sections
exactly as today (piping galleries still start at FIGURE 2 because the
primary photo still occupies FIGURE 1 in the counter; tank/vessel DPT
galleries keep their own numbering) — only the primary photo's own label
changes. Metro reports are a separate generator — untouched.
"""
P = "src/lib/pdf/pipeline-report.ts"
src = open(P).read()


def rep(old, new, count=1):
    global src
    n = src.count(old)
    assert n == count, f"expected {count}, found {n}: {old[:70]!r}"
    src = src.replace(old, new)


# ── 1. numbering comment: the counter keeps counting the primary, but the
#      primary itself is no longer labelled ──
rep(
    """  // Figure numbering source for the report: the front-page primary photo
  // (when displayed) consumes FIGURE 1; gallery photos continue from there.
  let figureCounter = 0;""",
    """  // Figure numbering source for the report: the front-page primary photo
  // (when displayed) still occupies FIGURE 1 in the counter, so the other
  // photo galleries keep their current numbering (FIGURE 2, 3, …) — but the
  // primary photo itself is NOT labelled with a figure number; it shows
  // only the user-entered caption.
  let figureCounter = 0;""",
)

# ── 2. primary photo caption: user caption only, blank stays blank ──
rep(
    """          } else {
            // Pipeline reports use the same combined bordered box as
            // Tank / Vessel: caption strip on top, photograph fitted below
            // at its original aspect ratio (fit — never stretched). The
            // primary photo is FIGURE 1 (manual caption shown as
            // "Figure 1: …"); gallery numbering continues from 2.
            figureCounter = 1;
            const capText = primaryPhotoCaption && primaryPhotoCaption !== "Primary inspection photo"
              ? `Figure 1: ${String(primaryPhotoCaption)}`
              : "FIGURE 1";
            const capStripH = 18;""",
    """          } else {
            // Pipeline reports use the same combined bordered box as
            // Tank / Vessel: caption strip on top, photograph fitted below
            // at its original aspect ratio (fit — never stretched).
            //
            // PRIMARY PHOTO CAPTION — only what the user entered, verbatim:
            // blank stays blank. No automatic "FIGURE 1" / "Figure 1: …"
            // label, no filename, and not the "Primary inspection photo"
            // default the upload endpoint stores for empty captions.
            // figureCounter still counts the primary as FIGURE 1 so every
            // other gallery keeps its current numbering (FIGURE 2, 3, …).
            figureCounter = 1;
            const userCaption = String(primaryPhotoCaption ?? "").trim();
            const capText =
              userCaption && userCaption !== "Primary inspection photo"
                ? userCaption
                : "";
            const capStripH = capText ? 18 : 0;""",
)

open(P, "w").write(src)
print("primary caption fix applied")
print("  'FIGURE 1' literals left in file:", src.count('"FIGURE 1"'))
print("  'Figure 1: ' template left:", src.count("`Figure 1: "))
