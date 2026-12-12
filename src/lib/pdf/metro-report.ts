// ─── Metro report PDF generation ───
// Four independent generators reproducing the four official Metro
// reference documents (portrait A4):
//   METRO_MPT   — Magnetic Particle Inspection Report
//   METRO_DPT   — Dye Penetrant Inspection Report
//   METRO_UT    — Ultrasonic Test Report
//   METRO_WPQT  — Welding Performance Qualification Test certificate
//
// Common rules (client requirement):
//   • Only the Arun Tech (service) logo — no client logo, no empty
//     client-logo box, on every Metro report. Piping/Vessel/Tank PDFs
//     keep their own header behaviour (untouched in pipeline-report.ts).
//   • Bordered-grid layout mirroring the reference sheets, with vertical
//     merges where the references merge cells.
//   • Inspection Photographs gallery: 2×3 grid per page, aspect ratio
//     preserved (drawPhotoCell fits, never stretches), unlimited photos,
//     automatic additional pages.
//   • The WPQT certificate photograph box holds exactly one photo.
import PDFDocument from "pdfkit";
import type PDFKit from "pdfkit";
import { join } from "path";
import { existsSync, readFileSync } from "fs";
import { db } from "@/lib/db";
import { readHiddenResultCols } from "@/lib/metro-result-columns";
import { readUtCustomColumns, withMetroHeaderValues } from "@/lib/metro-form";
import {
  FONT_REGULAR,
  FONT_BOLD,
  MARGIN,
  findServiceLogo,
  loadEmbeddableImage,
  drawPhotoCell,
} from "./pipeline-report";
import {
  DPT_SURFACE_CONDITION_KEYS,
  DPT_STAGE_KEYS,
  WPQT_WELD_DETAIL_ROWS,
  type MetroMptRow,
  type MetroDptRow,
  type MetroUtRow,
} from "@/lib/metro-form";
import { WORKSPACE_ROOT } from "@/lib/workspace-root";

type Doc = PDFKit.PDFDocument;

const PAGE_W = 595.28; // A4 portrait
const PAGE_H = 841.89;
const M = 30; // page margin
// Light-blue header fill for ALL table header rows — the same shade used
// by the piping/vessel/tank PDF generator (TABLE_HEADER_BG there) and by
// the reference screenshot, so every report type shares one table style.
const TABLE_HEADER_BG = "#f1f4f9";
const CONTENT_W = PAGE_W - 2 * M;

// The former decorative footer-band image (report-footer-band.png — a
// screenshot that had been saved as the band asset and embedded at the
// bottom of every page of every report) was removed in full: reports now
// end cleanly above the page number. Metro content (tables, approvals
// band, photo galleries) keeps the exact bottom limit it always had, so
// no layout changes.
const METRO_CONTENT_BOTTOM = PAGE_H - 62;

const COMPANY_NAME = "ARUNTECH INDUSTRIAL SERVICES PRIVATE LIMITED";
const COMPANY_ADDRESS = "No.249, 2nd Main Road, East Avenue, Korattur, Chennai - 600080";

// ─── Small drawing helpers ────────────────────────────────────────────

function registerFonts(doc: Doc) {
  const dir = `${WORKSPACE_ROOT}/node_modules/geist/dist/fonts/geist-sans`;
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
}

function setFont(doc: Doc, bold: boolean, size: number) {
  doc.font(bold ? FONT_BOLD : FONT_REGULAR).fontSize(size);
}

/** Measure the wrapped height of text inside a cell width. */
function textH(doc: Doc, text: string, w: number, size: number, bold: boolean): number {
  setFont(doc, bold, size);
  if (!text) return size * 1.25;
  return doc.heightOfString(text, { width: w });
}

interface CellOpts {
  bold?: boolean;
  size?: number;
  align?: "left" | "center";
  fill?: string;
  valign?: "top" | "center";
}

/** Draw one bordered cell with wrapped text (vertically centered by default). */
function cell(doc: Doc, x: number, y: number, w: number, h: number, text: string, opts: CellOpts = {}) {
  const size = opts.size ?? 10;
  const bold = opts.bold ?? false;
  const align = opts.align ?? "center";
  if (opts.fill) doc.save().rect(x, y, w, h).fill(opts.fill).restore();
  doc.rect(x, y, w, h).stroke("#555");
  setFont(doc, bold, size);
  doc.fillColor("#000");
  const th = textH(doc, text, w - 6, size, bold);
  const ty = opts.valign === "top" ? y + 3 : y + Math.max(2, (h - th) / 2);
  doc.text(text || "", x + 3, ty, { width: w - 6, align, lineBreak: true });
}

/** Height a cell needs for its text (plus borders/padding). */
function cellH(doc: Doc, text: string, w: number, opts: CellOpts = {}): number {
  const size = opts.size ?? 10;
  return Math.max(20, textH(doc, text, w - 6, size, opts.bold ?? false) + 6);
}

/** Draw the service logo fitted inside its header cell (the enclosing
 *  border is drawn by headerBlock, connected to the adjacent cells). */
function logoBox(doc: Doc, x: number, y: number, w: number, h: number) {
  // The logo image is fit with real clearance on every side (12pt
  // vertically, 8pt horizontally) so the cell border drawn around the
  // box can never touch or cross the wordmark.
  const logoPath = findServiceLogo();
  if (logoPath) {
    try {
      doc.image(logoPath, x + 4, y + 6, { fit: [w - 8, h - 12], align: "center", valign: "center" });
      return;
    } catch { /* fall through to text */ }
  }
  setFont(doc, true, 9);
  doc.text("ARUNTECH", x + 3, y + h / 2 - 6, { width: w - 6, align: "center" });
}

/**
 * Reference-style header block: logo cell on the left spanning the
 * company-name and address rows, then a full-width heading row.
 * Returns the y position after the header.
 */
function headerBlock(doc: Doc, y: number, heading: string, withAddress: boolean, logoW = 92): number {
  const nameH = 22;
  const addrH = withAddress ? 20 : 0;
  const headH = 20;
  // With the address (MPT / UT): the logo cell spans the name + address
  // rows and the heading row runs full-width BELOW the logo, exactly like
  // the reference sheet. Without the address (DPT / WPQT): the logo cell
  // spans the name + heading rows and both text rows sit beside it. In
  // both variants no row border is drawn through the logo cell.
  const logoH = withAddress ? nameH + addrH : nameH + headH;
  logoBox(doc, M, y, logoW, logoH);
  // Complete the logo cell's own border: the adjacent name/heading cells
  // already draw their left borders at x = M + logoW, which serve as the
  // logo box's right edge. Draw the missing top, left and (when the
  // heading sits beside the logo) bottom edges with the same stroke so
  // the logo is enclosed by one connected rectangle — no doubled lines
  // where an adjacent cell border already covers the shared edge.
  doc.moveTo(M + logoW, y).lineTo(M, y).lineTo(M, y + logoH).stroke("#555");
  if (!withAddress) {
    doc.moveTo(M, y + logoH).lineTo(M + logoW, y + logoH).stroke("#555");
  }
  cell(doc, M + logoW, y, CONTENT_W - logoW, nameH, COMPANY_NAME, { bold: true, size: 11 });
  if (withAddress) {
    cell(doc, M + logoW, y + nameH, CONTENT_W - logoW, addrH, COMPANY_ADDRESS, { size: 8 });
    cell(doc, M, y + nameH + addrH, CONTENT_W, headH, heading, { bold: true, size: 10.5 });
  } else {
    cell(doc, M + logoW, y + nameH, CONTENT_W - logoW, headH, heading, { bold: true, size: 10.5 });
  }
  // With the address the heading row runs full-width below the logo, so the
  // block is logo rows + heading row; without it the heading sits beside the
  // logo and logoH already covers both rows.
  return withAddress ? y + nameH + addrH + headH : y + logoH;
}

// ─── Data table with vertical merges ──────────────────────────────────

export interface MetroTableCol {
  key: string;
  label: string;
  w: number;
  /** Merge vertically across consecutive rows with the same value. */
  merge?: boolean;
  align?: "left" | "center";
}

interface TableRow {
  [key: string]: string | number | undefined;
}

/**
 * Draw the results table: bordered header row, data rows with per-row
 * heights from wrapped content, and vertical merges for `merge` columns
 * when consecutive rows share an identical value (as in the reference
 * documents). Breaks to a new page when a row doesn't fit, repeating
 * the header. Returns end y.
 */
function dataTable(
  doc: Doc,
  y: number,
  cols: MetroTableCol[],
  rows: TableRow[],
  opts: { rowFontSize?: number; maxRowY?: number; onNewPage?: () => number; maxRowYFor?: (pageIdx: number) => number } = {},
): number {
  // Standardized content size (9pt — the Metro report standard): every
  // data table renders body and header cells at it.
  const size = opts.rowFontSize ?? 9;
  const maxRowY = opts.maxRowY ?? METRO_CONTENT_BOTTOM;
  // Per-page bottom limit: lets a caller vary the limit per page (e.g. the
  // landscape UT results table uses the landscape page height). Pages the
  // hook doesn't cover fall back to the uniform maxRowY.
  let pageIdx = 0;
  const pageMax = () => (opts.maxRowYFor ? opts.maxRowYFor(pageIdx) : maxRowY);
  const headerH = Math.max(...cols.map((c) => cellH(doc, c.label, c.w, { bold: true, size: 9 })), 18);

  const drawHeader = (atY: number) => {
    let x = M;
    for (const c of cols) {
      cell(doc, x, atY, c.w, headerH, c.label, { bold: true, size: 9, fill: TABLE_HEADER_BG });
      x += c.w;
    }
  };

  let pageTop = 0;
  if (y + headerH + 22 > pageMax()) {
    if (opts.onNewPage) pageTop = opts.onNewPage();
  } else {
    pageTop = y;
  }
  drawHeader(pageTop);
  let cursor = pageTop + headerH;

  // Precompute row heights + merge spans.
  const heights = rows.map((r) => {
    let h = 16;
    for (const c of cols) {
      const v = String(r[c.key] ?? "");
      h = Math.max(h, cellH(doc, v, c.w, { size, align: c.align }));
    }
    return h;
  });
  const mergeKey = (r: TableRow, c: MetroTableCol) => (c.merge ? String(r[c.key] ?? "") : "");

  let i = 0;
  while (i < rows.length) {
    // Height of the merge block starting at i (merge columns share the
    // tallest run of identical values; simpler rule: extend the block
    // while every mergeable column either keeps its value or the block
    // keeps the FIRST row's values — the references merge whole groups).
    let span = 1;
    let blockH = heights[i];
    while (i + span < rows.length) {
      const nextH = blockH + heights[i + span];
      if (cursor + nextH > pageMax()) break;
      let mergeable = true;
      for (const c of cols) {
        if (!c.merge) continue;
        if (mergeKey(rows[i + span], c) !== "" && mergeKey(rows[i + span], c) !== mergeKey(rows[i], c)) {
          // different explicit value → stop merging this column's block
          mergeable = false;
        }
      }
      if (!mergeable) break;
      blockH = nextH;
      span += 1;
    }
    if (cursor + blockH > pageMax() && opts.onNewPage) {
      pageTop = opts.onNewPage();
      pageIdx += 1;
      drawHeader(pageTop);
      cursor = pageTop + headerH;
      continue; // recompute the block on the fresh page
    }
    // Draw data cells row by row; mergeable columns only draw once per block.
    let rowY = cursor;
    const drawnMerge: Record<string, boolean> = {};
    for (let r = 0; r < span; r++) {
      const row = rows[i + r];
      let x = M;
      for (const c of cols) {
        if (c.merge && r > 0) { x += c.w; continue; }
        const v = String(row[c.key] ?? "");
        const h = c.merge ? blockH : heights[i + r];
        if (c.merge && drawnMerge[c.key]) { x += c.w; continue; }
        if (c.merge) {
          // Skip drawing if a later row in the block has a different
          // explicit value for this column (cell split) — draw per-row then.
          let uniform = true;
          for (let k = 0; k < span; k++) {
            const kv = mergeKey(rows[i + k], c);
            if (kv !== "" && kv !== mergeKey(row, c)) { uniform = false; break; }
          }
          if (!uniform) {
            // Draw this column per-row within the block (no merge).
            for (let k = 0; k < span; k++) {
              const vv = String(rows[i + k][c.key] ?? "");
              cell(doc, x, rowY, c.w, heights[i + k], vv, { size, align: c.align ?? "center" });
            }
            drawnMerge[c.key] = true;
            x += c.w;
            continue;
          }
          cell(doc, x, rowY, c.w, h, v, { size, align: c.align ?? "center", valign: "center" });
          drawnMerge[c.key] = true;
        } else {
          cell(doc, x, rowY, c.w, h, v, { size, align: c.align ?? "center" });
        }
        x += c.w;
      }
      rowY += heights[i + r];
    }
    cursor += blockH;
    i += span;
  }
  return cursor;
}

/**
 * Full-width labelled info row — used for the free-text
 * "Location" field on all four Metro reports.
 * Never breaks the reference layout (drawn as its own bordered row).
 */
function infoRowStrip(doc: Doc, y: number, label: string, value: string, labelW = 150, bottomLimit?: number): number {
  const h = Math.max(18, cellH(doc, value, CONTENT_W - labelW - 6, { size: 9 }));
  const maxRowY = bottomLimit ?? METRO_CONTENT_BOTTOM;
  if (y + h > maxRowY) {
    doc.addPage();
    y = M;
  }
  cell(doc, M, y, labelW, h, label, { bold: true, size: 9 });
  cell(doc, M + labelW, y, CONTENT_W - labelW, h, value, { size: 9, align: "left" });
  return y + h;
}

/** Full-width bordered strip (conclusion note / notice row). */
function noteStrip(doc: Doc, y: number, text: string, size = 9, bold = false, bottomLimit?: number): number {
  const h = cellH(doc, text, CONTENT_W - 6, { size, bold });
  // Long conclusions wrap (cellH grows with the text) — but a strip that
  // no longer fits the page must break instead of crossing the content
  // bottom.
  const maxRowY = bottomLimit ?? METRO_CONTENT_BOTTOM;
  if (y + h > maxRowY) {
    doc.addPage();
    y = M;
  }
  cell(doc, M, y, CONTENT_W, h, text, { size, bold, align: "left", valign: "center" });
  return y + h;
}

// ─── Photographs gallery (2×3 per page, aspect preserved) ─────────────

interface PhotoLike {
  id: string;
  fileName: string;
  filePath: string;
  caption: string | null;
  mimeType: string;
}

async function photoGallery(doc: Doc, y: number, photos: PhotoLike[], heading: string, onNewPage: () => void): Promise<number> {
  if (!photos.length) return y;
  const GRID_COLS = 2;
  const GRID_ROWS = 3;
  const gapX = 10;
  const gapY = 10;
  const captionH = 16;
  const headingH = 18;
  const maxRowY = METRO_CONTENT_BOTTOM;
  const gridAvailH = maxRowY - M - headingH - 8;
  const rowH = Math.floor((gridAvailH - (GRID_ROWS - 1) * gapY) / GRID_ROWS);
  const cellW = Math.floor((CONTENT_W - (GRID_COLS - 1) * gapX) / GRID_COLS);
  const photoBoxH = rowH - captionH;

  const bufs: Array<Buffer | null> = [];
  for (const ph of photos) bufs.push(await loadEmbeddableImage(ph.filePath));

  let idx = 0;
  let first = true;
  while (idx < photos.length) {
    if (first) {
      first = false;
      // Use the remaining space on the current page instead of forcing a
      // fresh page: place as many FULL rows of two photographs as fit
      // below the heading, at the same cell size as a dedicated gallery
      // page (clear and properly sized). If not even one row fits, the
      // gallery starts on a fresh page.
      y += 8;
      const rowsFit = Math.floor((maxRowY - y - headingH + gapY) / (rowH + gapY));
      if (rowsFit < 1) {
        onNewPage();
        y = M; // the new page starts at the top margin
      }
      setFont(doc, true, 9);
      doc.fillColor("#000");
      doc.text(heading, M, y);
      y += headingH;
    } else {
      onNewPage();
      y = M;
      setFont(doc, true, 9);
      doc.fillColor("#000");
      doc.text(`${heading} (cont.)`, M, y);
      y += headingH;
    }
    // Capacity of THIS page from the current y — never more than the
    // 3-row grid, never fewer than one row of two photographs.
    const rowsHere = Math.min(GRID_ROWS, Math.floor((maxRowY - y + gapY) / (rowH + gapY)));
    const capacity = Math.max(GRID_COLS, rowsHere * GRID_COLS);
    const group = photos.slice(idx, idx + capacity);
    for (let g = 0; g < group.length; g++) {
      const col = g % GRID_COLS;
      const row = Math.floor(g / GRID_COLS);
      const px = M + col * (cellW + gapX);
      const py = y + row * (rowH + gapY);
      // Every Metro gallery photo is a numbered figure: "Figure N" label
      // (separate element) plus the user caption in Title Case — never a
      // filename. Numbering starts at Figure 1 and runs sequentially.
      drawPhotoCell(doc, group[g] as never, px, py, cellW, photoBoxH, FONT_REGULAR, bufs[idx + g],
        { figureNo: idx + g + 1, hideFilenameFallback: true, captionStripH: captionH, captionFontSize: 9 });
    }
    // Advance only by the rows actually drawn — reserving the full 3-row
    // grid for a partly filled page left a phantom gap that pushed
    // following content (the Approvals block) onto an extra page.
    const rowsUsed = Math.ceil(group.length / GRID_COLS);
    y += rowsUsed * rowH + (rowsUsed - 1) * gapY + 8;
    idx += group.length;
  }
  return y;
}

// ─── Value helpers ────────────────────────────────────────────────────

type Rec = Record<string, unknown>;
/** Read a field from the form state — supports dotted paths ("signOff.inspectedName"). */
const S = (state: Rec, key: string): string => {
  let v: unknown = state;
  for (const part of key.split(".")) {
    if (v === null || v === undefined || typeof v !== "object") {
      v = undefined;
      break;
    }
    v = (v as Rec)[part];
  }
  if (v === undefined || v === null) return "";
  return String(v);
};
const Other = (state: Rec, key: string, otherKey: string): string => {
  const v = S(state, key);
  if (v === "Other" || v === "other") return S(state, otherKey) || "Other";
  return v;
};

function fmtDate(v: string | Date | null | undefined): string {
  if (!v) return "";
  const d = typeof v === "string" ? new Date(v) : v;
  if (isNaN(d.getTime())) return typeof v === "string" ? v : "";
  const dd = String(d.getDate()).padStart(2, "0");
  const mm = String(d.getMonth() + 1).padStart(2, "0");
  return `${dd}.${mm}.${d.getFullYear()}`;
}

// ─── MPT generator ────────────────────────────────────────────────────

function mptColumns(): MetroTableCol[] {
  // 12pt-safe widths: "Meter (m)" 44 and "Remarks" 51.6 (plus cell padding)
  // all fit on one line; Description gives up the difference to the wider
  // "Number of Joints" heading (was "Joint") and wraps at word boundaries.
  return [
    { key: "sl", label: "Sl.No", w: 38 },
    { key: "strutId", label: "Strut Id", w: 58 },
    { key: "partNo", label: "Part No", w: 52 },
    { key: "description", label: "Description", w: 62, align: "left" },
    { key: "type", label: "Type", w: 58, merge: true },
    { key: "moc", label: "MOC", w: 44, merge: true },
    // "Number of Joints" is 90.7pt at the 9pt header font — wider than any
    // feasible column — so it wraps to a centred "Number of / Joints" band
    // (58 keeps "Number of" on one line), like the pipeline "No. of\nJoints".
    { key: "joint", label: "Number of Joints", w: 58, merge: true },
    { key: "meter", label: "Meter (m)", w: 44, merge: true },
    { key: "result", label: "Result", w: 61, merge: true },
    { key: "remarks", label: "Remarks", w: 60, merge: true },
  ];
}

async function generateMpt(doc: Doc, report: Rec, state: Rec, photos: PhotoLike[], clientName: string) {
  let y = headerBlock(doc, M, "MAGNETIC PARTICLE INSPECTION REPORT", false);
  const infoSize = 9;

  // Row 1: CLIENT (2-line block) | YOKE TYPE (spans 2 rows)
  const clientL1 = S(state, "clientLine1") || String(report.clientName ?? "");
  const clientL2 = S(state, "clientLine2");
  const clientH = cellH(doc, clientL1, 200, { size: infoSize }) + (clientL2 ? cellH(doc, clientL2, 200, { size: infoSize }) : 0);
  const yokeVal = Other(state, "yokeType", "yokeTypeOther");
  const row1H = Math.max(clientH + (clientL2 ? 0 : 0), cellH(doc, yokeVal, 150, { size: infoSize }), 30);
  cell(doc, M, y, 70, row1H, "CLIENT", { bold: true, size: infoSize, fill: TABLE_HEADER_BG });
  const clientCellH = clientL2 ? clientH : row1H;
  if (clientL2) {
    cell(doc, M + 70, y, 200, cellH(doc, clientL1, 194, { size: infoSize }), clientL1, { size: infoSize });
    cell(doc, M + 70, y + cellH(doc, clientL1, 194, { size: infoSize }), 200, row1H - cellH(doc, clientL1, 194, { size: infoSize }), clientL2, { size: infoSize, bold: true });
  } else {
    cell(doc, M + 70, y, 200, row1H, clientL1, { size: infoSize });
  }
  cell(doc, M + 270, y, 100, row1H, "YOKE\nTYPE", { bold: true, size: infoSize, fill: TABLE_HEADER_BG });
  cell(doc, M + 370, y, CONTENT_W - 370, row1H, yokeVal, { size: infoSize, bold: true });
  y += row1H;

  // Rows 2-6 share one 12pt-safe column grid: label 86 (fits
  // "Demagnetize" / "Description" on one line), value 110, label 86,
  // value 96, label 86, value = the rest.
  // Row 2: Type of Instrument | Magnetic Medium | Report No.
  const r2 = Math.max(
    cellH(doc, S(state, "typeOfInstrument"), 110, { size: infoSize }),
    cellH(doc, Other(state, "magneticMedium", "magneticMediumOther"), 96, { size: infoSize }),
    cellH(doc, S(state, "reportNo"), CONTENT_W - 464, { size: infoSize }),
    cellH(doc, "Type of Instrument", 86, { bold: true, size: infoSize }),
    cellH(doc, "Magnetic Medium", 86, { bold: true, size: infoSize }),
    cellH(doc, "Report No.", 86, { bold: true, size: infoSize }),
    24,
  );
  cell(doc, M, y, 86, r2, "Type of Instrument", { bold: true, size: infoSize, fill: TABLE_HEADER_BG });
  cell(doc, M + 86, y, 110, r2, S(state, "typeOfInstrument"), { size: infoSize });
  cell(doc, M + 196, y, 86, r2, "Magnetic Medium", { bold: true, size: infoSize, fill: TABLE_HEADER_BG });
  cell(doc, M + 282, y, 96, r2, Other(state, "magneticMedium", "magneticMediumOther"), { size: infoSize });
  cell(doc, M + 378, y, 86, r2, "Report No.", { bold: true, size: infoSize, fill: TABLE_HEADER_BG });
  cell(doc, M + 464, y, CONTENT_W - 464, r2, S(state, "reportNo"), { size: infoSize, align: "left" });
  y += r2;

  // Row 3: Instrument Sl.No | Contrast Medium | Inspection Date
  const r3 = Math.max(
    22,
    cellH(doc, "Instrument Sl.No", 86, { bold: true, size: infoSize }),
    cellH(doc, "Contrast Medium", 86, { bold: true, size: infoSize }),
    cellH(doc, "Inspection Date", 86, { bold: true, size: infoSize }),
    cellH(doc, S(state, "instrumentSlNo"), 110, { size: infoSize }),
    cellH(doc, Other(state, "contrastMedium", "contrastMediumOther"), 96, { size: infoSize }),
  );
  cell(doc, M, y, 86, r3, "Instrument Sl.No", { bold: true, size: infoSize, fill: TABLE_HEADER_BG });
  cell(doc, M + 86, y, 110, r3, S(state, "instrumentSlNo"), { size: infoSize });
  cell(doc, M + 196, y, 86, r3, "Contrast Medium", { bold: true, size: infoSize, fill: TABLE_HEADER_BG });
  cell(doc, M + 282, y, 96, r3, Other(state, "contrastMedium", "contrastMediumOther"), { size: infoSize });
  cell(doc, M + 378, y, 86, r3, "Inspection Date", { bold: true, size: infoSize, fill: TABLE_HEADER_BG });
  cell(doc, M + 464, y, CONTENT_W - 464, r3, fmtDate(S(state, "inspectionDate")), { size: infoSize });
  y += r3;

  // Row 4: Developer Make / Batch | Pole Spacing | Page No.
  const r4 = Math.max(
    22,
    cellH(doc, "Developer Make /\nBatch No", 86, { bold: true, size: infoSize }),
    cellH(doc, "Pole Spacing", 86, { bold: true, size: infoSize }),
    cellH(doc, "Page No.", 86, { bold: true, size: infoSize }),
    cellH(doc, S(state, "developerMakeBatch"), 110, { size: infoSize }),
    cellH(doc, Other(state, "poleSpacing", "poleSpacingOther"), 96, { size: infoSize }),
    cellH(doc, S(state, "pageNo"), CONTENT_W - 464, { size: infoSize }),
  );
  cell(doc, M, y, 86, r4, "Developer Make /\nBatch No", { bold: true, size: infoSize, fill: TABLE_HEADER_BG });
  cell(doc, M + 86, y, 110, r4, S(state, "developerMakeBatch"), { size: infoSize });
  cell(doc, M + 196, y, 86, r4, "Pole Spacing", { bold: true, size: infoSize, fill: TABLE_HEADER_BG });
  cell(doc, M + 282, y, 96, r4, Other(state, "poleSpacing", "poleSpacingOther"), { size: infoSize });
  cell(doc, M + 378, y, 86, r4, "Page No.", { bold: true, size: infoSize, fill: TABLE_HEADER_BG });
  cell(doc, M + 464, y, CONTENT_W - 464, r4, S(state, "pageNo"), { size: infoSize });
  y += r4;

  // Row 5: Type of Current | Surface Condition | Item Description
  const curVal = Other(state, "typeOfCurrent", "typeOfCurrentOther");
  const surfVal = Other(state, "surfaceCondition", "surfaceConditionOther");
  const itemDesc = S(state, "itemDescription");
  const r5 = Math.max(
    30,
    cellH(doc, itemDesc, CONTENT_W - 464 - 6, { size: infoSize }),
    cellH(doc, "Type of Current", 86, { bold: true, size: infoSize }),
    cellH(doc, "Surface Condition", 86, { bold: true, size: infoSize }),
    cellH(doc, "Item\nDescription", 86, { bold: true, size: infoSize }),
  );
  cell(doc, M, y, 86, r5, "Type of Current", { bold: true, size: infoSize, fill: TABLE_HEADER_BG });
  cell(doc, M + 86, y, 110, r5, curVal, { size: infoSize });
  cell(doc, M + 196, y, 86, r5, "Surface Condition", { bold: true, size: infoSize, fill: TABLE_HEADER_BG });
  cell(doc, M + 282, y, 96, r5, surfVal, { size: infoSize });
  cell(doc, M + 378, y, 86, r5, "Item\nDescription", { bold: true, size: infoSize, fill: TABLE_HEADER_BG });
  cell(doc, M + 464, y, CONTENT_W - 464, r5, itemDesc, { size: infoSize, align: "left" });
  y += r5;

  // Row 6: Demagnetize | Surface Temperature | Test Procedure
  const tempVal = Other(state, "surfaceTemperature", "surfaceTemperatureOther");
  const procVal = S(state, "testProcedure");
  const r6 = Math.max(
    30,
    cellH(doc, procVal, CONTENT_W - 464 - 6, { size: infoSize }),
    cellH(doc, "Demagnetize", 86, { bold: true, size: infoSize }),
    cellH(doc, "Surface Temperature", 86, { bold: true, size: infoSize }),
    cellH(doc, "Test Procedure", 86, { bold: true, size: infoSize }),
  );
  cell(doc, M, y, 86, r6, "Demagnetize", { bold: true, size: infoSize, fill: TABLE_HEADER_BG });
  cell(doc, M + 86, y, 110, r6, S(state, "demagnetize"), { size: infoSize });
  cell(doc, M + 196, y, 86, r6, "Surface Temperature", { bold: true, size: infoSize, fill: TABLE_HEADER_BG });
  cell(doc, M + 282, y, 96, r6, tempVal, { size: infoSize });
  cell(doc, M + 378, y, 86, r6, "Test Procedure", { bold: true, size: infoSize, fill: TABLE_HEADER_BG });
  cell(doc, M + 464, y, CONTENT_W - 464, r6, procVal, { size: infoSize, align: "left" });
  y += r6;

  // Record-level location typed at creation (legacy rows fall back to the plant name)
  const recLocation = String(report.location ?? "").trim() || String((report.plant as Rec | undefined)?.name ?? "").trim();
  y = infoRowStrip(doc, y + 2, "Location", recLocation, 150);

  // Results table
  const rows = (Array.isArray(state.rows) ? state.rows : []) as Rec[];
  const tableRows: TableRow[] = rows.map((r, idx) => ({
    sl: String(idx + 1),
    strutId: String(r.strutId ?? ""),
    partNo: String(r.partNo ?? ""),
    description: String(r.description ?? ""),
    type: String(r.type ?? ""),
    moc: String(r.moc ?? ""),
    joint: String(r.joint ?? ""),
    // Units live in the "Meter (m)" heading — strip any unit the user typed
    // so it is never printed twice (same treatment as the UT Total Meter).
    meter: stripLengthUnit(String(r.meter ?? "")),
    result: String(r.result ?? ""),
    remarks: String(r.remarks ?? ""),
  }));
  // Hidden removable columns (formState.hiddenResultColumns): the same list
  // hides columns in the form editor, the preview and here. Row data is
  // untouched — only the rendered columns change. Remaining widths are
  // scaled so the table still fills the full original width.
  const hiddenCols = readHiddenResultCols(state);
  const allCols = mptColumns();
  const mptCols = allCols.filter((c) => !hiddenCols.includes(c.key));
  const wScale = allCols.length !== mptCols.length
    ? allCols.reduce((s, c) => s + c.w, 0) / mptCols.reduce((s, c) => s + c.w, 0)
    : 1;
  for (const c of mptCols) c.w = c.w * wScale;
  y = dataTable(doc, y, mptCols, tableRows, {
    onNewPage: () => {
      doc.addPage();
      return M;
    },
  });

  // Conclusion strip
  y = noteStrip(doc, y + 2, S(state, "conclusion") || "During Magnetic Particle Inspection of above items, no significant defect was noticed.", 9, false);

  // Inspection Photographs — the gallery uses the remaining space below
  // the final report table (rows of two where they fit, fresh page when
  // not) and continues at 2×3 per page ("(cont.)" headings), photos in
  // upload order.
  if (photos.length) {
    y = await photoGallery(doc, y, photos, "Inspection Photographs", () => doc.addPage());
  }

  // Approvals — the FINAL section of the report, after the photographs.
  // The block is one unbroken band pinned to the bottom of the final page:
  // when the remaining page space cannot hold it, it moves whole to a
  // fresh page and pins to the bottom there (never split, never repeated).
  drawApprovalsFooter(doc, y + 6, {
    inspectedOrg: "Arun Tech Industrial Services Pvt Ltd",
    approvedOrg: clientName,
    inspectedName: S(state, "signOff.inspectedName"),
    approvedName: S(state, "signOff.approvedName"),
    inspectedDate: fmtDateHuman(S(state, "signOff.inspectedDate")),
    approvedDate: fmtDateHuman(S(state, "signOff.approvedDate")),
  });
}

// ─── Approvals block (all four Metro reports) ─────────────────────────
// Reference layout: a bordered three-column table — a label column
// (Approvals / Organization / Name / Signature / Date) plus the
// "Inspected & Reviewed By" and "Approved By" approval columns, with a
// tall Signature row. It is the FINAL section of the report, drawn after
// the photographs; when the remaining page space cannot hold the whole
// block, it moves to a fresh page as one unbroken band (never split,
// never repeated).

/** Penetrant/Developing Time display: users enter just the number; the
 *  unit is added here. Legacy values that already carry a unit pass through
 *  unchanged; empty stays empty. */
function fmtMinutes(v: string): string {
  const t = (v ?? "").trim();
  if (!t) return "";
  if (/^\d+(\.\d+)?$/.test(t)) return `${t} MIN`;
  return t;
}

function fmtDateHuman(v: string): string {
  if (!v) return "";
  const d = new Date(v);
  if (isNaN(d.getTime())) return v;
  return `${String(d.getDate()).padStart(2, "0")}-` +
    `${d.toLocaleString("en-GB", { month: "short" })}-${d.getFullYear()}`;
}

/** Strip a trailing length-unit token ("mm" / "m") from each comma-
 *  separated segment of a user-entered measurement so the unit is never
 *  duplicated next to the column heading ("Thickness (mm)" /
 *  "Total Meter (m)"). Plain numbers and blank values pass through. */
function stripLengthUnit(v: string): string {
  return v
    .split(",")
    .map((s) => s.trim().replace(/\s*(mm|m)\s*$/i, "").trim())
    .filter(Boolean)
    .join(", ");
}

function drawApprovalsFooter(
  doc: Doc,
  y: number,
  o: {
    inspectedOrg: string;
    approvedOrg: string;
    inspectedName: string;
    approvedName: string;
    inspectedDate: string;
    approvedDate: string;
  },
): number {
  const size = 9;
  const headH = 20;
  const rowH = 22;
  const sigH = 40;
  const labelW = 95;
  const colW = (CONTENT_W - labelW) / 2;
  const maxRowY = METRO_CONTENT_BOTTOM;
  const totalH = APPROVALS_BLOCK_H;
  let yy = y;
  // Keep the block whole and pinned to the bottom of the final page:
  // when the space below the last photograph cannot hold it, it moves
  // whole to a fresh page and pins to the bottom there (never split,
  // never repeated).
  yy = Math.max(yy, maxRowY - totalH);
  if (yy + totalH > maxRowY) {
    doc.addPage();
    yy = maxRowY - totalH;
  }
  cell(doc, M, yy, labelW, headH, "Approvals", { bold: true, size, fill: TABLE_HEADER_BG });
  cell(doc, M + labelW, yy, colW, headH, "Inspected & Reviewed By", { bold: true, size, fill: TABLE_HEADER_BG });
  cell(doc, M + labelW + colW, yy, colW, headH, "Approved By", { bold: true, size, fill: TABLE_HEADER_BG });
  yy += headH;
  cell(doc, M, yy, labelW, rowH, "Organization", { bold: true, size });
  cell(doc, M + labelW, yy, colW, rowH, o.inspectedOrg, { size, align: "left" });
  cell(doc, M + labelW + colW, yy, colW, rowH, o.approvedOrg, { size, align: "left" });
  yy += rowH;
  cell(doc, M, yy, labelW, rowH, "Name", { bold: true, size });
  cell(doc, M + labelW, yy, colW, rowH, o.inspectedName, { size, align: "left" });
  cell(doc, M + labelW + colW, yy, colW, rowH, o.approvedName, { size, align: "left" });
  yy += rowH;
  cell(doc, M, yy, labelW, sigH, "Signature", { bold: true, size });
  cell(doc, M + labelW, yy, colW, sigH, "", { size });
  cell(doc, M + labelW + colW, yy, colW, sigH, "", { size });
  yy += sigH;
  cell(doc, M, yy, labelW, rowH, "Date", { bold: true, size });
  cell(doc, M + labelW, yy, colW, rowH, o.inspectedDate, { size });
  cell(doc, M + labelW + colW, yy, colW, rowH, o.approvedDate, { size });
  return yy + rowH;
}

/** Fixed height of the approvals block (heading + Organization + Name +
 *  Signature + Date) — used to keep the block whole on one page. */
const APPROVALS_BLOCK_H = 20 + 22 + 22 + 40 + 22; // 126pt (9pt text)

// ─── DPT generator ────────────────────────────────────────────────────

async function generateDpt(doc: Doc, report: Rec, state: Rec, photos: PhotoLike[], clientName: string) {
  let y = headerBlock(doc, M, "DYE PENETRANT INSPECTION REPORT", false);
  const infoSize = 9;
  const halfW = CONTENT_W / 2;

  // CLIENT | Report No.
  const clientL1 = S(state, "clientLine1") || clientName;
  const r1 = Math.max(cellH(doc, clientL1, halfW - 70 - 6, { size: infoSize }), 26);
  cell(doc, M, y, 70, r1, "CLIENT :", { bold: true, size: infoSize, fill: TABLE_HEADER_BG });
  cell(doc, M + 70, y, halfW - 70, r1, clientL1, { size: infoSize });
  cell(doc, M + halfW, y, 62, r1, "Report No.", { bold: true, size: infoSize, fill: TABLE_HEADER_BG });
  cell(doc, M + halfW + 62, y, halfW - 62, r1, S(state, "reportNo"), { size: infoSize, align: "left" });
  y += r1;

  // Sub Contract | Date
  const r2 = Math.max(20, cellH(doc, "Sub Contract:", 64, { bold: true, size: infoSize }));
  cell(doc, M, y, 70, r2, "Sub Contract:", { bold: true, size: infoSize, fill: TABLE_HEADER_BG });
  cell(doc, M + 70, y, halfW - 70, r2, S(state, "subContract"), { size: infoSize });
  cell(doc, M + halfW, y, 62, r2, "Date", { bold: true, size: infoSize, fill: TABLE_HEADER_BG });
  cell(doc, M + halfW + 62, y, halfW - 62, r2, fmtDate(S(state, "date")), { size: infoSize });
  y += r2;

  // Cleaner Make | Penetrant Time | Location
  const locVal = S(state, "location");
  const r3 = Math.max(30, cellH(doc, locVal, CONTENT_W - 408, { size: infoSize }));
  cell(doc, M, y, 70, r3, "Cleaner Make", { bold: true, size: infoSize, fill: TABLE_HEADER_BG });
  cell(doc, M + 70, y, 80, r3, S(state, "cleanerMake"), { size: infoSize });
  cell(doc, M + 150, y, 90, r3, "Penetrant Time", { bold: true, size: infoSize, fill: TABLE_HEADER_BG });
  cell(doc, M + 240, y, 90, r3, fmtMinutes(S(state, "penetrantTime")), { size: infoSize });
  cell(doc, M + 330, y, 72, r3, "Location", { bold: true, size: infoSize, fill: TABLE_HEADER_BG });
  cell(doc, M + 402, y, CONTENT_W - 402, r3, locVal, { size: infoSize, align: "left" });
  y += r3;

  // Penetrant Make | Developing Time | Date of Inspection
  const r4 = Math.max(
    22,
    cellH(doc, S(state, "dateOfInspection"), CONTENT_W - 408, { size: infoSize }),
    cellH(doc, "Date of Inspection", 72, { bold: true, size: infoSize }),
    cellH(doc, "Penetrant Make", 70, { bold: true, size: infoSize }),
    cellH(doc, "Developing Time", 90, { bold: true, size: infoSize }),
  );
  cell(doc, M, y, 70, r4, "Penetrant Make", { bold: true, size: infoSize, fill: TABLE_HEADER_BG });
  cell(doc, M + 70, y, 80, r4, S(state, "penetrantMake"), { size: infoSize });
  cell(doc, M + 150, y, 90, r4, "Developing Time", { bold: true, size: infoSize, fill: TABLE_HEADER_BG });
  cell(doc, M + 240, y, 90, r4, fmtMinutes(S(state, "developingTime")), { size: infoSize });
  cell(doc, M + 330, y, 72, r4, "Date of Inspection", { bold: true, size: infoSize, fill: TABLE_HEADER_BG });
  cell(doc, M + 402, y, CONTENT_W - 402, r4, fmtDate(S(state, "dateOfInspection")), { size: infoSize, align: "left" });
  y += r4;

  // Developer Make | — | Inspection Request No
  const r5 = Math.max(
    20,
    cellH(doc, "Developer Make", 70, { bold: true, size: infoSize }),
    cellH(doc, "Inspection Request No", 90, { bold: true, size: infoSize }),
  );
  cell(doc, M, y, 70, r5, "Developer Make", { bold: true, size: infoSize, fill: TABLE_HEADER_BG });
  cell(doc, M + 70, y, 80, r5, S(state, "developerMake"), { size: infoSize });
  cell(doc, M + 150, y, 90, r5, "", { size: infoSize });
  cell(doc, M + 240, y, 90, r5, "", { size: infoSize });
  cell(doc, M + 330, y, 90, r5, "Inspection Request No", { bold: true, size: infoSize, fill: TABLE_HEADER_BG });
  cell(doc, M + 420, y, CONTENT_W - 420, r5, S(state, "inspectionRequestNo"), { size: infoSize });
  y += r5;

  // Material selection row
  const matVal = Other(state, "material", "materialOther");
  const matLine = `Carbon Steel ${matVal === "Carbon Steel" ? "✓" : "/"}  /    Mild Steel ${matVal === "Mild Steel" ? "✓" : "/"}  /    Stainless Steel ${matVal === "Stainless Steel" ? "✓" : "/"}  /    OTHER ${matVal === "Carbon Steel" || matVal === "Mild Steel" || matVal === "Stainless Steel" ? "" : `( ${matVal} ) ✓`}`;
  const rMat = 20;
  cell(doc, M, y, 160, rMat, "Material:", { bold: true, size: infoSize, fill: TABLE_HEADER_BG });
  cell(doc, M + 160, y, CONTENT_W - 160, rMat, matLine, { size: infoSize, align: "left" });
  y += rMat;

  // Record-level location typed at creation (legacy rows fall back to the plant name)
  const recLocation = String(report.location ?? "").trim() || String((report.plant as Rec | undefined)?.name ?? "").trim();
  y = infoRowStrip(doc, y + 2, "Location", recLocation, 150);

  // SURFACE CONDITION grid (3 rows × 3 pairs) + right info column
  const sc = (state.surfaceCondition ?? {}) as Rec;
  const scVal = (k: string): string => String(sc[k] ?? "N/A");
  const condKeys = DPT_SURFACE_CONDITION_KEYS.filter((k) => k !== "Other");
  const rightRows: Array<[string, string]> = [
    ["Acceptance Standard", S(state, "acceptanceStandard")],
    ["Surface Temperature", S(state, "surfaceTemperature")],
    ["Weld Type/\nConfiguration", S(state, "weldTypeConfiguration")],
  ];
  const labelW = 100;
  // Right info column: 92 (label — fits "Configuration" at 12pt) +
  // 66 (value — fits "Fillet Weld" / "AWS.D 1.1" on one line) = 158. The
  // 3×3 condition grid gets the remaining width: key cells 62 (fits
  // "Machined") with the value cells sharing the rest. Row heights grow
  // with the wrapped 12pt text, so nothing can overlap.
  const rightLabelW = 92;
  const rightValW = 66;
  const gridW = CONTENT_W - labelW - rightLabelW - rightValW;
  const colW3 = gridW / 3;
  const keyW = 62;
  const scRowH = Math.max(22, ...rightRows.map(([l, v]) => Math.max(cellH(doc, l, rightLabelW, { size: infoSize }), cellH(doc, v, rightValW, { size: infoSize }))));
  const scTotalH = scRowH * 3;
  const gridAvailW = gridW;
  cell(doc, M, y, labelW, scTotalH, "SURFACE CONDITION", { bold: true, size: infoSize, fill: TABLE_HEADER_BG });
  for (let i = 0; i < 3; i++) {
    const gy = y + i * scRowH;
    for (let j = 0; j < 3; j++) {
      const key = condKeys[i * 3 + j];
      const gx = M + labelW + j * colW3;
      // Missing key → empty bordered cells so the grid never shows an
      // unbordered gap (reference layout keeps the full 3×3 lattice).
      cell(doc, gx, gy, keyW, scRowH, key ?? "", { size: infoSize });
      cell(doc, gx + keyW, gy, colW3 - keyW, scRowH, key ? scVal(key) : "", { size: infoSize });
    }
    const [rl, rv] = rightRows[i];
    cell(doc, M + labelW + gridW, gy, rightLabelW, scRowH, rl, { bold: true, size: infoSize });
    cell(doc, M + labelW + gridW + rightLabelW, gy, rightValW, scRowH, rv, { size: infoSize });
  }
  y += scTotalH;

  // STAGE OF EXAMINATION grid (3 rows × 2 pairs)
  const st = (state.stage ?? {}) as Rec;
  const stVal = (k: string): string => {
    const v = String(st[k] ?? "N/A");
    if (k === "Other") return S(state, "stageOther") || v;
    return v;
  };
  const stageRows: Array<[string, string, string, string]> = [
    [DPT_STAGE_KEYS[0], stVal(DPT_STAGE_KEYS[0]), DPT_STAGE_KEYS[2], stVal(DPT_STAGE_KEYS[2])],
    [DPT_STAGE_KEYS[1], stVal(DPT_STAGE_KEYS[1]), DPT_STAGE_KEYS[3], stVal(DPT_STAGE_KEYS[3])],
    [DPT_STAGE_KEYS[4], stVal(DPT_STAGE_KEYS[4]), "", ""],
  ];
  // Stage rows: label columns 82pt fit "Before PWHT" on one line at 12pt;
  // value columns share the rest. Row heights grow with wrapped text so
  // rows can never collide.
  const stLabelW = 82;
  const stValW = (CONTENT_W - 245) / 2 - stLabelW;
  const stRowHs = stageRows.map(([l1, v1, l2, v2]) =>
    Math.max(22,
      cellH(doc, l1, stLabelW, { size: infoSize }),
      cellH(doc, v1, stValW, { size: infoSize }),
      cellH(doc, l2 || "N/A", stLabelW, { size: infoSize }),
      cellH(doc, v2 || "N/A", stValW, { size: infoSize })));
  const stTotalH = stRowHs.reduce((s, h) => s + h, 0);
  cell(doc, M, y, 245, stTotalH, "STAGE OF EXAMINATION", { bold: true, size: infoSize, fill: TABLE_HEADER_BG });
  for (let i = 0; i < 3; i++) {
    const [l1, v1, l2, v2] = stageRows[i];
    const gy = y + stRowHs.slice(0, i).reduce((s, h) => s + h, 0);
    const stRowH = stRowHs[i];
    cell(doc, M + 245, gy, stLabelW, stRowH, l1, { size: infoSize });
    cell(doc, M + 245 + stLabelW, gy, stValW, stRowH, v1, { size: infoSize });
    cell(doc, M + 245 + stLabelW + stValW, gy, stLabelW, stRowH, l2, { size: infoSize });
    cell(doc, M + 245 + stLabelW * 2 + stValW, gy, stValW, stRowH, v2, { size: infoSize });
  }
  y += stTotalH;

  // EXAMINATION RESULTS heading
  const headH = 18;
  cell(doc, M, y, CONTENT_W, headH, "EXAMINATION RESULTS", { bold: true, size: 9 });
  y += headH;

  const cols: MetroTableCol[] = [
    { key: "sl", label: "Sl.No", w: 38 },
    { key: "walerLevel", label: "Waler Level", w: 78, merge: true },
    { key: "strutId", label: "Strut ID", w: 56 },
    { key: "qty", label: "Qty", w: 28 },
    { key: "description", label: "Description", w: 69, align: "left" },
    { key: "type", label: "Type", w: 52, merge: true },
    { key: "moc", label: "MOC", w: 38, merge: true },
    // Joint count immediately beside MOC — digits only, never a unit. The
    // 9pt header wraps to a centred "Number of / Joints" band (58 width).
    { key: "numberOfJoints", label: "Number of Joints", w: 58, merge: true },
    // Meter length beside the joint count — same column as the MPT table
    // ("Meter (m)" at 44); Remarks gives up the width so the table still
    // fills the original width (62 → 51.6, as in mptColumns()).
    { key: "meter", label: "Meter (m)", w: 44, merge: true },
    { key: "result", label: "Result", w: 56, merge: true },
    { key: "remarks", label: "Remarks", w: 51.6, merge: true },
  ];
  // Hidden removable columns — same list as the form editor and preview;
  // remaining widths scale so the table still fills the original width.
  {
    const hidden = readHiddenResultCols(state);
    if (hidden.length > 0) {
      const full = cols.reduce((s, c) => s + c.w, 0);
      const kept = cols.filter((c) => !hidden.includes(c.key));
      const scale = full / kept.reduce((s, c) => s + c.w, 0);
      for (const c of kept) c.w = c.w * scale;
      cols.length = 0;
      cols.push(...kept);
    }
  }
  const rows = (Array.isArray(state.rows) ? state.rows : []) as Rec[];
  const tableRows: TableRow[] = rows.map((r, idx) => ({
    sl: String(idx + 1),
    walerLevel: String(r.walerLevel ?? ""),
    strutId: String(r.strutId ?? ""),
    qty: String(r.qty ?? ""),
    description: String(r.description ?? ""),
    type: String(r.type ?? ""),
    moc: String(r.moc ?? ""),
    numberOfJoints: String(r.numberOfJoints ?? ""),
    meter: stripLengthUnit(String(r.meter ?? "")),
    result: String(r.result ?? ""),
    remarks: String(r.remarks ?? ""),
  }));
  y = dataTable(doc, y, cols, tableRows, {
    onNewPage: () => {
      doc.addPage();
      return M;
    },
  });

  // Conclusion / Remarks — user-typed in the form; the strip is omitted
  // when empty (no text is invented).
  const conclusion = S(state, "conclusion").trim();
  if (conclusion) {
    y = noteStrip(doc, y + 2, conclusion, 9, false);
  }

  // Inspection Photographs — the gallery uses the remaining space below
  // the final report table (and conclusion): rows of two where they fit,
  // fresh page when not, then 2×3 per page ("(cont.)" headings), photos
  // in upload order.
  if (photos.length) {
    y = await photoGallery(doc, y, photos, "Inspection Photographs", () => doc.addPage());
  }

  // Approvals — the FINAL section of the report, after the photographs.
  // The block is one unbroken band pinned to the bottom of the final page:
  // when the remaining page space cannot hold it, it moves whole to a
  // fresh page and pins to the bottom there (never split, never repeated).
  drawApprovalsFooter(doc, y + 6, {
    inspectedOrg: "Arun Tech Industrial Services Pvt Ltd",
    approvedOrg: clientName,
    inspectedName: S(state, "inspectedName"),
    approvedName: S(state, "approvedName"),
    inspectedDate: fmtDateHuman(S(state, "approvalDate")),
    approvedDate: fmtDateHuman(S(state, "approvalDate")),
  });
}

// ─── UT generator ─────────────────────────────────────────────────────

async function generateUt(doc: Doc, report: Rec, state: Rec, photos: PhotoLike[]) {
  let y = headerBlock(doc, M, "ULTRASONIC TEST REPORT", false);
  const infoSize = 9;
  const utClientName = String(((report.client as Rec | undefined) ?? {}).name ?? "");
  const halfW = CONTENT_W / 2;

  const rows2: Array<[string, string, string, string]> = [
    ["Client:", S(state, "client"), "Test Report No:", S(state, "testReportNo")],
    ["Sub Contract:", S(state, "subContract"), "Test Date:", fmtDate(S(state, "testDate"))],
    ["Project:", S(state, "project"), "Material:", S(state, "material")],
    ["Job Location:", S(state, "jobLocation"), "Couplant:", S(state, "couplant")],
  ];
  for (const [l1, v1, l2, v2] of rows2) {
    const h = Math.max(20, cellH(doc, v1, halfW - 90 - 6, { size: infoSize }), cellH(doc, v2, halfW - 110 - 6, { size: infoSize }), cellH(doc, l1, 84, { bold: true, size: infoSize }), cellH(doc, l2, 104, { bold: true, size: infoSize }));
    cell(doc, M, y, 90, h, l1, { bold: true, size: infoSize, align: "left", valign: "top" });
    cell(doc, M + 90, y, halfW - 90, h, v1, { size: infoSize, align: "left", valign: "top" });
    cell(doc, M + halfW, y, 110, h, l2, { bold: true, size: infoSize, align: "left", valign: "top" });
    cell(doc, M + halfW + 110, y, halfW - 110, h, v2, { size: infoSize, align: "left", valign: "top" });
    y += h;
  }
  // Job Description — full-width row (the old paired "Reference Documents"
  // cell is gone: Reference Documents is a section heading below, not a
  // typable table row).
  const hJob = Math.max(20, cellH(doc, S(state, "jobDescription"), CONTENT_W - 90 - 6, { size: infoSize }));
  cell(doc, M, y, 90, hJob, "Job Description:", { bold: true, size: infoSize, align: "left", valign: "top" });
  cell(doc, M + 90, y, CONTENT_W - 90, hJob, S(state, "jobDescription"), { size: infoSize, align: "left", valign: "top" });
  y += hJob;
  // Reference Documents — SECTION heading; the actual reference document
  // details (procedure number, acceptance standard) are the rows below it.
  y = noteStrip(doc, y + 3, "Reference Documents:", 9, true);
  // UT Procedure No | value spans wide
  const hProc = Math.max(20, cellH(doc, "UT Procedure No:", 84, { bold: true, size: infoSize }));
  cell(doc, M, y, 90, hProc, "UT Procedure No:", { bold: true, size: infoSize, align: "left" });
  cell(doc, M + 90, y, CONTENT_W - 90, hProc, S(state, "utProcedureNo"), { size: infoSize, align: "center" });
  y += hProc;
  const hAcc = Math.max(20, cellH(doc, "Acceptance Standard:", 84, { bold: true, size: infoSize }));
  cell(doc, M, y, 90, hAcc, "Acceptance Standard:", { bold: true, size: infoSize, align: "left" });
  cell(doc, M + 90, y, CONTENT_W - 90, hAcc, S(state, "acceptanceStandard"), { size: infoSize, align: "center" });
  y += hAcc;

  // Record-level location typed at creation (legacy rows fall back to the plant name)
  const recLocation = String(report.location ?? "").trim() || String((report.plant as Rec | undefined)?.name ?? "").trim();
  y = infoRowStrip(doc, y + 3, "Location", recLocation, 150);

  // UFD Details
  y = noteStrip(doc, y + 4, "UFD Details:", 9, true);
  const ufd = (state.ufd ?? {}) as Rec;
  const ufdCols = [
    { key: "equipmentType", label: "Equipment type", w: 110 },
    { key: "machineMake", label: "Machine Make", w: 105 },
    { key: "model", label: "Model", w: 95 },
    { key: "machineSrNo", label: "M/c Sr.No.", w: 105 },
    { key: "calibrationDueDate", label: "Calibration Due Date", w: CONTENT_W - 415 },
  ];
  const ufdVals: TableRow = {
    equipmentType: S(ufd, "equipmentType"),
    machineMake: S(ufd, "machineMake"),
    model: S(ufd, "model"),
    machineSrNo: S(ufd, "machineSrNo"),
    calibrationDueDate: fmtDate(S(ufd, "calibrationDueDate")),
  };
  const ufdHeaderH = Math.max(...ufdCols.map((c) => cellH(doc, c.label, c.w, { bold: true, size: 9 })));
  const ufdRowH = Math.max(...ufdCols.map((c) => cellH(doc, String(ufdVals[c.key] ?? ""), c.w, { size: infoSize })), 16);
  // The UFD table is drawn as manual cells — keep it whole: if it cannot
  // fit the remaining page space, start it on a fresh page.
  if (y + ufdHeaderH + ufdRowH > METRO_CONTENT_BOTTOM) {
    doc.addPage();
    y = M;
  }
  let ux = M;
  for (const c of ufdCols) {
    cell(doc, ux, y, c.w, ufdHeaderH, c.label, { bold: true, size: 9 });
    ux += c.w;
  }
  y += ufdHeaderH;
  ux = M;
  for (const c of ufdCols) {
    cell(doc, ux, y, c.w, ufdRowH, String(ufdVals[c.key] ?? ""), { size: infoSize });
    ux += c.w;
  }
  y += ufdRowH;

  // Test probe details
  y = noteStrip(doc, y + 4, "Test probe details:", 9, true);
  const probeCols: MetroTableCol[] = [
    { key: "probeType", label: "Probe Type", w: 88 },
    { key: "probeAngle", label: "Probe Angle", w: 52 },
    { key: "frequency", label: "Frequency", w: 62 },
    { key: "size", label: "Size", w: 55 },
    { key: "probeNo", label: "Probe No", w: 70 },
    { key: "range", label: "Range", w: 45 },
    { key: "referenceDb", label: "Reference dB", w: 78 },
    { key: "scanningDb", label: "Scanning dB", w: 85 },
  ];
  const probes = (Array.isArray(state.probes) ? state.probes : []) as Rec[];
  const probeRows: TableRow[] = probes.map((p) => ({
    probeType: String(p.probeType ?? ""),
    probeAngle: String(p.probeAngle ?? ""),
    frequency: String(p.frequency ?? ""),
    size: String(p.size ?? ""),
    probeNo: String(p.probeNo ?? ""),
    range: String(p.range ?? ""),
    referenceDb: String(p.referenceDb ?? ""),
    scanningDb: String(p.scanningDb ?? ""),
  }));
  y = dataTable(doc, y, probeCols, probeRows, {
    onNewPage: () => {
      doc.addPage();
      return M;
    },
  });

  // Scanning Details
  y = noteStrip(doc, y + 4, "Scanning Details:", 9, true);
  const sc = (state.scanning ?? {}) as Rec;
  const flawVal = S(sc, "flawSizingTechnique") === "Other" ? S(sc, "flawSizingOther") : S(sc, "flawSizingTechnique");
  const scanRows: Array<[string, string, string, string]> = [
    ["Calibration Block (DAC Block)", S(sc, "calibrationBlock"), "Reference Level:", S(sc, "referenceLevel")],
    ["Extent of Examination:", S(sc, "extentOfExamination"), "", ""],
    ["Surface Condition:", S(sc, "surfaceCondition"), "Flaw Sizing Tech:", flawVal],
  ];
  const scanLabelW = 175;
  const scanValW = 145;
  for (const [l1, v1, l2, v2] of scanRows) {
    const h = Math.max(18, cellH(doc, v1, scanValW - 6, { size: infoSize }), cellH(doc, v2, CONTENT_W - scanLabelW - scanValW - 110 - 6, { size: infoSize }));
    // Scanning rows are manual cells — break to a fresh page rather than
    // crossing the content bottom.
    if (y + h > METRO_CONTENT_BOTTOM) {
      doc.addPage();
      y = M;
    }
    cell(doc, M, y, scanLabelW, h, l1, { bold: true, size: infoSize });
    cell(doc, M + scanLabelW, y, scanValW, h, v1, { size: infoSize });
    if (l2) {
      cell(doc, M + scanLabelW + scanValW, y, 110, h, l2, { bold: true, size: infoSize });
      cell(doc, M + scanLabelW + scanValW + 110, y, CONTENT_W - scanLabelW - scanValW - 110, h, v2, { size: infoSize });
    } else {
      cell(doc, M + scanLabelW + scanValW, y, CONTENT_W - scanLabelW - scanValW, h, "", {});
    }
    y += h;
  }

  // Test Results (the heading strip is drawn just before the table below,
  // after the portrait/landscape page decision, so it always sits on the
  // same page as the table)
  const resCols: MetroTableCol[] = [
    { key: "sl", label: "Sl.No", w: 38 },
    { key: "description", label: "Description", w: 82, align: "left" },
    { key: "numberOfJoints", label: "No.of. Joints", w: 55 },
    { key: "thickness", label: "Thickness (mm)", w: 84, merge: true },
    { key: "weldType", label: "WeldType", w: 56, merge: true },
    { key: "moc", label: "MOC", w: 45, merge: true },
    { key: "totalMeter", label: "Total Meter (m)", w: 82 },
    { key: "result", label: "Results", w: 84, merge: true },
  ];
  const resRows = (Array.isArray(state.rows) ? state.rows : []) as Rec[];
  // Custom "Add Column" columns (UT form) — appended after the fixed
  // columns; values live in each row's `custom` map keyed by column id.
  const customCols = readUtCustomColumns(state);
  // A4 landscape geometry for an over-wide results table (long side becomes
  // the page width, short side the height).
  const LAND_CONTENT_W = PAGE_H - 2 * M;
  const LAND_PAGE_H = PAGE_W;
  const tableRows: TableRow[] = resRows.map((r, idx) => {
    const cu = (r.custom as Rec | undefined) ?? {};
    const row: TableRow = {
      sl: String(idx + 1),
      description: String(r.description ?? ""),
      numberOfJoints: String(r.numberOfJoints ?? ""),
      // Units live in the column headings ((mm) / (m)) — strip any unit
      // the user typed so it is never printed twice.
      thickness: stripLengthUnit(String(r.thickness ?? "")),
      weldType: String(r.weldType ?? ""),
      moc: String(r.moc ?? ""),
      totalMeter: stripLengthUnit(String(r.totalMeter ?? "")),
      result: String(r.result ?? ""),
    };
    for (const c of customCols) row[`c_${c.id}`] = String(cu[c.id] ?? "");
    return row;
  });
  const cols: MetroTableCol[] = [
    ...resCols.map((c) => ({ ...c })),
    ...customCols.map((c) => ({ key: `c_${c.id}`, label: c.label, w: 42 })),
  ];
  // Width strategy: unchanged when the desired widths fit the content
  // width. Otherwise columns are shrunk — but never below their minimum
  // readable width (the longest header/value word must fit on one line so
  // headings never break mid-word) — and if even those minimums cannot fit
  // a portrait page, the results table moves to a landscape page so nothing
  // is ever cut off. The note / sign-off blocks that follow return to a
  // portrait page.
  const fontW = (s: string, bold: boolean) => {
    setFont(doc, bold, 9);
    return doc.widthOfString(s);
  };
  const minW = cols.map((c) => {
    const words = [c.label, ...tableRows.map((r) => String(r[c.key] ?? ""))]
      .flatMap((v) => v.split(/\s+/)).filter(Boolean);
    return Math.min(Math.max(14, ...words.map((w) => fontW(w, true))) + 8, CONTENT_W);
  });
  let availW = CONTENT_W;
  let pageH = PAGE_H;
  if (minW.reduce((s, m) => s + m, 0) > CONTENT_W) {
    // Minimum readable widths exceed portrait → landscape results table.
    doc.addPage({ size: "A4", layout: "landscape", margin: 0 });
    y = M;
    availW = LAND_CONTENT_W;
    pageH = LAND_PAGE_H;
  }
  // Heading strip — full content width of the current page orientation.
  if (availW !== CONTENT_W) {
    const headH = 18;
    cell(doc, M, y + 4, LAND_CONTENT_W, headH, "Test Results:", { bold: true, size: 9 });
    y += headH + 4;
  } else {
    y = noteStrip(doc, y + 4, "Test Results:", 9, true);
  }
  // Start from the larger of desired / minimum width per column, then
  // distribute any remaining excess across the slack (columns never go
  // below their minimum, so headings never break mid-word).
  const targets = cols.map((c, i) => Math.max(c.w, minW[i]));
  const targetW = targets.reduce((s, t) => s + t, 0);
  if (targetW > availW) {
    const excess = targetW - availW;
    const slack = targets.map((t, i) => Math.max(0, t - minW[i]));
    const totalSlack = slack.reduce((s, m) => s + m, 0);
    if (totalSlack >= excess) {
      for (let i = 0; i < cols.length; i++) cols[i].w = targets[i] - excess * (slack[i] / totalSlack);
    } else {
      for (let i = 0; i < cols.length; i++) cols[i].w = minW[i];
    }
  }
  y = dataTable(doc, y, cols, tableRows, {
    maxRowYFor: () => pageH - M - 20,
    onNewPage: () => {
      doc.addPage(availW !== CONTENT_W ? { size: "A4", layout: "landscape", margin: 0 } : undefined);
      return M;
    },
  });
  if (availW !== CONTENT_W) {
    doc.addPage({ size: "A4", layout: "portrait", margin: 0 });
    y = M;
  }

  // Note
  y = noteStrip(doc, y + 2, `Note: ${S(state, "note")}`, 9, true);

  // Inspection Photographs — the gallery uses the remaining space below
  // the final report table (rows of two where they fit, fresh page when
  // not) and continues at 2×3 per page ("(cont.)" headings), photos in
  // upload order.
  if (photos.length) {
    y = await photoGallery(doc, y, photos, "Inspection Photographs", () => doc.addPage());
  }

  // Approvals — the FINAL section of the report, after the photographs.
  // The block is one unbroken band pinned to the bottom of the final page:
  // when the remaining page space cannot hold it, it moves whole to a
  // fresh page and pins to the bottom there (never split, never repeated).
  drawApprovalsFooter(doc, y + 6, {
    inspectedOrg: "Arun Tech Industrial Services Pvt Ltd",
    approvedOrg: utClientName,
    inspectedName: S(state, "inspectedName"),
    approvedName: "",
    inspectedDate: fmtDateHuman(S(state, "inspectedDate")),
    approvedDate: "",
  });
}

// ─── WPQT generator ───────────────────────────────────────────────────

async function generateWpqt(doc: Doc, report: Rec, state: Rec, galleryPhotos: PhotoLike[], certPhoto: PhotoLike | null) {
  // Header: logo + company name (no address in the reference), heading below.
  let y = headerBlock(doc, M, "WELDING PERFORMANCE QUALIFICATION TEST", false);
  const infoSize = 9;
  const wpqtClientName = String(((report.client as Rec | undefined) ?? {}).name ?? "");
  const halfW = CONTENT_W / 2;

  const rows2: Array<[string, string, string, string]> = [
    ["Sub-Contractor Ref:", S(state, "subContractorRef"), "Report No", S(state, "reportNo")],
    ["Company", S(state, "company"), "Date", fmtDate(S(state, "date"))],
    ["Project Title", S(state, "projectTitle"), "Location", S(state, "location")],
  ];
  for (const [l1, v1, l2, v2] of rows2) {
    const h = Math.max(20, cellH(doc, v1, halfW - 105 - 6, { size: infoSize }), cellH(doc, v2, halfW - 70 - 6, { size: infoSize }), cellH(doc, l1, 99, { bold: true, size: infoSize }), cellH(doc, l2, 64, { bold: true, size: infoSize }));
    cell(doc, M, y, 105, h, l1, { bold: true, size: infoSize, align: "left" });
    cell(doc, M + 105, y, halfW - 105, h, v1, { size: infoSize, align: "left" });
    cell(doc, M + halfW, y, 70, h, l2, { bold: true, size: infoSize });
    cell(doc, M + halfW + 70, y, halfW - 70, h, v2, { size: infoSize });
    y += h;
  }

  // Record-level location typed at creation (legacy rows fall back to the plant name)
  const recLocation = String(report.location ?? "").trim() || String((report.plant as Rec | undefined)?.name ?? "").trim();
  y = infoRowStrip(doc, y + 3, "Location", recLocation, 150);

  // Welder Approval Test Certificate heading
  const certHeadH = 18;
  y += 4;
  if (y + certHeadH > METRO_CONTENT_BOTTOM) {
    doc.addPage();
    y = M;
  }
  cell(doc, M, y, CONTENT_W, certHeadH, "Welder Approval Test Certificate as per BS 4871 and BS 4872 PART 1", { bold: true, size: 9 });
  y += certHeadH;

  // Welder details (left, 7 rows) + single photo box (right)
  // Date and Place of Test: the form collects two separate fields; the
  // report renders them together in the certificate's single row. Legacy
  // reports keep their old combined string as the fallback.
  const datePlaceVal = [fmtDate(S(state, "testDate")), S(state, "testPlace")]
    .filter(Boolean).join(", ") || S(state, "dateAndPlaceOfTest");
  const detailRows: Array<[string, string]> = [
    ["Welding Procedure Specification", S(state, "weldingProcedureSpecification")],
    ["Reference No", S(state, "referenceNo")],
    ["Welder's Name", S(state, "welderName")],
    ["Identification", S(state, "identification")],
    ["Date and Place of Test", datePlaceVal],
    ["Employer", S(state, "employer")],
    ["Code / Testing Standard", S(state, "codeTestingStandard")],
  ];
  const detailLabelW = 130;
  const detailValW = CONTENT_W - detailLabelW - 170;
  const photoBoxW = 170;
  const detailsH = detailRows.reduce((acc, [l, v]) => acc + Math.max(16, cellH(doc, v, detailValW - 6, { size: infoSize }), cellH(doc, l, detailLabelW - 6, { size: infoSize })), 0);
  const blockH = Math.max(detailsH, 150);
  // Details block + certificate photo box stay together — break to a
  // fresh page rather than crossing the content bottom.
  if (y + blockH > METRO_CONTENT_BOTTOM) {
    doc.addPage();
    y = M;
  }
  let dy = y;
  for (const [l, v] of detailRows) {
    const h = Math.max(16, cellH(doc, v, detailValW - 6, { size: infoSize }), cellH(doc, l, detailLabelW - 6, { size: infoSize }));
    cell(doc, M, dy, detailLabelW, h, l, { size: infoSize, align: "left" });
    cell(doc, M + detailLabelW, dy, detailValW, h, v, { size: infoSize, align: "left" });
    dy += h;
  }
  // Fill the remaining detail column height with empty bordered rows.
  if (dy < y + blockH) {
    cell(doc, M, dy, detailLabelW, y + blockH - dy, "", {});
    cell(doc, M + detailLabelW, dy, detailValW, y + blockH - dy, "", {});
  }
  // Dedicated single-photo box (right side, spans the welder details).
  doc.rect(M + CONTENT_W - photoBoxW, y, photoBoxW, blockH).stroke("#555");
  if (certPhoto && existsSync(certPhoto.filePath)) {
    try {
      const buf = readFileSync(certPhoto.filePath);
      doc.image(buf, M + CONTENT_W - photoBoxW + 4, y + 4, {
        fit: [photoBoxW - 8, blockH - 8],
        align: "center",
        valign: "center",
      });
    } catch { /* leave the box empty */ }
  }
  y += blockH;

  // Weld Test Details table (Description | Weld Test Details | Range)
  const wdHeadH = 20;
  y += 6;
  const wdCols: MetroTableCol[] = [
    { key: "description", label: "Description", w: 190 },
    { key: "details", label: "Weld Test Details", w: CONTENT_W - 190 - 190 },
    { key: "range", label: "Range of Application", w: 190 },
  ];
  const wdRows = (Array.isArray(state.weldDetails) ? state.weldDetails : []) as Rec[];
  const wdTableRows: TableRow[] = wdRows.map((r, i) => ({
    description: String(r.description ?? WPQT_WELD_DETAIL_ROWS[i] ?? ""),
    details: String(r.details ?? ""),
    range: String(r.range ?? ""),
  }));
  y = dataTable(doc, y, wdCols, wdTableRows, {
    onNewPage: () => {
      doc.addPage();
      return M;
    },
  });

  // NDT Test and Report Details — the form's two separate fields (Type of
  // NDT Test / NDT Report Number) render together in the report row; the
  // legacy combined string is the fallback. Neither value is lost.
  const ndtType = S(state, "ndtTestType");
  const ndtNo = S(state, "ndtReportNo");
  const ndtVal = [ndtType, ndtNo ? `Report No: ${ndtNo}` : ""].filter(Boolean).join(" — ")
    || S(state, "ndtTestTypeAndReportNo");
  y += 6;
  const ndtHeadH = Math.max(18, cellH(doc, "Type of NDT Test & Report No.", 184, { bold: true, size: infoSize }));
  const ndtValH = Math.max(
    20,
    cellH(doc, ndtVal, 184, { size: infoSize }),
    cellH(doc, S(state, "ndtTestResult"), CONTENT_W - 380 - 6, { size: infoSize }),
  );
  if (y + ndtHeadH + ndtValH > METRO_CONTENT_BOTTOM) {
    doc.addPage();
    y = M;
  }
  cell(doc, M, y, 190, ndtHeadH, "Type of NDT Test & Report No.", { bold: true, size: infoSize });
  cell(doc, M + 190, y, CONTENT_W - 190 - 190, ndtHeadH, "Test Result", { bold: true, size: infoSize });
  cell(doc, M + CONTENT_W - 190, y, 190, ndtHeadH, "", { bold: true, size: infoSize });
  y += ndtHeadH;
  cell(doc, M, y, 190, ndtValH, ndtVal, { size: infoSize, align: "left" });
  cell(doc, M + 190, y, CONTENT_W - 190 - 190, ndtValH, S(state, "ndtTestResult"), { size: infoSize });
  cell(doc, M + CONTENT_W - 190, y, 190, ndtValH, "", {});
  y += ndtValH;

  // Issue and validity
  y += 6;
  const ivHeadH = 18;
  const ivW = CONTENT_W / 3;
  const ivValH = 18;
  if (y + ivHeadH + ivValH > METRO_CONTENT_BOTTOM) {
    doc.addPage();
    y = M;
  }
  cell(doc, M, y, ivW, ivHeadH, "Date of Issue", { bold: true, size: infoSize });
  cell(doc, M + ivW, y, ivW, ivHeadH, "Location", { bold: true, size: infoSize });
  cell(doc, M + ivW * 2, y, ivW, ivHeadH, "Validity", { bold: true, size: infoSize });
  y += ivHeadH;
  cell(doc, M, y, ivW, ivValH, fmtDate(S(state, "dateOfIssue")), { size: infoSize });
  cell(doc, M + ivW, y, ivW, ivValH, S(state, "issueLocation"), { size: infoSize });
  cell(doc, M + ivW * 2, y, ivW, ivValH, S(state, "validity"), { size: infoSize });
  y += ivValH;

  // Certificate statement (editable declaration area)
  const stH = Math.max(36, cellH(doc, S(state, "certificateStatement"), CONTENT_W - 10, { size: 9 }) + 8);
  if (y + 4 + stH > METRO_CONTENT_BOTTOM) {
    doc.addPage();
    y = M;
  }
  cell(doc, M, y + 4, CONTENT_W, stH, S(state, "certificateStatement"), { size: 9, align: "left", valign: "top" });
  y += stH + 4;

  // Additional Inspection Photographs (unlimited gallery, separate from
  // the single certificate photo box above) — the gallery uses the
  // remaining space below the certificate statement (rows of two where
  // they fit, fresh page when not), photos in upload order.
  if (galleryPhotos.length) {
    y = await photoGallery(doc, y, galleryPhotos, "Inspection Photographs", () => doc.addPage());
  }

  // Approvals — the FINAL section of the report, after the photographs.
  // The block is one unbroken band pinned to the bottom of the final page:
  // when the remaining page space cannot hold it, it moves whole to a
  // fresh page and pins to the bottom there (never split, never repeated).
  drawApprovalsFooter(doc, y + 6, {
    inspectedOrg: "Arun Tech Industrial Services Pvt Ltd",
    approvedOrg: wpqtClientName,
    inspectedName: String(((report.inspector as Rec | undefined) ?? {}).name ?? ""),
    approvedName: S(state, "acceptedName"),
    inspectedDate: "",
    approvedDate: fmtDateHuman(S(state, "acceptedDate")),
  });
}

// ─── Main entry ───────────────────────────────────────────────────────

export async function generateMetroReportPdf(stream: NodeJS.WritableStream, reportId: string): Promise<void> {
  const report = await db.metroInspection.findUnique({
    where: { id: reportId },
    include: {
      client: { select: { name: true } },
      plant: { select: { name: true, location: true } },
      inspector: { select: { name: true } },
      photos: { orderBy: { sortOrder: "asc" } },
    },
  });
  if (!report) throw new Error(`Metro report ${reportId} not found`);

  let formState: Rec = {};
  try {
    formState = JSON.parse(report.formState ?? "{}") as Rec;
  } catch {
    formState = {};
  }
  // The Report Header (Client / Report Number / Location) is authoritative —
  // mirror those values into the per-type fields so the PDF always matches
  // the preview and the Report Header, even for reports saved before this
  // synchronization existed.
  formState = withMetroHeaderValues(report.reportType, formState, {
    reportNumber: report.reportNumber,
    location: report.location ?? "",
    clientName: report.client?.name ?? "",
  }) as Rec;

  const doc = new PDFDocument({ size: [PAGE_W, PAGE_H], margin: 0, bufferPages: true, autoFirstPage: false });
  doc.pipe(stream);
  registerFonts(doc);
  doc.addPage();

  const gallery = report.photos.filter((p) => p.category === "INSPECTION");
  const cert = report.photos.find((p) => p.category === "CERTIFICATE") ?? null;

  switch (report.reportType) {
    case "METRO_MPT":
      await generateMpt(doc, report as unknown as Rec, formState, gallery, report.client.name);
      break;
    case "METRO_DPT":
      await generateDpt(doc, report as unknown as Rec, formState, gallery, report.client.name);
      break;
    case "METRO_UT":
      await generateUt(doc, report as unknown as Rec, formState, gallery);
      break;
    case "METRO_WPQT":
      await generateWpqt(doc, report as unknown as Rec, formState, gallery, cert);
      break;
    default:
      throw new Error(`Unknown Metro report type: ${report.reportType}`);
  }

  // Footer: page number on every page (bottom center). Each page uses its
  // own height/width — landscape pages (over-wide UT results tables) are
  // shorter than portrait ones, and a fixed portrait Y would fall outside
  // the page and spawn empty continuation pages.
  const range = doc.bufferedPageRange();
  for (let i = range.start; i < range.start + range.count; i++) {
    doc.switchToPage(i);
    const footW = doc.page.width - 2 * M;
    setFont(doc, false, 7);
    doc.fillColor("#666");
    doc.text(`Page ${i - range.start + 1}`, M, doc.page.height - 16, { width: footW, align: "center", lineBreak: false });
  }
  doc.fillColor("#000");

  doc.end();
  await new Promise<void>((resolve) => {
    stream.on("finish", () => resolve());
    stream.on("close", () => resolve());
  });
}
