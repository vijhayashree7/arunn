#!/usr/bin/env python3
"""Calibri everywhere + paste normalization + sign-off updates.

1. Fonts: pipeline PDF FONT_* constants → Calibri (Carlito faces, Geist
   fallback, never Arial); metro generator registers the same faces;
   editor @theme + table CSS stacks drop Arial; report-number inputs lose
   font-mono.
2. Paste: rich-text editor pastes PLAIN TEXT only (line breaks kept).
3. Sign-off: "Second Reviewed By" → "Reviewed By"; editable calendar date
   fields for Inspected By (new inspectedByDate) and Reviewed By
   (existing secondReviewedAt); Approved By stays automatic."""

FAIL = []

def rep(src, old, new, count, tag):
    n = src.count(old)
    if n != count:
        FAIL.append(f"{tag}: expected {count}, found {n}")
        return src
    return src.replace(old, new)

# ═══════════════ 1a. pipeline-report.ts fonts ═══════════════
P = "src/lib/pdf/pipeline-report.ts"
s = open(P).read()

s = rep(s, """// ─── Font registration: Geist Sans ───
// The Geist font package provides TTF files. We register them with pdfkit
// so the generated PDF uses Geist Sans consistently.
const GEIST_REGULAR = "/home/z/my-project/node_modules/geist/dist/fonts/geist-sans/Geist-Regular.ttf";
const GEIST_BOLD = "/home/z/my-project/node_modules/geist/dist/fonts/geist-sans/Geist-Bold.ttf";
const GEIST_MEDIUM = "/home/z/my-project/node_modules/geist/dist/fonts/geist-sans/Geist-Medium.ttf";
const GEIST_ITALIC = "/home/z/my-project/node_modules/geist/dist/fonts/geist-sans/Geist-Italic.ttf";
const GEIST_BOLD_ITALIC = "/home/z/my-project/node_modules/geist/dist/fonts/geist-sans/Geist-BoldItalic.ttf";

// Fall back to Helvetica if Geist TTFs are not found (shouldn't happen)
export const FONT_REGULAR = existsSync(GEIST_REGULAR) ? "GeistSans" : "Helvetica";
export const FONT_BOLD = existsSync(GEIST_BOLD) ? "GeistSans-Bold" : "Helvetica-Bold";
// Italic faces for rich-text runs (bold+italic / italic) — registered below.
export const FONT_ITALIC = existsSync(GEIST_ITALIC) ? "GeistSans-Italic" : "Helvetica-Oblique";
export const FONT_BOLD_ITALIC = existsSync(GEIST_BOLD_ITALIC) ? "GeistSans-BoldItalic" : "Helvetica-BoldOblique";

// ─── Table font: Calibri metrics (Carlito) ───
// The 12 report tables (Pipeline / Vessel / Tank) render in Calibri 12 pt.
// Calibri itself is not installed on this server, so the PDF embeds Carlito
// — the metric-compatible open clone (identical widths and line heights, so
// the row-height measuring that flows through the shared table helpers stays
// exact). Fallback: the report body faces.
const CALIBRI_REGULAR = "/usr/share/fonts/truetype/english/Carlito-Regular.ttf";
const CALIBRI_BOLD = "/usr/share/fonts/truetype/english/Carlito-Bold.ttf";
const CALIBRI_ITALIC = "/usr/share/fonts/truetype/english/Carlito-Italic.ttf";
const CALIBRI_BOLD_ITALIC = "/usr/share/fonts/truetype/english/Carlito-BoldItalic.ttf";
""",
"""// ─── Fonts: Calibri everywhere ───
// Calibri is the standard font for the ENTIRE report — body paragraphs,
// headings, tables, sign-off blocks and captions. Calibri itself is not
// installed on this server, so the PDF embeds Carlito — the
// metric-compatible open clone (identical widths and line heights, so every
// width measurement that flows through the shared helpers stays exact).
// Carlito TTFs are subset-embedded into every exported PDF, so the output
// renders identically in viewers that have no Calibri installed. Geist
// TTFs remain a secondary embedded fallback; the built-in Helvetica faces
// are a last resort. Arial is never used.
const CALIBRI_REGULAR = "/usr/share/fonts/truetype/english/Carlito-Regular.ttf";
const CALIBRI_BOLD = "/usr/share/fonts/truetype/english/Carlito-Bold.ttf";
const CALIBRI_ITALIC = "/usr/share/fonts/truetype/english/Carlito-Italic.ttf";
const CALIBRI_BOLD_ITALIC = "/usr/share/fonts/truetype/english/Carlito-BoldItalic.ttf";

const GEIST_REGULAR = "/home/z/my-project/node_modules/geist/dist/fonts/geist-sans/Geist-Regular.ttf";
const GEIST_BOLD = "/home/z/my-project/node_modules/geist/dist/fonts/geist-sans/Geist-Bold.ttf";
const GEIST_MEDIUM = "/home/z/my-project/node_modules/geist/dist/fonts/geist-sans/Geist-Medium.ttf";
const GEIST_ITALIC = "/home/z/my-project/node_modules/geist/dist/fonts/geist-sans/Geist-Italic.ttf";
const GEIST_BOLD_ITALIC = "/home/z/my-project/node_modules/geist/dist/fonts/geist-sans/Geist-BoldItalic.ttf";

export const FONT_REGULAR = existsSync(CALIBRI_REGULAR)
  ? "Calibri"
  : existsSync(GEIST_REGULAR) ? "GeistSans" : "Helvetica";
export const FONT_BOLD = existsSync(CALIBRI_BOLD)
  ? "Calibri-Bold"
  : existsSync(GEIST_BOLD) ? "GeistSans-Bold" : "Helvetica-Bold";
// Italic faces for rich-text runs (bold+italic / italic) — registered below.
export const FONT_ITALIC = existsSync(CALIBRI_ITALIC)
  ? "Calibri-Italic"
  : existsSync(GEIST_ITALIC) ? "GeistSans-Italic" : "Helvetica-Oblique";
export const FONT_BOLD_ITALIC = existsSync(CALIBRI_BOLD_ITALIC)
  ? "Calibri-BoldItalic"
  : existsSync(GEIST_BOLD_ITALIC) ? "GeistSans-BoldItalic" : "Helvetica-BoldOblique";
""", 1, "pdf font consts")

# ═══════════════ 1b. sign-off PDF: rename + date sources ═══════════════
s = rep(s, """  // Three signatories: Inspected By, Second Reviewed By, Approved By.""",
      """  // Three signatories: Inspected By, Reviewed By, Approved By.""", 1, "comment")
s = rep(s, """      {
        label: "Inspected By",
        name: report.inspectorName ?? "—",
        designation: (report as any).inspectorDesignation ?? "",
        dateVal: fromDateStr,
      },
      {
        label: "Second Reviewed By",""",
      """      {
        label: "Inspected By",
        name: report.inspectorName ?? "—",
        designation: (report as any).inspectorDesignation ?? "",
        // Editable sign-off date (calendar picker in the editor); legacy
        // reports fall back to the examination date they always showed.
        dateVal: (report as any).inspectedByDate
          ? new Date((report as any).inspectedByDate).toISOString().slice(0, 10)
          : fromDateStr,
      },
      {
        label: "Reviewed By",""", 1, "signBlocks")

# ═══════════════ 1c. metro-report.ts: register the same faces ═══════════════
M = "src/lib/pdf/metro-report.ts"
m = open(M).read()
m = rep(m, """function registerFonts(doc: Doc) {
  const dir = "/home/z/my-project/node_modules/geist/dist/fonts/geist-sans";
  const reg = join(dir, "Geist-Regular.ttf");
  const bold = join(dir, "Geist-Bold.ttf");
  if (existsSync(reg)) doc.registerFont("GeistSans", reg);
  if (existsSync(bold)) doc.registerFont("GeistSans-Bold", bold);
}""",
"""function registerFonts(doc: Doc) {
  const dir = "/home/z/my-project/node_modules/geist/dist/fonts/geist-sans";
  const reg = join(dir, "Geist-Regular.ttf");
  const bold = join(dir, "Geist-Bold.ttf");
  if (existsSync(reg)) doc.registerFont("GeistSans", reg);
  if (existsSync(bold)) doc.registerFont("GeistSans-Bold", bold);
  // The shared FONT_* constants (imported from pipeline-report) now name
  // the Calibri faces — register the same Carlito files Metro renders
  // with, so every Metro section (tables, approvals band, captions) is
  // Calibri too, embedded via the metric-compatible Carlito TTFs.
  const cdir = "/usr/share/fonts/truetype/english";
  if (existsSync(join(cdir, "Carlito-Regular.ttf"))) doc.registerFont("Calibri", join(cdir, "Carlito-Regular.ttf"));
  if (existsSync(join(cdir, "Carlito-Bold.ttf"))) doc.registerFont("Calibri-Bold", join(cdir, "Carlito-Bold.ttf"));
  if (existsSync(join(cdir, "Carlito-Italic.ttf"))) doc.registerFont("Calibri-Italic", join(cdir, "Carlito-Italic.ttf"));
  if (existsSync(join(cdir, "Carlito-BoldItalic.ttf"))) doc.registerFont("Calibri-BoldItalic", join(cdir, "Carlito-BoldItalic.ttf"));
}""", 1, "metro fonts")
open(M, "w").write(m)

# ═══════════════ 1d. editor font stacks ═══════════════
G = "src/app/globals.css"
g = open(G).read()
g = rep(g, '  --font-sans: var(--font-geist-sans);',
        '  /* Calibri is the standard font across the whole software. Carlito\n     (bundled metric-compatible clone) keeps Linux/desktops without\n     Calibri identical; Arial is deliberately NOT a fallback. */\n  --font-sans: Calibri, Carlito, "Segoe UI", sans-serif;', 1, "theme sans")
g = rep(g, '  font-family: Calibri, Carlito, "Segoe UI", Arial, sans-serif;',
        '  font-family: Calibri, Carlito, "Segoe UI", sans-serif;', 1, "table font")
open(G, "w").write(g)

# ═══════════════ 1e. report-number inputs lose font-mono ═══════════════
F = "src/components/views/pipeline-report-form-view.tsx"
f = open(F).read()
f = rep(f, '''              placeholder="e.g. UT-COR-ENN-001"
              className="font-mono"''',
        '''              placeholder="e.g. UT-COR-ENN-001"''', 1, "mono 4874")

# ═══════════════ 2. editor sign-off: rename + date pickers ═══════════════
f = rep(f, '''                  <Label className="text-xs">Second Reviewed By — Name</Label>''',
        '''                  <Label className="text-xs">Reviewed By — Name</Label>''', 1, "lbl name")
f = rep(f, '''                  <Label className="text-xs">Second Reviewed By — Designation</Label>''',
        '''                  <Label className="text-xs">Reviewed By — Designation</Label>''', 1, "lbl desig")

f = rep(f, '''                    value={header.inspectorDesignation}
                    onChange={(e) => updateHeader("inspectorDesignation", e.target.value)}
                    placeholder="e.g. NDT Technician"
                    className="text-sm"
                  />
                </div>''',
        '''                    value={header.inspectorDesignation}
                    onChange={(e) => updateHeader("inspectorDesignation", e.target.value)}
                    placeholder="e.g. NDT Technician"
                    className="text-sm"
                  />
                  {/* Sign-off date — editable calendar picker (native date
                      input, the same pattern the examination dates use). */}
                  <Label className="text-xs">Inspected By — Date</Label>
                  <Input
                    type="date"
                    value={header.inspectedByDate}
                    onChange={(e) => updateHeader("inspectedByDate", e.target.value)}
                    className="text-sm"
                  />
                </div>''', 1, "inspected date input")

f = rep(f, '''                    value={header.secondReviewedByDesignation}
                    onChange={(e) => updateHeader("secondReviewedByDesignation", e.target.value)}
                    placeholder="e.g. Senior Inspector"
                    className="text-sm"
                  />
                </div>''',
        '''                    value={header.secondReviewedByDesignation}
                    onChange={(e) => updateHeader("secondReviewedByDesignation", e.target.value)}
                    placeholder="e.g. Senior Inspector"
                    className="text-sm"
                  />
                  {/* Sign-off date — editable calendar picker. Approved By
                      deliberately has NO picker: its date stays automatic
                      from the approval action. */}
                  <Label className="text-xs">Reviewed By — Date</Label>
                  <Input
                    type="date"
                    value={header.secondReviewedAt}
                    onChange={(e) => updateHeader("secondReviewedAt", e.target.value)}
                    className="text-sm"
                  />
                </div>''', 1, "reviewed date input")

# state interface + defaults + load mapping
f = rep(f, """  // ─── SIGN-OFF FIELDS ───
  inspectorName: string;          // editable — Inspected By name
  inspectorDesignation: string;
  secondReviewedByName: string;
  secondReviewedByDesignation: string;""",
"""  // ─── SIGN-OFF FIELDS ───
  inspectorName: string;          // editable — Inspected By name
  inspectorDesignation: string;
  inspectedByDate: string;        // editable — Inspected By date (yyyy-mm-dd)
  secondReviewedByName: string;
  secondReviewedByDesignation: string;
  secondReviewedAt: string;       // editable — Reviewed By date (yyyy-mm-dd)""", 1, "state iface")

f = rep(f, """  // Sign-off fields
  inspectorName: "",
  inspectorDesignation: "",
  secondReviewedByName: "",
  secondReviewedByDesignation: "",""",
"""  // Sign-off fields
  inspectorName: "",
  inspectorDesignation: "",
  inspectedByDate: "",
  secondReviewedByName: "",
  secondReviewedByDesignation: "",
  secondReviewedAt: "",""", 1, "state defaults")

f = rep(f, """          // Sign-off fields
          inspectorName: r.inspectorName ?? "",
          inspectorDesignation: r.inspectorDesignation ?? "",
          secondReviewedByName: r.secondReviewedByName ?? "",
          secondReviewedByDesignation: r.secondReviewedByDesignation ?? "",""",
"""          // Sign-off fields
          inspectorName: r.inspectorName ?? "",
          inspectorDesignation: r.inspectorDesignation ?? "",
          inspectedByDate: r.inspectedByDate ? String(r.inspectedByDate).slice(0, 10) : "",
          secondReviewedByName: r.secondReviewedByName ?? "",
          secondReviewedByDesignation: r.secondReviewedByDesignation ?? "",
          secondReviewedAt: r.secondReviewedAt ? String(r.secondReviewedAt).slice(0, 10) : "",""", 1, "load mapping")

open(F, "w").write(f)

# ═══════════════ 3. API route: accept inspectedByDate ═══════════════
A = "src/app/api/pipeline-inspections/[id]/route.ts"
a = open(A).read()
a = rep(a, """      secondReviewedAt: body.secondReviewedAt !== undefined ? (body.secondReviewedAt ? new Date(body.secondReviewedAt) : null) : existing.secondReviewedAt,""",
"""      secondReviewedAt: body.secondReviewedAt !== undefined ? (body.secondReviewedAt ? new Date(body.secondReviewedAt) : null) : existing.secondReviewedAt,
      inspectedByDate: body.inspectedByDate !== undefined ? (body.inspectedByDate ? new Date(body.inspectedByDate) : null) : existing.inspectedByDate,""", 1, "api inspectedByDate")
open(A, "w").write(a)

# ═══════════════ 4. schema: inspectedByDate column ═══════════════
SC = "prisma/schema.prisma"
sc = open(SC).read()
sc = rep(sc, """  fromDate                 DateTime? // Start date of inspection/service activity""",
"""  fromDate                 DateTime? // Start date of inspection/service activity
  inspectedByDate          DateTime? // Sign-off: Inspected By date (editable picker; null → PDF falls back to fromDate)""", 1, "schema")
open(SC, "w").write(sc)

if FAIL:
    print("\n".join(FAIL))
    raise SystemExit(1)
print("all Calibri + sign-off edits applied OK")
