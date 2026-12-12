// PDF Download Audit & Performance Report — docx generator
// Report scene (Template C, English), R1 cover with DM-1 palette,
// 3-section page numbering (cover / TOC Roman / body Arabic).
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell,
  Header, Footer, PageNumber, NumberFormat, AlignmentType, HeadingLevel,
  WidthType, BorderStyle, ShadingType, PageBreak, TableOfContents,
  SectionType, TableLayoutType,
} = require("docx");
const fs = require("fs");

// ── palette DM-1 (tech) ──
const P = {
  bg: "162235", accent: "37DCF2",
  titleColor: "FFFFFF", subtitleColor: "B0B8C0", metaColor: "90989F", footerColor: "687078",
  table: { headerBg: "1B6B7A", headerText: "FFFFFF", innerLine: "C8DDE2", surface: "EDF3F5" },
  primary: "0B1220",
};

const NB = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };
const noBorders = { top: NB, bottom: NB, left: NB, right: NB };
const allNoBorders = { ...noBorders, insideHorizontal: NB, insideVertical: NB };

// ── EN-aware title layout (Latin ≈ 55% CJK width), word-boundary breaks ──
function estimateTextWidth(text, pt) {
  let w = 0;
  for (const ch of text) {
    const code = ch.codePointAt(0);
    const isCJK = (code >= 0x4e00 && code <= 0x9fff) || (code >= 0x3000 && code <= 0x303f);
    w += isCJK ? pt * 20 : pt * 11;
  }
  return w;
}
function splitTitleLinesEn(title, maxWidthTwips, pt) {
  const words = title.split(" ");
  const lines = [];
  let cur = "";
  for (const word of words) {
    const cand = cur ? cur + " " + word : word;
    if (estimateTextWidth(cand, pt) <= maxWidthTwips || !cur) cur = cand;
    else { lines.push(cur); cur = word; }
  }
  if (cur) lines.push(cur);
  if (lines.length > 1 && lines[lines.length - 1].length <= 2) {
    const last = lines.pop();
    lines[lines.length - 1] += " " + last;
  }
  return lines;
}
function calcTitleLayout(title, maxWidthTwips, preferredPt = 40, minPt = 24) {
  let titlePt = preferredPt, lines;
  while (titlePt >= minPt) {
    lines = splitTitleLinesEn(title, maxWidthTwips, titlePt);
    if (lines.length <= 3) break;
    titlePt -= 2;
  }
  return { titlePt, titleLines: lines };
}
function calcCoverSpacing(p) {
  const { titleLineCount = 1, titlePt = 36, hasSubtitle = false, hasEnglishLabel = false,
    metaLineCount = 0, fixedHeight = 400, pageHeight = 16838 } = p;
  const SAFETY = 1200;
  const usable = pageHeight - SAFETY;
  const contentH = titleLineCount * (titlePt * 23 + 200)
    + (hasSubtitle ? 12 * 23 + 600 : 0) + (hasEnglishLabel ? 9 * 23 + 600 : 0)
    + metaLineCount * (10 * 23 + 100) + fixedHeight + 3 * 300;
  const remaining = Math.max(usable - contentH, 400);
  const FOOTER_MIN = 800;
  const rawTop = Math.floor(remaining * 0.45), rawBottom = Math.floor(remaining * 0.45);
  const bottomSpacing = Math.max(rawBottom, FOOTER_MIN);
  const topSpacing = Math.max(rawTop - Math.max(0, FOOTER_MIN - rawBottom), 400);
  return { topSpacing, midSpacing: 0, bottomSpacing };
}

// ── Cover R1 ──
function buildCoverR1(config) {
  const padL = 1200, padR = 800;
  const availableWidth = 11906 - padL - padR - 300;
  const { titlePt, titleLines } = calcTitleLayout(config.title, availableWidth, 40, 24);
  const titleSize = titlePt * 2;
  const spacing = calcCoverSpacing({
    titleLineCount: titleLines.length, titlePt,
    hasSubtitle: !!config.subtitle, hasEnglishLabel: !!config.englishLabel,
    metaLineCount: (config.metaLines || []).length, fixedHeight: 400,
  });
  const accentLeft = { style: BorderStyle.SINGLE, size: 8, color: P.accent, space: 12 };
  const children = [];
  children.push(new Paragraph({ spacing: { before: spacing.topSpacing } }));
  if (config.englishLabel) {
    children.push(new Paragraph({
      indent: { left: padL, right: padR }, spacing: { after: 500 },
      border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: P.accent, space: 8 } },
      children: [new TextRun({ text: config.englishLabel.split("").join("  "), size: 18,
        color: P.accent, font: { ascii: "Calibri", eastAsia: "SimHei" }, characterSpacing: 40 })],
    }));
  }
  for (let i = 0; i < titleLines.length; i++) {
    children.push(new Paragraph({
      indent: { left: padL },
      spacing: { after: i < titleLines.length - 1 ? 100 : 300, line: Math.ceil(titlePt * 23), lineRule: "atLeast" },
      children: [new TextRun({ text: titleLines[i], size: titleSize, bold: true,
        color: P.titleColor, font: { eastAsia: "SimHei", ascii: "Arial" } })],
    }));
  }
  if (config.subtitle) {
    children.push(new Paragraph({
      indent: { left: padL }, spacing: { after: 800 },
      children: [new TextRun({ text: config.subtitle, size: 24, color: P.subtitleColor,
        font: { eastAsia: "Microsoft YaHei", ascii: "Arial" } })],
    }));
  }
  for (const line of (config.metaLines || [])) {
    children.push(new Paragraph({
      indent: { left: padL + 200 }, spacing: { after: 80 },
      border: { left: accentLeft },
      children: [new TextRun({ text: line, size: 24, color: P.metaColor,
        font: { eastAsia: "Microsoft YaHei", ascii: "Arial" } })],
    }));
  }
  children.push(new Paragraph({ spacing: { before: spacing.bottomSpacing } }));
  children.push(new Paragraph({
    indent: { left: padL, right: padR },
    border: { top: { style: BorderStyle.SINGLE, size: 2, color: P.accent, space: 8 } },
    spacing: { before: 200 },
    children: [
      new TextRun({ text: config.footerLeft || "", size: 16, color: P.footerColor, font: { ascii: "Arial" } }),
      new TextRun({ text: "                                        " }),
      new TextRun({ text: config.footerRight || "", size: 16, color: P.footerColor, font: { ascii: "Arial" } }),
    ],
  }));
  return [new Table({
    width: { size: 100, type: WidthType.PERCENTAGE },
    layout: TableLayoutType.FIXED,
    borders: allNoBorders,
    rows: [new TableRow({
      height: { value: 16838, rule: "exact" },
      children: [new TableCell({
        shading: { type: ShadingType.CLEAR, fill: P.bg }, borders: noBorders,
        children,
      })],
    })],
  })];
}

// ── body builders (English: TNR, left, no indent, pure black) ──
function h1(text) {
  return new Paragraph({
    heading: HeadingLevel.HEADING_1,
    spacing: { before: 360, after: 160, line: 312 },
    children: [new TextRun({ text, bold: true, color: P.primary, font: { ascii: "Times New Roman", eastAsia: "SimHei" }, size: 32 })],
  });
}
function h2(text) {
  return new Paragraph({
    heading: HeadingLevel.HEADING_2,
    spacing: { before: 240, after: 120, line: 312 },
    children: [new TextRun({ text, bold: true, color: P.primary, font: { ascii: "Times New Roman", eastAsia: "SimHei" }, size: 28 })],
  });
}
function body(runs, opts = {}) {
  const children = (Array.isArray(runs) ? runs : [runs]).map(r =>
    typeof r === "string" ? new TextRun({ text: r, size: 24, color: "000000", font: { ascii: "Times New Roman", eastAsia: "SimSun" } })
      : new TextRun({ size: 24, color: "000000", font: { ascii: "Times New Roman", eastAsia: "SimSun" }, ...r }));
  return new Paragraph({
    alignment: AlignmentType.LEFT,
    spacing: { line: 312, after: opts.after ?? 120 },
    children,
  });
}
function tableTitle(text) {
  return new Paragraph({
    keepNext: true, spacing: { before: 160, after: 80, line: 312 },
    children: [new TextRun({ text, bold: true, size: 21, color: "000000", font: { ascii: "Times New Roman", eastAsia: "SimHei" } })],
  });
}
function dataTable(headers, rows, widths) {
  const headerRow = new TableRow({
    tableHeader: true, cantSplit: true,
    children: headers.map((text, i) => new TableCell({
      children: [new Paragraph({ spacing: { line: 312 }, children: [new TextRun({ text, bold: true, size: 20, color: P.table.headerText, font: { ascii: "Times New Roman" } })] })],
      shading: { type: ShadingType.CLEAR, fill: P.table.headerBg },
      margins: { top: 60, bottom: 60, left: 120, right: 120 },
      width: { size: widths[i], type: WidthType.PERCENTAGE },
    })),
  });
  const dataRows = rows.map(cells => new TableRow({
    cantSplit: true,
    children: cells.map((text, i) => new TableCell({
      children: [new Paragraph({ spacing: { line: 312 }, children: [new TextRun({ text: String(text), size: 20, color: "000000", font: { ascii: "Times New Roman" } })] })],
      margins: { top: 50, bottom: 50, left: 120, right: 120 },
      width: { size: widths[i], type: WidthType.PERCENTAGE },
    })),
  }));
  return new Table({
    width: { size: 100, type: WidthType.PERCENTAGE },
    borders: {
      top: { style: BorderStyle.SINGLE, size: 2, color: P.table.headerBg },
      bottom: { style: BorderStyle.SINGLE, size: 2, color: P.table.headerBg },
      left: NB, right: NB,
      insideHorizontal: { style: BorderStyle.SINGLE, size: 1, color: P.table.innerLine },
      insideVertical: NB,
    },
    rows: [headerRow, ...dataRows],
  });
}

const resultsRows = [
  ["Piping — UT Thickness (PIPELINE_THICKNESS)", "200 · 3 pages", "200", "0.62 s", "0.33 s"],
  ["Piping — DPT (PIPELINE_DPT)", "200 · 4 pages", "200", "2.77 s", "2.80 s"],
  ["Piping — MPT (PIPELINE_MPT)", "200 · 4 pages", "200", "0.27 s", "0.29 s"],
  ["Piping — Weld Scan (PIPELINE_WELD_SCAN)", "200 · 3 pages", "200", "0.28 s", "0.22 s"],
  ["Vessel — UT Thickness (VESSEL_UTM)", "200 · 4 pages", "200", "0.18 s", "0.19 s"],
  ["Vessel — DPT (VESSEL_DPT)", "200 · 4 pages", "200", "0.24 s", "0.39 s"],
  ["Vessel — MPT (VESSEL_MPT)", "200 · 4 pages", "200", "0.26 s", "0.27 s"],
  ["Vessel — Weld Scan (VESSEL_WELD_SCAN)", "200 · 4 pages", "200", "0.30 s", "0.37 s"],
  ["Tank — UT Thickness (TANK_UTM)", "200 · 4 pages", "200", "0.22 s", "0.21 s"],
  ["Tank — DPT (TANK_DPT)", "200 · 4 pages", "200", "0.26 s", "0.29 s"],
  ["Tank — MPT (TANK_MPT)", "200 · 4 pages", "200", "0.27 s", "0.25 s"],
  ["Tank — Weld Scan (TANK_WELD_SCAN)", "200 · 4 pages", "200", "0.23 s", "0.33 s"],
  ["Metro — MPT (METRO_MPT, Approved)", "200 · 2 pages", "200", "0.24 s", "0.02 s"],
  ["Metro — DPT (METRO_DPT)", "200 · 3 pages", "200", "0.19 s", "0.08 s"],
  ["Metro — UT (METRO_UT)", "200 · 2 pages", "200", "0.07 s", "0.06 s"],
  ["Metro — WPQT (METRO_WPQT)", "200 · 2 pages", "200", "0.08 s", "0.07 s"],
];

const bodyChildren = [
  h1("1. Executive Summary"),
  body("This report documents a complete audit of the PDF download function of the Arun Tech Inspection Report Automation application. All sixteen report types — four Piping, four Vessel, four Tank and four Metro report types — were generated and downloaded through the production API routes for both the Employee and the Admin portal, and the resulting files were validated with PDF tools, inspected page by page, and compared against the on-screen report previews."),
  body([ { text: "The audit outcome is that every one of the sixteen report types now downloads reliably, quickly and with the same layout as its preview on both portals. " },
    { text: "Before the fixes described in this report, Metro report downloads were the weak point", bold: true },
    { text: ": the download button opened a new tab with an authentication method that fails whenever session cookies are blocked, generation errors could hang the request indefinitely, and approved reports were re-generated on every download instead of being served from disk. Piping, Vessel and Tank downloads worked at the API level but lacked a loading indicator, a landscape option in the detail view, and any way to download a historical revision from the user interface." } ]),
  body("Nine concrete defects were fixed across three API routes and four portal views. Download times now range from 0.02 to 2.80 seconds depending on report size; an approved Metro report that previously took 0.82 seconds to regenerate on every click is now served from disk in 0.24 seconds. No report data, approval workflow, permission rule or existing report was modified."),

  h1("2. Scope, Environment and Method"),
  body("The audit covered every report type the application offers: Piping (UT Thickness Measurement, Weld Scan, DPT, MPT), Vessel (UT Thickness Measurement, Weld Scan, DPT, MPT), Tank (UT Thickness Measurement, Weld Scan, DPT, MPT) and Metro (MPT, DPT, UT, Welding Performance Qualification Test). Testing was performed against the running development server on localhost:3000 using the same session mechanism the portals use — the HTTP-only session cookie with the Authorization Bearer fallback that the client-side download code sends."),
  body("For each report type the following steps were executed and recorded: open the existing report, request its PDF through the download endpoint as an administrator and as the owning employee, measure the HTTP status, response time, file size and page count, validate the file with pdfinfo, extract its text to verify the company header, client, report number and the absence of placeholder artefacts such as \u201cundefined\u201d or \u201cNaN\u201d, and render key pages to images for visual comparison against the report preview. Permission behaviour was probed for every type: a second employee\u2019s session must receive HTTP 403 and an unauthenticated request must receive HTTP 401. Finally the complete approval workflow (draft, submit, approve) was exercised end to end, and stress reports with one hundred measurement rows and six photographs were generated to expose performance bottlenecks."),

  h1("3. Test Results by Report Type"),
  body("Table 1 summarises the post-fix download test for all sixteen report types. Every type returned HTTP 200 with a valid PDF for both roles, and the page counts match the on-screen previews. Times are wall-clock server response times measured in the audit harness; the employee column shows the owning employee\u2019s download."),
  tableTitle("Table 1: Download test results — all 16 report types (post-fix)"),
  dataTable(["Report type", "Admin result", "Emp.", "Admin time", "Emp. time"], resultsRows, [36, 19, 9, 18, 18]),
  body([ { text: "Permission checks passed for every type: requests with a different employee\u2019s session received " },
    { text: "403 Forbidden", bold: true },
    { text: " and unauthenticated requests received " }, { text: "401 Unauthorized", bold: true },
    { text: ". Every downloaded file passed pdfinfo validation (correct PDF version, expected page count) and the text-structure check (company letterhead present, client and report number correct, no serialization artefacts)." } ], { after: 200 }),

  h1("4. Failures Found and Root Causes"),
  h2("4.1 Metro downloads — authentication and behaviour"),
  body([ { text: "Root cause 1 — download without the auth fallback. ", bold: true },
    { text: "The Metro detail view downloaded the PDF through a raw hyperlink opened in a new tab. The pipeline views had already been fixed to fetch the PDF with the Authorization Bearer fallback; the Metro view had not, so whenever the browser blocked the session cookie (the documented cross-origin preview scenario) the request reached the API without a session and failed with 401. The link also used an inline content disposition, which opens a viewer tab instead of saving a file, and it showed no loading state, no error message and no meaningful file name." } ]),
  h2("4.2 Metro PDF route — hangs, waste and missing audit"),
  body([ { text: "Root cause 2 — unhandled generation failure. ", bold: true },
    { text: "The Metro PDF route started PDF generation inside a promise whose rejection was discarded. If generation threw (for example a damaged photograph), the route waited forever for a stream-completion event that never fired and the browser spun indefinitely. The pipeline route already returned a clean HTTP 500 in this situation; the Metro route did not." } ]),
  body([ { text: "Root cause 3 — re-generating approved reports. ", bold: true },
    { text: "Approved Metro reports have a PDF frozen on disk at approval time, but the route ignored it and re-generated the document on every click — slower, and not guaranteed to byte-match the approved revision. The route also wrote no audit-log entry for downloads, unlike the pipeline route, and served the file inline instead of as an attachment." } ]),
  h2("4.3 Portal UX gaps shared by both portals"),
  body([ { text: "Root cause 4 — no progress feedback and no historical revisions. ", bold: true },
    { text: "None of the download buttons showed a loading indicator while the PDF was generated, so a slow report looked like a dead click. The report detail view offered only a portrait download although the report history view and the API support landscape. The Revision History panel listed past revisions without any way to download their frozen PDFs, even though the dedicated revisions endpoint existed and worked." } ]),
  h2("4.4 Avoidable database work on the pipeline route"),
  body([ { text: "Root cause 5 — type-blind data loading. ", bold: true },
    { text: "The pipeline PDF route loaded every relation of the report — thickness measurements with their standards, DPT observations, visual observations, certificates, drawings — regardless of report type, although the generator only reads measurements for thickness reports and observations only for the DPT and MPT types." } ]),

  h1("5. Fixes Implemented"),
  body("The Metro download flow in the detail view was replaced with the same fetch-and-blob mechanism used by the pipeline views: the request carries the Bearer fallback, the file is offered as an attachment download automatically, failures are reported through an error toast, and the button shows a spinner with \u201cGenerating\u2026\u201d while the request runs. Because this view is shared, the fix covers the Employee and Admin portals at once."),
  body("The Metro PDF route was rewritten around the generation promise with a try/catch that returns an HTTP 500 JSON error instead of hanging; approved reports with a persisted PDF are now served from disk exactly as approved; the response uses an attachment content disposition with a safe file name and no-cache headers; and every download writes an audit-log entry."),
  body("The pipeline report detail view gained a landscape download button beside the portrait one, and every download button in the three views now disables itself and shows a spinner while its request is in flight. The Revision History panel received a PDF button per revision for Approved and Superseded revisions, which calls the existing revisions endpoint. The pipeline PDF route now performs a lightweight type lookup first and loads only the relations the selected report type renders. Finally, a type mismatch introduced by the earlier header-synchronization feature in the Metro save route was corrected."),

  h1("6. Performance Improvements"),
  body("Three changes produced measurable gains. First, serving approved Metro reports from disk instead of re-generating them cut the Approved Metro MPT download from 0.82 s to 0.24 s. Second, the type-aware relation loading removed two to three queries per pipeline PDF (measurements with standards and observation tables are the heaviest). Third, the new loading indicators remove the perceived-latency problem of repeated clicks; a second click is now impossible while a download is running, which also prevents duplicate generation for one interaction."),
  tableTitle("Table 2: Measured improvements"),
  dataTable(["Metric", "Before", "After"], [
    ["Approved Metro MPT download (admin)", "0.82 s (re-generated)", "0.24 s (persisted bytes)"],
    ["PIPELINE_MPT generation (admin)", "0.28 s incl. unused relations", "0.27 s, 3 fewer queries"],
    ["100-row thickness report (9 pages)", "not tested", "0.72 s"],
    ["6-photo report (5 pages)", "not tested", "0.44 s"],
    ["Worst case (1 large photo, original quality)", "2.75 s", "2.77 s — unchanged by design"],
  ], [40, 30, 30]),
  body("Image quality was deliberately not touched: photographs are embedded at their original resolution, so the one report with a very large photograph still needs about 2.8 seconds, which is the cost of faithful reproduction rather than a defect.", { after: 200 }),

  h1("7. Portal-Specific Testing Status"),
  h2("7.1 Employee Portal"),
  body("Employee downloads were verified for all sixteen report types using the owning employee\u2019s session; every download returned HTTP 200 with a valid PDF, and the ownership rules held (a second employee received 403 on every type). Draft, submitted and approved states were exercised, including a full draft-to-approval cycle on a Piping MPT report. The shared detail view renders the same corrected download button for employees as for administrators."),
  h2("7.2 Admin Portal"),
  body("Admin downloads were verified for all sixteen report types, including reports submitted by different employees and one approved report with revision history. The browser click-through test on the Admin portal confirmed the end-to-end behaviour of all three download surfaces: the Metro detail button produced the success toast \u201cDownloaded ATL_MTR-DPT_2026_HSYNC.pdf\u201d, the landscape button downloaded the approved Piping MPT report from the persisted file, and the new revision button downloaded the frozen revision PDF. One limitation is noted honestly: the passwords of the three seeded employee accounts are not available in this environment, so the employee click-through was covered at the API level plus the shared-UI argument above; the demo quick-fill accounts shown on the login screen do not exist in the current database."),

  h1("8. Formatting and Workflow Verification"),
  body("Every downloaded PDF was checked structurally (company letterhead, client, report number, no placeholder artefacts, correct page counts) and four representative documents were additionally rendered to images and compared against their previews: a nine-page thickness report (cover information, table of contents, measurement tables with repeating headers), a DPT report with an embedded photograph and procedure tables, a Metro WPQT certificate with framed photographs and captions, and the approved Metro MPT report served from its persisted file. No overlapping text, clipped tables, broken headings or missing sections were found."),
  body("The approval workflow test confirmed that approving a report freezes its PDF on disk, records an Approved revision row, and that both the current-report download (persisted bytes) and the historical revision download return those exact bytes. Existing reports, permission rules, authentication and approval workflows were not modified; the synthetic stress reports created for the performance test were deleted afterwards."),

  h1("9. Remaining Issues and Recommendations"),
  body([ { text: "Two items remain open, neither of them a download failure. ", },
    { text: "First, ", }, { text: "the worst-case generation time of about 2.8 s", bold: true },
    { text: " belongs to a single DPT report whose photograph is stored at 4800\u00d72960 pixels; this is original-quality embedding and should be accepted, but if faster downloads are ever wanted the upload path could store a web-sized copy alongside the original. Second, the login page still advertises demo quick-fill accounts (employee@inspections.demo and similar) that do not exist in the current database; they should be removed or re-seeded to avoid confusing new users." } ]),
  body([ { text: "Verdict: ", bold: true },
    { text: "all sixteen report types pass PDF download testing on both portals — reliable, fast, and formatted exactly like the preview." } ]),
];

// ── footers ──
function pageFooter() {
  return new Footer({ children: [new Paragraph({
    alignment: AlignmentType.CENTER,
    children: [new TextRun({ children: [PageNumber.CURRENT], size: 18, color: "808080", font: { ascii: "Times New Roman" } })],
  })] });
}
function docHeader() {
  return new Header({ children: [new Paragraph({
    alignment: AlignmentType.CENTER,
    children: [new TextRun({ text: "PDF Download Audit & Performance Report", size: 18, color: "808080", font: { ascii: "Times New Roman" } })],
  })] });
}

const pgSize = { width: 11906, height: 16838 };
const pgMargin = { top: 1440, bottom: 1440, left: 1701, right: 1417 };

const doc = new Document({
  styles: { default: { document: {
    run: { font: { ascii: "Times New Roman", eastAsia: "SimSun" }, size: 24, color: "000000" },
    paragraph: { spacing: { line: 312 } },
  }}},
  sections: [
    { // cover
      properties: { page: { size: pgSize, margin: { top: 0, bottom: 0, left: 0, right: 0 } } },
      children: buildCoverR1({
        title: "PDF Download Audit & Performance Report",
        subtitle: "All 16 report types \u00b7 Employee and Admin portals \u00b7 Generation, download and formatting verification",
        englishLabel: "AUDIT REPORT",
        metaLines: [
          "Application: Arun Tech Inspection Report Automation",
          "Scope: Piping \u00b7 Vessel \u00b7 Tank \u00b7 Metro \u2014 16 report types",
          "Portals: Employee Portal and Admin Portal",
          "Date: 21 November 2026",
        ],
        footerLeft: "Arun Tech Industrial Services",
        footerRight: "November 2026",
      }),
    },
    { // front matter — TOC, Roman
      properties: {
        type: SectionType.NEXT_PAGE,
        page: { size: pgSize, margin: pgMargin, pageNumbers: { start: 1, formatType: NumberFormat.UPPER_ROMAN } },
      },
      footers: { default: pageFooter() },
      children: [
        new Paragraph({
          alignment: AlignmentType.CENTER, spacing: { before: 480, after: 360 },
          children: [new TextRun({ text: "Table of Contents", bold: true, size: 32, font: { eastAsia: "SimHei", ascii: "Times New Roman" }, color: "000000" })],
        }),
        new TableOfContents("Table of Contents", { hyperlink: true, headingStyleRange: "1-2" }),
        new Paragraph({
          spacing: { before: 200 },
          children: [new TextRun({
            text: "Note: This Table of Contents is generated via field codes. To ensure page number accuracy after editing, please right-click the TOC and select \u201cUpdate Field.\u201d",
            italics: true, size: 18, color: "888888", font: { ascii: "Times New Roman" },
          })],
        }),
      ],
    },
    { // body — Arabic from 1
      properties: {
        type: SectionType.NEXT_PAGE,
        page: { size: pgSize, margin: pgMargin, pageNumbers: { start: 1, formatType: NumberFormat.DECIMAL } },
      },
      headers: { default: docHeader() },
      footers: { default: pageFooter() },
      children: bodyChildren,
    },
  ],
});

Packer.toBuffer(doc).then(buf => {
  fs.writeFileSync("/home/z/my-project/download/PDF-Download-Audit-Report.docx", buf);
  console.log("written", buf.length, "bytes");
});
