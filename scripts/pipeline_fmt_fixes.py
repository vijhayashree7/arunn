#!/usr/bin/env python3
"""Pipeline report formatting fixes (DPT / MPT / Weld Scan / UT thickness):

1. Report titles: drop the redundant "Piping" prefix — the header already
   carries "Process Piping" on line 2, so line 3 is the inspection title
   only (DPT/MPT/Weld Scan/Ultrasonic Testing Report + Visual/Condition).
2. Black bar root cause: rich-text runs accepted ANY pasted background/text
   colour — a pasted dark highlight renders a solid black bar over black
   text. Now dark highlights and near-white text colours are rejected at
   every layer (editor paste, stored-data parse for preview, PDF parse) and
   the PDF renderer defensively skips any dark highlight — existing
   corrupted reports display their text correctly again, nothing overlayed.
3. Tables → 10 pt in the pipeline-only branches (MPT procedure/consumables/
   results, Weld Scan tables + scanning grid, UT thickness header/rows) and
   the UT row-height mismatch (28pt cells advanced by 22pt) is fixed.
   DPT tables already use the 10pt DPT_TABLE_FONT; Vessel/Tank untouched.
4. Figures: pipeline galleries adopt the Vessel/Tank combined bordered box,
   drop filename fallbacks, and auto-number captions ("Figure N:" with a
   manual caption, "FIGURE N" without) sequentially — the front-page primary
   photo participates in the numbering.
"""
import sys

def patch(path, replacements, label):
    s = open(path).read()
    for i, (old, new, cnt) in enumerate(replacements):
        n = s.count(old)
        if n != cnt:
            print(f"[{label}] anchor #{i}: found {n}x, want {cnt}: {old[:100]!r}")
            sys.exit(1)
        s = s.replace(old, new)
    open(path, "w").write(s)
    print(f"[{label}] {len(replacements)} edits applied")

# ─────────────────────────── 1. Report titles ───────────────────────────
patch("src/lib/report-frontpage.ts", [
    ('''// Vessel / Tank titles deliberately do NOT repeat the equipment name: the
// header's second line already identifies the equipment ("Pressure Vessel" /
// "Storage Tank"), so the third line carries only the inspection method
// (e.g. "Dye Penetrant Testing Report" — never "Tank Dye Penetrant Testing
// Report"). Piping titles keep their category prefix ("Process Piping" is a
// generic category, not an equipment name).
export const REPORT_TYPE_TITLE: Record<string, string> = {
  PIPELINE_THICKNESS: "Piping UT Thickness Measurement Report",
  PIPELINE_VISUAL:    "Piping Visual Inspection Report",
  PIPELINE_CONDITION: "Piping Condition Assessment Report",
  PIPELINE_DPT:       "Piping Dye Penetrant Testing Report",
  PIPELINE_MPT:       "Piping Magnetic Particle Testing Report",
  PIPELINE_WELD_SCAN: "Piping Weld Scan Report",''',
     '''// Vessel / Tank titles deliberately do NOT repeat the equipment name: the
// header's second line already identifies the equipment ("Pressure Vessel" /
// "Storage Tank"), so the third line carries only the inspection method
// (e.g. "Dye Penetrant Testing Report" — never "Tank Dye Penetrant Testing
// Report"). Piping titles follow the same convention: "Process Piping" is
// already on the second line, so the third line is the inspection title only
// (e.g. "Dye Penetrant Testing Report" — never "Piping Dye Penetrant
// Testing Report").
export const REPORT_TYPE_TITLE: Record<string, string> = {
  PIPELINE_THICKNESS: "Ultrasonic Testing Report",
  PIPELINE_VISUAL:    "Visual Inspection Report",
  PIPELINE_CONDITION: "Condition Assessment Report",
  PIPELINE_DPT:       "Dye Penetrant Testing Report",
  PIPELINE_MPT:       "Magnetic Particle Testing Report",
  PIPELINE_WELD_SCAN: "Weld Scan Report",''', 1),
], "titles")

# ─────────────────── 2. Black bar: colour sanitisation ───────────────────
# rich-text.tsx — editor paste path (styleDelta) + stored-data parse
# (normSegs, used by both the editor and the preview display).
patch("src/components/rich-text.tsx", [
    ('''function normSegs(raw: unknown): RichSeg[] | null {''',
     '''/**
 * Relative luminance of a #RGB / #RRGGBB colour (0 = black, 1 = white).
 * Unparsable values return -1 so callers can reject them.
 */
export function richColourLuminance(hex: string): number {
  const m = /^#([0-9a-fA-F]{3,8})$/.exec(hex);
  if (!m) return -1;
  let v = m[1];
  if (v.length === 3 || v.length === 4) v = v.slice(0, 3).split("").map((ch) => ch + ch).join("");
  if (v.length < 6) return -1;
  const r = parseInt(v.slice(0, 2), 16) / 255;
  const g = parseInt(v.slice(2, 4), 16) / 255;
  const b = parseInt(v.slice(4, 6), 16) / 255;
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

// Sanity guards for segment colours: a DARK highlight renders as a solid
// black(ish) bar behind black text (text becomes invisible), and a NEAR-WHITE
// text colour is invisible on the white page. Pasted HTML can carry either
// (the toolbar palette cannot), so both are dropped at every layer — editor
// input, stored-data parse (preview) and the PDF renderer.
const HL_MIN_LUMINANCE = 0.5;   // highlights must be light
const TEXT_MAX_LUMINANCE = 0.85; // text must not be (near-)white

function safeHighlight(hex: string): string | undefined {
  const lum = richColourLuminance(hex);
  return hex.length === 7 && lum >= HL_MIN_LUMINANCE ? hex.toLowerCase() : undefined;
}

function safeTextColour(hex: string): string | undefined {
  const lum = richColourLuminance(hex);
  return hex.length === 7 && lum >= 0 && lum <= TEXT_MAX_LUMINANCE ? hex.toLowerCase() : undefined;
}

function normSegs(raw: unknown): RichSeg[] | null {''', 1),
    ('''    if (typeof o.c === "string" && /^#[0-9a-fA-F]{3,8}$/.test(o.c)) seg.c = o.c;
    if (typeof o.h === "string" && /^#[0-9a-fA-F]{3,8}$/.test(o.h)) seg.h = o.h;
    segs.push(seg);
  }
  return segs.length ? segs : null;
}''',
     '''    if (typeof o.c === "string") { const c = safeTextColour(o.c); if (c) seg.c = c; }
    if (typeof o.h === "string") { const h = safeHighlight(o.h); if (h) seg.h = h; }
    segs.push(seg);
  }
  return segs.length ? segs : null;
}''', 1),
    ('''    if (st.color) {
      const hex = toHex(st.color);
      if (hex) next.c = hex;
    }
    if (st.backgroundColor) {
      const hex = toHex(st.backgroundColor);
      if (hex) next.h = hex;
    }''',
     '''    if (st.color) {
      const hex = toHex(st.color);
      if (hex) next.c = safeTextColour(hex);
    }
    if (st.backgroundColor) {
      const hex = toHex(st.backgroundColor);
      // A dark pasted background would print as a black bar over the text —
      // only light (highlight-style) colours are kept.
      if (hex) next.h = safeHighlight(hex);
    }''', 1),
], "rich-text")

# pipeline-report.ts — PDF parse + renderer guards, then the table/figure work.
PDF = "src/lib/pdf/pipeline-report.ts"

LUM_HELPERS = '''
// ─── Rich-segment colour sanity (black-bar prevention) ───
// A DARK highlight painted behind black text produces the "black bar" that
// hides the affected line (pasted HTML can carry such colours even though
// the toolbar palette cannot). Highlights are therefore only kept when they
// are light, and text colours only when they are not (near-)white — applied
// at parse time so EXISTING corrupted reports render their text correctly.
const RT_HL_MIN_LUMINANCE = 0.5;
const RT_TEXT_MAX_LUMINANCE = 0.85;

function rtColourLuminance(hex: string): number {
  const m = /^#([0-9a-fA-F]{6})$/.exec(hex);
  if (!m) return -1;
  const v = m[1];
  const r = parseInt(v.slice(0, 2), 16) / 255;
  const g = parseInt(v.slice(2, 4), 16) / 255;
  const b = parseInt(v.slice(4, 6), 16) / 255;
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

function rtSafeHighlight(hex: string): string | undefined {
  return rtColourLuminance(hex) >= RT_HL_MIN_LUMINANCE ? hex.toLowerCase() : undefined;
}

function rtSafeTextColour(hex: string): string | undefined {
  const lum = rtColourLuminance(hex);
  return lum >= 0 && lum <= RT_TEXT_MAX_LUMINANCE ? hex.toLowerCase() : undefined;
}

function parseRt1(value: string | null | undefined): PdfRtSeg[] | null {'''

patch(PDF, [
    ('function parseRt1(value: string | null | undefined): PdfRtSeg[] | null {',
     LUM_HELPERS, 1),
    ('''    if (typeof o.c === "string" && RT1_COLOUR_RE.test(o.c)) seg.c = o.c;
    if (typeof o.h === "string" && RT1_COLOUR_RE.test(o.h)) seg.h = o.h;''',
     '''    if (typeof o.c === "string" && RT1_COLOUR_RE.test(o.c)) { const c = rtSafeTextColour(o.c); if (c) seg.c = c; }
    if (typeof o.h === "string" && RT1_COLOUR_RE.test(o.h)) { const h = rtSafeHighlight(o.h); if (h) seg.h = h; }''', 1),
    # Renderer defence-in-depth: never paint a dark bar behind text.
    ('''    let cx = x;
    for (const chunk of chunks) {
      if (chunk.seg.h) {
        doc.save();
        doc.rect(cx, y + 1, chunk.w, lineH - 2).fill(chunk.seg.h);
        doc.restore();
      }
      cx += chunk.w;
    }''',
     '''    let cx = x;
    for (const chunk of chunks) {
      if (chunk.seg.h && rtColourLuminance(chunk.seg.h) >= RT_HL_MIN_LUMINANCE) {
        doc.save();
        doc.rect(cx, y + 1, chunk.w, lineH - 2).fill(chunk.seg.h);
        doc.restore();
      }
      cx += chunk.w;
    }''', 1),
], "pdf-blackbar")

print("PART 1 OK")
