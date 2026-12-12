# Extract the shared docx toolkit out of word/hardness-report.ts into
# src/lib/word/docx-kit.ts so the ECT Word generator uses the SAME engine.
import re

HARD = "src/lib/word/hardness-report.ts"
KIT = "src/lib/word/docx-kit.ts"
s = open(HARD, encoding="utf8").read()

start = s.index("// ── Text measurement")
end = s.index("// ═══ Entry point ═══")
body = s[start:end].rstrip() + "\n"

# Parameterize the two hardness-specific validator knobs.
old5 = '''      // 5 — exact-height rows that CARRY AN IMAGE (photo cells / certificate
      // slots) keep the shared minimum so images can never be cropped.
      // Text-only exact rows (label/value, matrix, average) keep their own
      // shared height — they hold text, not images.
      const rowHasImage = (r: RowSpec): boolean =>
        r.cells.some((c) => c.children.some((ch) => ch.kind === "image"));
      for (const r of b.rows) {
        if (rowHasImage(r) && r.exactHeightTwip && r.exactHeightTwip < ptToTwip(CERTS.minImageH + PHOTO_GRID.captionStripH)) {
          r.exactHeightTwip = ptToTwip(CERTS.minImageH + PHOTO_GRID.captionStripH);
          corrections.push("image row raised to the shared minimum (caption strip + minimum image height)");
        }
      }'''
new5 = '''      // 5 — exact-height rows that CARRY AN IMAGE (photo cells / certificate
      // slots) keep the shared minimum so images can never be cropped.
      // Text-only exact rows (label/value, matrix, average) keep their own
      // shared height — they hold text, not images.
      const rowHasImage = (r: RowSpec): boolean =>
        r.cells.some((c) => c.children.some((ch) => ch.kind === "image"));
      const imageRowMinTwip = opts.imageRowMinTwip ?? ptToTwip(CERTS.minImageH + PHOTO_GRID.captionStripH);
      for (const r of b.rows) {
        if (rowHasImage(r) && r.exactHeightTwip && r.exactHeightTwip < imageRowMinTwip) {
          r.exactHeightTwip = imageRowMinTwip;
          corrections.push("image row raised to the shared minimum (caption strip + minimum image height)");
        }
      }'''
assert old5 in body, "validator rule 5"
body = body.replace(old5, new5, 1)

old7 = '''  // 7 — certificate discipline: at most CERTS.slotsPerPage per page.
  let certSlotsThisPage = 0;
  for (const b of blocks) {
    if (b.kind === "pageBreak") { certSlotsThisPage = 0; continue; }
    if (b.kind === "table" && (b as TableBlock).rows.length === 1
      && (b as TableBlock).rows[0].exactHeightTwip
      && (b as TableBlock).borders === "grid"
      && (b as TableBlock).rows[0].cells.some((c) => c.borderHex === "DDDDDD")) {
      certSlotsThisPage += 1;
      if (certSlotsThisPage > CERTS.slotsPerPage) {'''
new7 = '''  // 7 — certificate discipline: at most opts.certSlotsPerPage per page.
  const slotsPerPage = opts.certSlotsPerPage ?? CERTS.slotsPerPage;
  const areaBorder = opts.certAreaBorderHex ?? CERTS.areaBorder.replace("#", "").toUpperCase();
  let certSlotsThisPage = 0;
  for (const b of blocks) {
    if (b.kind === "pageBreak") { certSlotsThisPage = 0; continue; }
    if (b.kind === "table" && (b as TableBlock).rows.length === 1
      && (b as TableBlock).rows[0].exactHeightTwip
      && (b as TableBlock).borders === "grid"
      && (b as TableBlock).rows[0].cells.some((c) => c.borderHex === areaBorder)) {
      certSlotsThisPage += 1;
      if (certSlotsThisPage > slotsPerPage) {'''
assert old7 in body, "validator rule 7"
body = body.replace(old7, new7, 1)

old7b = '''export interface HardnessDocxLayoutValidation {
  checks: string[];
  corrections: string[];
}
function validateAndCorrectBlocks(blocks: Block[]): HardnessDocxLayoutValidation {'''
new7b = '''export interface HardnessDocxLayoutValidation {
  checks: string[];
  corrections: string[];
}
export interface DocxValidateOptions {
  /** Minimum exact height (twips) for rows that carry an image. */
  imageRowMinTwip?: number;
  /** Maximum certificate slots per page (default: the shared two). */
  certSlotsPerPage?: number;
  /** Cell border colour that marks a certificate image-area row. */
  certAreaBorderHex?: string;
}
export function validateAndCorrectBlocks(blocks: Block[], opts: DocxValidateOptions = {}): HardnessDocxLayoutValidation {'''
assert old7b in body, "validator signature"
body = body.replace(old7b, new7b, 1)

kit = '''// ─── Shared DOCX toolkit (single engine for EVERY report's Word export) ───
// The intermediate-representation block model, the layout-validation and
// correction pass, and the docx materialiser — one place, used by the
// Hardness and ECT Word generators alike, so every module ships the same
// professional document quality: fixed table layouts, uniform single-line
// borders (no doubled adjacent borders), vertically centred cells,
// aspect-preserving inline images, exact row heights and validated page
// furniture. All geometry constants come from the shared layout definition.
import {
  AlignmentType,
  BorderStyle,
  ImageRun,
  LineRuleType,
  Paragraph,
  ShadingType,
  Table,
  TableCell,
  TableLayoutType,
  TableRow,
  TextRun,
  VerticalAlign,
  VerticalMergeType,
  WidthType,
} from "docx";
import { PAGE, HEADER, FONTS, HEADING, TABLE, CERTS, PHOTO_GRID, fitBox, ptToTwip, ptToPx, DOCX } from "@/lib/hardness-layout";

''' + body

open(KIT, "w", encoding="utf8").write(kit)

# ── hardness word file: drop the moved section, import from the kit ──
new_hard = s[:start] + '''// The SHARED docx toolkit — IR block model, validation/correction pass and
// the docx materialiser live in word/docx-kit.ts (used by every report's
// Word generator), together with the shared layout definition.
import {
  type Block,
  type ParBlock,
  type ImageBlock,
  type CellSpec,
  type RowSpec,
  type TableBlock,
  type RunSpec,
  type DocImage,
  type Align,
  validateAndCorrectBlocks,
  materialise,
  mkRun,
  textWidthPt,
  wrapLinesPt,
  imageFormat,
  par,
  pageBreak,
  spacer,
  keepWhole,
  textParCell,
  sectionHeading,
  FONT_FAMILY,
  NO_BORDER,
  noBorders,
} from "@/lib/word/docx-kit";
import {
  PAGE,
  HEADER,
  REPORT_TITLE,
  FONTS,
  HEADING,
  TABLE,
  COLUMNS,
  PHOTO_GRID,
  CERTS,
  twoColLabelWidth,
  matrixWidths,
  photoGridGeometry,
  certSlotH,
  certImageAreaH,
  fitBox,
  ptToTwip,
  ptToPx,
  DOCX,
} from "@/lib/hardness-layout";

''' + s[end:]

open(HARD, "w", encoding="utf8").write(new_hard)
print("docx-kit extracted; hardness refactored")
