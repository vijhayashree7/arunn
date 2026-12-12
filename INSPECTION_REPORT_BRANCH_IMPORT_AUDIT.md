# INSPECTION_REPORT_BRANCH_IMPORT_AUDIT.md

**Import date:** 2026-12-04
**Source repository:** https://github.com/Sheerentaj29/ArunTech.git
**Imported to:** `/home/z/my-project/ArunTech`

---

## ⚠️ Branch-name discrepancy (mandatory disclosure)

The requested branch **`inspection report`** (with a space) **does not exist** in the
remote repository. `git ls-remote --heads origin` returned exactly two branches:

| Remote branch | Head commit |
|---|---|
| **`inspection-report-updates`** | `18eb93efa5550b3840f220829374031dd0dccefb` |
| `main` | `6f21ec03f949eac3f32318b4a345ba6fef43567a` |

The only branch matching "inspection report" is **`inspection-report-updates`**
(hyphenated, suffixed `-updates`). It was used as the **sole source of truth** for
this import. No files were taken from `main` or any other branch. Nothing was mixed
in: `main` was never checked out after clone.

## Selected branch identity

| Property | Value |
|---|---|
| Exact branch name | `inspection-report-updates` |
| Local checkout | `inspection-report-updates` tracking `origin/inspection-report-updates` |
| Latest commit hash | `18eb93efa5550b3840f220829374031dd0dccefb` |
| Commit date | 2026-12-04T15:45:42+05:30 |
| Author | sheeren |
| Commit subject | "Update ArunTech inspection application" |

## File counts

| Metric | Value |
|---|---|
| Files tracked in branch git tree | **1218** |
| Files present on disk after import | **1218** |
| Files failed / missing | **0** |
| `git status` after checkout | clean (no modifications, no deletions) |
| Submodules | none (no `.gitmodules`) |
| Git LFS assets | none (no `.gitattributes` / no LFS pointers) |

Full working tree verified: `git ls-files | wc -l` = 1218 = `find . -type f -not -path './.git/*' | wc -l`,
and `git ls-files -d` (deleted/missing) is empty.

### File-type breakdown (tracked files)

| Type | Count | Type | Count | Type | Count |
|---|---|---|---|---|---|
| .png | 549 | .ts | 125 | .tsx | 79 |
| .py | 182 | .jpg | 75 | .jpeg | 52 |
| .txt | 27 | .sh | 27 | .mjs | 21 |
| .pdf | 19 | .js | 13 | .webp | 8 |
| .bak | 8 | .json | 5 | .md | 4 |
| .svg | 3 | .xlsx | 2 | .sql | 2 |
| .sha256 | 2 | .cjs | 2 | other (env.example, lockfiles, configs…) | 3 |

## Modules restored (all five)

| Module | Evidence |
|---|---|
| **Piping (Pipeline)** | `src/components/views/pipeline-report-form-view.tsx` (559 KB), `pipeline-reports-list-view.tsx`, `pipeline-report-type-selector-view.tsx`, `pipeline-report-detail-view.tsx`, API `src/app/api/pipeline-inspections/**` (30 route files), PDF generator `src/lib/pdf/pipeline-report.ts` |
| **Vessel** | Vessel report types within the pipeline module (`VESSEL_DPT`, `VESSEL_MPT`, `VESSEL_UTM`, `VESSEL_WELD_SCAN`), vessel-thickness API routes, `src/lib/vessel-ut-reference.ts`, `src/lib/vutm-rows.ts` |
| **Tank** | Tank report types (`TANK_DPT`, `TANK_MPT`, `TANK_UTM`, `TANK_WELD_SCAN`), tank snippets `scripts/tank-snippets/` |
| **Metro** | `metro-report-form-view.tsx` (64 KB), `metro-report-form-ui.tsx`, `metro-report-detail-view.tsx`, API `src/app/api/metro-inspections/**` (12 route files), PDF generator `src/lib/pdf/metro-report.ts`, `src/lib/metro-form.ts`, `src/lib/metro-result-columns.ts` |
| **RLA** | `rla-report-form-view.tsx` (47 KB), `rla-report-detail-view.tsx`, API `src/app/api/rla/**`, PDF generator `src/lib/pdf/rla-report.ts`, `src/lib/rla-form.ts`, storage `storage/rla/` |

## Report configurations found

| Configuration source | Count | Detail |
|---|---|---|
| Pipeline-family report types with live data | **12** | `PIPELINE_THICKNESS`, `PIPELINE_DPT`, `PIPELINE_MPT`, `PIPELINE_WELD_SCAN`, `VESSEL_UTM`, `VESSEL_DPT`, `VESSEL_MPT`, `VESSEL_WELD_SCAN`, `TANK_UTM`, `TANK_DPT`, `TANK_MPT`, `TANK_WELD_SCAN` |
| Metro report types with live data | **4** | `METRO_DPT`, `METRO_MPT`, `METRO_UT`, `METRO_WPQT` |
| RLA report types with live data | **1** | `RLA_FIRST_PAGE` |
| **Total distinct report types** | **17** | All restored as-is; no generic replacements |
| Pipeline inspection records | 100 | real, dated Oct–Dec 2026 |
| Metro inspection records | 31 | with 30 photos, 3 revisions |
| RLA assessment records | 3 | with form state |
| PDF generators (page-by-page editors) | 3 | pipeline-report.ts, metro-report.ts, rla-report.ts |

## Client configurations found

| Metric | Value |
|---|---|
| Client records in database | **76** (Aarti Industries, Atul Ltd, BPCL, Blue Star, Coromandel, Grasim, Hindustan Zinc, …) |
| Plants | 76 |
| Client logo mapping entries | 54 verified mappings in `src/lib/client-logo-mapping.ts` |
| Logo assets in `storage/logos/` | 63 files |
| Logo assets in `upload/` | 105 files (logos + source documents) |
| Inspection certificates | 72 records; 119 files in `storage/certificates/` |
| Engineering drawings | 19 records + 19 revisions; 19 files in `storage/drawings/` |
| Inspection photographs | 222 records; 373 files in `storage/photos/` |
| Approved/generated PDFs | 9 files in `storage/pdfs/` + `db/approved-pdfs/` |
| Pipe standards | 80 (ASME B36.10M / B36.19M reference rows) |
| Component types | 6 |
| Users | 12 (1 admin: `admin@inspections.demo`, 11 employees) |
| Audit log entries | 4095 |

## Database and storage availability

| Item | Status |
|---|---|
| SQLite database `db/custom.db` | ✅ **Present in branch** — 2,220,032 bytes, populated, `PRAGMA integrity_check = ok`, 0 foreign-key violations, 22 application tables |
| Prisma schema | ✅ `prisma/schema.prisma` (66 KB, SQLite provider) |
| Migrations | ✅ `prisma/migrations/0001_initial_schema.sql`, `0002_immutable_approved_revisions.sql` (historical reference dumps; per README they are **not** applied to the SQLite DB) |
| Seed scripts | ✅ `prisma/schema.prisma.sqlite.bak`, `db/custom.db.before_reportType.bak` |
| Database backups | ✅ `db/backups/` — 6 files incl. `latest.bak` + sha256 checksums |
| Uploaded drawings / photos / certificates / logos / PDFs / RLA assets | ✅ All present in `storage/` (592 files) and `upload/` (105 files) — **tracked in git, nothing missing** |
| Generated Prisma client | ✅ Regenerated post-import (`prisma generate`, v6.19.2) |

**No data was invented, no empty replacement DB was created, no existing data was
deleted or overwritten.** The shipped populated database is used exactly as committed.

## Prior corrections preserved (verified present in branch code)

| Correction | Verified at |
|---|---|
| Calibri font for table sections | `src/lib/pdf/pipeline-report.ts:89-90`, `metro-report.ts:75-82`, `rla-report.ts:115-117` (Carlito metric-compatible TTFs at `/usr/share/fonts/truetype/english/`, confirmed installed in this environment) |
| 12 pt table content / darker text | `src/lib/pdf/pipeline-report.ts` `FONT_SIZE_BODY` constants, e.g. line 2563 |
| Separate Observation and Result columns | `pipeline-report.ts` lines 2766/3408/4075/4302 (DPT/MPT/UTM/Weld-scan observation tables) |
| Accepted / Rejected result styling | `pipeline-report.ts` lines 2778, 3420, 4086, 4314 (`resStyle`) |
| Rich-text justification | `src/components/rich-text.tsx` shared editor used by all report forms |
| Drawing captions above drawings, editable captions, one drawing per page | `pipeline-report.ts` lines 230-232, 1057, 1566-1605 |
| Client logo mapping | `src/lib/client-logo-mapping.ts` (54 verified mappings, single source of truth) |
| Sign-off / approval workflow / PDF header-footer-page numbers | `pipeline-report.ts`, `metro-report.ts`, `rla-report.ts`; approve/revise/return/override/submit API routes |
| Full change history | `worklog.md` (495 lines, Tasks 1→n) and `docs/CHANGES-export.md` |

## Import failures

**None.** 1218/1218 tracked files imported; 0 failed.

## Environment setup performed (Phase 8)

1. `npm install` — exit code 0 (Node v24.23.0, npm 11.21.3)
2. `.env` created from `.env.example` with `DATABASE_URL="file:/home/z/my-project/ArunTech/db/custom.db"` (not tracked by git; no secrets involved)
3. `npx prisma generate` — Prisma Client v6.19.2 generated
4. **No migrations were run** (per README: shipped DB is already live; `prisma migrate reset` would delete data)
5. Known limitation (documented in README): production `npm run build` fails a pre-existing TypeScript check due to legacy experiment code; **development mode (`npm run dev`) is fully functional** and is the supported runtime.

## Legacy upload-path compatibility fix (Phase 9 finding)

The shipped database stores **absolute** file paths for uploaded assets
(`/home/z/my-project/storage/...`, `/home/z/my-project/db/approved-pdfs/...`) —
documented in the project README ("the database stores absolute file paths for
uploaded assets"). Because this checkout lives at `/home/z/my-project/ArunTech`,
those legacy rows would not resolve. **Fix applied without touching any data:**

```
/home/z/my-project/storage  → symlink to /home/z/my-project/ArunTech/storage
/home/z/my-project/db       → symlink to /home/z/my-project/ArunTech/db
```

Verification: 376 legacy asset paths now resolve on disk (the only non-resolving
values are 14 empty strings in `PipelineInspection.primaryPhotoPath` = reports
with no primary photo, which is legitimate data). The Coromandel client logo and
report 433U's primary photo (1920×1080 PNG) were confirmed loading in the live UI
after the fix. If you move the project elsewhere, recreate these two symlinks (or
keep `storage/` + `db/` at the same relative location and update the two links).

## Live-application verification (Phase 9 evidence)

| Check | Result |
|---|---|
| `next dev` on port 3000 | ✅ Ready, 0 errors in server log |
| Login `admin@inspections.demo` / `admin123` | ✅ ADMIN session |
| Admin Dashboard | ✅ Real KPIs: 100 reports, 1 pending approval, 2 approved, 5 employees |
| Report History | ✅ Real table: Metro MPT/UT/DPT/WPQT, Vessel UT Thickness, Tank Weld Scan…, status filter, client filter, search |
| New Inspection Report type selector | ✅ All five equipment types: **Piping, Vessel, Tank, Metro, RLA** |
| Metro MPT report `ATL/MTR-MPT/2026/001` detail | ✅ A4 preview identical to PDF, revision history (Rev 1 Approved), Download PDF + Revise buttons |
| Vessel UT Thickness report `433U` edit form | ✅ 3-step wizard, Coromandel client + plant, ASME standard dropdowns, attached drawings, primary photo loads |
| Clients & Plants | ✅ 76 clients with plants (Coromandel: 18 plants, BPCL: 3…) |
| Employees | ✅ 12 users, roles, activate/deactivate |
| Audit Log | ✅ 4103 entries, live-updating |
| PDF export APIs | ✅ Pipeline (TANK_UTM): 6-page PDF incl. drawings; Metro: 2-page PDF; RLA: 4-page PDF |
| 11 core API endpoints | ✅ all HTTP 200 with branch data |

## RLA page-by-page wizard — verification log (2026-12-04, later session)

The RLA module's page-by-page wizard (branch `inspection-report-updates` code,
files `src/lib/rla-form.ts`, `src/components/views/rla-report-form-view.tsx`,
`src/lib/pdf/rla-report.ts`) was verified live against the requested spec:

| Requirement | Live result |
|---|---|
| Circular page indicator (amber current / ✓ completed / grey upcoming) | ✅ identical style to Piping/Vessel/Tank indicator (same classes, `pipeline-report-form-view.tsx:4861-4872`) |
| One page visible at a time, Previous / Save & Next on every page | ✅ verified pages 1→8→9 with browser automation |
| Page 1 Cover: logos, centered company name + title, main image, 3-column sign-off, page number — NO metadata table | ✅ PDF page 1 (pdftotext) + editor page 1 |
| Page 2 TOC auto-generated, names left / numbers right | ✅ editor preview + PDF; numbers are exact (two-pass generation) |
| Page 3 Result / Observation and Summary (rich text w/ toolbar) + Remanent Life Summary reserved table area | ✅ saved rich text round-trips to the PDF |
| Page 4 seven calc subheadings, exact order, headings only, individually excludable | ✅ PDF page 4 lists all seven in order |
| Page 5+ one drawing per page, heading ABOVE, caption BELOW, auto "Drawing N", editable | ✅ caption typed in the browser appeared in the PDF under Drawing 1 |
| Save before navigating; data survives navigation, refresh, reopen | ✅ caption survived Previous/forward round-trip AND a full page reload + draft reopen |
| Remove (−) keeps data, restore panel, renumbering updates TOC | ✅ removed Drawing 2 → following drawings renumbered, page count 9→8; restored → 9. Excluding "Result" → TOC renumbered and heading left the PDF; restore brought both back |
| PDF page order = editor page order; TOC numbers = actual pages | ✅ TOC: 3/3/3/4/5/6/7 matched pdftotext pages exactly; 7 pages (2 drawings were empty placeholders — not printed, same rule in editor TOC) |

### Fix applied this session — RLA upload route legacy paths

`src/app/api/rla/[id]/upload/route.ts` rejected the database's legacy absolute
asset paths (`/home/z/my-project/storage/rla/...`) because it prefix-matched
against the new checkout root (`/home/z/my-project/ArunTech/storage/rla`).
Replaced the 4 strict `startsWith` guards with a symlink-aware
`insideRlaStorage()` containment check (`realpathSync`-based): legacy paths
resolve through the workspace compatibility symlinks again (main image +
drawing previews verified HTTP 200), while traversal attempts (`.../../../db/custom.db`,
`/etc/passwd`) still return 404.

### Fix applied this session — form header client name

The editor header lost the client name after every save (the PUT response does
not include the client relation). `saveAll` now preserves the loaded client —
verified in the browser: the header still reads "Client: Anga Furniture" after Save.

## Combined NDT report (Vessel) — UT + Weld Scan + MPT + DPT in one report (2026-12-04)

New report type **VESSEL_COMBINED** ("Combined NDT Report") composing the four
EXISTING Vessel sections — no section was redesigned, rewritten or simplified;
the Vessel module's own implementations are reused verbatim.

### Interpretation of the requested section list

The Vessel reports implement, per NDT method: (a) the method's parameter /
probe / testing-details TABLE components and (b) the method's IMAGE upload
section (photo gallery). The requested list maps onto them directly:

| Requested section | Reused Vessel implementation |
|---|---|
| 1. UT Table | VESSEL_UTM body (parameters + probe grid + UT Thickness Measurement Readings) — `renderVesselUtmBody()` |
| 1. UTMS | the Vessel image-gallery component, heading "UTMS", photo pool `UT` |
| 2. Weld Scan Table | VESSEL_WELD_SCAN body — `renderVesselWeldScanBody()` |
| 2. Weld Scan MS | same gallery, heading "Weld Scan MS", pool `WELD_SCAN` |
| 3. MPT Table | VESSEL_MPT body — `renderVesselMptBody()` |
| 3. MPT MS | same gallery (DPT-variant cells like VESSEL_MPT), heading "MPT MS", pool `MPT` |
| 4. DPT Table | VESSEL_DPT body — `renderVesselDptBody()` |
| 4. DPT Photograph | same gallery (DPT variant), heading "DPT Photograph", pool `DPT` |

### How reuse was achieved without touching the Vessel behaviour

- `src/lib/pdf/pipeline-report.ts`: the four Vessel branch bodies were moved
  VERBATIM into local functions (`renderVesselDptBody/MptBody/WeldScanBody/
  UtmBody`) and their branches now simply call them — byte-identical output
  for every existing type (regression-checked: the VESSEL_UTM PDF exported
  before the refactor and after are textually identical; a 12-photo
  PIPELINE_DPT still renders its gallery correctly).
- The shared photo gallery was likewise wrapped into `renderPhotosGallery(
  photos, heading, dptVariant)`; non-combined types call it once exactly as
  before, the combined type calls it once per method.
- New branch `reportType === "VESSEL_COMBINED"` renders UT → UTMS →
  Weld Scan → Weld Scan MS → MPT → MPT MS → DPT → DPT Photograph, in order.
- `pipeline-report-form-view.tsx`: the four Vessel Step-2 blocks were moved
  verbatim into the client-specified order (they were mutually exclusive per
  type, so existing types are unaffected) and their gating now also matches
  VESSEL_COMBINED; the three non-final blocks hide their nav bar for the
  combined type so Step 2 keeps a single footer. Step 3 renders FOUR
  per-method image sections (new `MethodPhotoSection` — same upload UI as
  the shared Photographs pool) instead of the single shared pool.
- Photos: `POST /photos` accepts an optional `category` (whitelist
  INSPECTION/UT/WELD_SCAN/MPT/DPT, case-insensitive, default INSPECTION);
  `GET /photos` accepts `?category=` (default INSPECTION — existing callers
  unchanged). The PDF partition keeps unclassified photos in the last
  gallery so nothing is ever dropped.

### Verified live (browser + pdftotext)

- Selector: Vessel → "Combined NDT Report" card → orientation step (UT needs
  it) → Step 1 with the vessel MOC picker + ASME Sec. VIII App. 12 standard.
- Step 2 renders the four methods in the exact order with ONE nav bar.
- Step 3 renders UTMS / Weld Scan MS / MPT MS / DPT Photograph sections; one
  test image uploaded per category appears in its own section.
- Exported PDF (10 pages): TOC lists 1-7 with every subsection in the exact
  client order; EVERY TOC page number matches the actual page (2.→3, 4.→4,
  4.1 UTMS→5, 5.→5, 5.4 Weld Scan MS→7, 6.4 MPT MS→8, 7.3→9, 7.4 DPT
  Photograph→10). Page 5 visually confirmed: vessel header, UTMS gallery
  cell with Figure 1, then the Weld Scan parameter table in the original
  vessel layout.

### Fixes applied for the combined report (benefit all types)

- `photos/route.ts`: file names are built from a SANITIZED report number —
  numbers with slashes (e.g. ATL/COMB/2026/001) previously crashed the
  upload with ENOENT (latent pre-existing bug, now fixed).
- `photos/route.ts`: category parsing is case-insensitive.

## Vacuum Box Testing (VBT) — sixth report module (2026-12-04)

New independent **VBT module** built from the client's attached reference
"Tank Vacuum Box Test Report – May 2025" (converted and studied page by
page). The Piping / Vessel / Tank / Metro / RLA modules are untouched —
regression-checked after implementation: the Vessel UT PDF and the 12-photo
Piping DPT PDF export byte-identically to their pre-VBT baselines.

### Storage (independent, Metro-pattern)

- `VbtInspection` — identity + workflow columns only (reportNumber unique
  per client, client/plant/location, inspectionDate, status/revision,
  inspector, approval + return tracking, pdfPath). ALL report content lives
  in the `formState` JSON column.
- `VbtPhoto` — image pools by category: DRAWING (tank bottom plate drawing,
  single, re-upload replaces), INSPECTION (photographs gallery),
  CERTIFICATE (calibration certificates), SIGN_PREPARED / SIGN_REVIEWED /
  SIGN_APPROVED (cover signature scans, single each).
- Schema pushed with `prisma db push`; client regenerated.

### Content model (src/lib/vbt-form.ts)

- Cover: tank block (name / TANK NO. / UNIT) + 3 signatories
  (name / designation / date + optional signature scan).
- 1. TEST RESULTS and 2. OBSERVATIONS — rich text (RT1), same editor and
  PDF engine as the Piping/Vessel/Tank narratives (justified, bold/highlight
  preserved).
- 3. TEST PARAMETERS — joint/weld rows (location + Type of Joint + Type of
  Weld dropdowns, addable) and the fixed rows from the reference: Type of
  Vacuum Box Used, Test Pressure, Test Medium, Test Surface Temperature,
  Duration of Test, Vacuum Box Flat/Corner serial + calibration due,
  Pressure Gauge serial + calibration due, Acceptance Criteria (dropdowns
  with Custom entry where selectable).
- 4. TANK TECHNICAL DETAILS — all 14 fields from page 4.
- 5. REFERENCE STANDARDS — the reference's seven standards prefilled
  (ASME V, API Std. 650/620/653, EEMUA Std. 154/159, QF 71085) with their
  descriptions; rows editable and addable.
- 6. LIST OF INSPECTION ACTIVITIES — Visual Inspection + Vacuum Box Test
  prefilled; rows editable and addable.
- No inspection values are prefilled anywhere — every field starts empty.

### Editor (vbt-report-form-view.tsx)

3-step wizard with the same navigation pattern as the other families:
Step 1 Report Details (client/plant/location, report no, inspection date,
tank block, sign-off with signature uploads) → Step 2 Inspection Content
(rich text + both tables + standards + activities) → Step 3 Attachments
(drawing upload/replace/remove, photograph grid with captions, certificate
grid) → Review Report. Save & Next persists before every transition; saved
reports reload fully; photos upload through /api/vbt/[id]/photos.

### PDF (src/lib/pdf/vbt-report.ts) — faithful to the reference

- A4 portrait; red-bordered cover bands (logo | client block | client logo;
  report no | inspection date; tank block; title "TANK BOTTOM PLATE WELD
  INSPECTION BY VACUUM BOX TESTING (VBT) / INSPECTION REPORT"); 4-column
  sign-off table with blue values; document-property footer.
- Every body page carries the reference's two-row header band with
  "Page N of M" in the top-right cell (two-pass generation, exact totals).
- TABLE OF CONTENTS on its own page (page 2) — 9 sections, dot leaders,
  EXACT page numbers (verified automatically: every claimed number equals
  the page the heading actually prints on).
- Body sections in the reference's order and layout: justified rich text;
  the 4-column Test Parameters table with grouped location rows (Sketch
  Plates / Annular Plates merged under one "Test Locations" label, Corner
  Joint row separate — exactly the reference's cell spans); Tank Technical
  Details and Reference Standards as narrower 2-column tables; bulleted
  activities; drawing fitted full-width with aspect preserved (kept on the
  same page as its heading); photographs in a bordered 2×3 grid (6 per
  page, aspect preserved); one certificate per page.

### API (independent, /api/vbt/*)

list/create, read/update/delete, photos (list/upload/delete/caption,
category pools, sanitized filenames), actions (submit / approve with PDF
frozen to disk / return with mandatory comments / revise), PDF download
(serves the frozen bytes for Approved reports). Same permission model as
the other families (employees own their reports, admins everything).

### Verified live

- Report ATL/VBT/CIL-VZG/MAY-2025/01 created through the selector
  (VBT card → Vacuum Box Testing (VBT)), Step 1 saved, Step 2 filled
  (5 joint/weld rows, parameters, technical details, standards, results),
  drawing + 2 photographs + 1 certificate uploaded per category.
- Exported PDF: 6 pages; ToC 1-9 all EXACT; cover visually matches the
  reference (logos, red bands, blue tank block, sign-off); page 3 matches
  the reference's Test Parameters + Tank Technical Details tables; photos
  grid and certificate pages verified.
- Workflow: submit → approve (PDF frozen) → revise → return all exercised;
  invalid transitions correctly rejected.
- Selector shows the VBT category + module card; list view shows VBT rows
  ("VBT" badge); detail view renders the pdf.js preview identical to the
  download.

### Notes

- Observation (not touched — existing-module preservation): the RLA actions
  route re-reads `req.json()` after the POST handler already consumed it;
  if a body stream can only be read once in this Next version, that second
  read fails silently. The new VBT actions route reads the body once and
  passes it through, which is the safe pattern.
