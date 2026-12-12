# Project Changes — Applicable Standards (Rounds 1–3) + MPT Form Overhaul (Round 4)

Source spec: shared chat `chat.z.ai/s/b02c37d1-66e7-4996-a340-d3beeb1e97fd` (its sandbox edits never
landed in this project — the hardcoded 9-row standards table and the Examination Standard dropdown
were still present here). The chat's final state (round 3 + round 4) is now implemented and verified
in this codebase.

## Round 1–3 — Asset-specific Applicable Standards (final state)

### Form (`src/components/views/pipeline-report-form-view.tsx`)
- **Applicable Standard dropdown**: exactly **two predefined options** per asset category +
  inspection method — the governing procedure code **and** the ASME Sec-V article — plus
  **"Custom / Other"**, which reveals a text input stored verbatim. Driven by `APPLICABLE_STANDARDS`
  (Piping → ASME B31.3 / Vessel → ASME Sec. VIII Div. 1 / Tank → API 650, with the correct Sec-V
  article per examination). No cross-category leakage; the wording adapts per report type.
- **Examination Standard completely removed**: dropdown deleted from the Report Header form, field
  removed from form state, defaults and edit-load mapping; nothing replaced it.
- `DptSelectControl` gained a `customLabel` prop ("Custom / Other" where required, "Custom" elsewhere).

### API (`src/app/api/pipeline-inspections/route.ts`, `[id]/route.ts`)
- POST never writes `examinationStandard` (null for new reports); PUT ignores any client-sent value
  and keeps the stored value (legacy rows retain their DB data but nothing displays it).

### First page (`src/lib/report-frontpage.ts`)
- The Applicable Standard cell prints only the selected value + edition — e.g.
  `ASME B31.3, 344.4.1 (2018 edition)`, custom text verbatim. No examination standard appended.

### Final PDF (`src/lib/pdf/pipeline-report.ts`)
- The entire hardcoded **"N. Applicable Standards"** section (9-row, 3-column table + its
  Table-of-Contents entry) was **deleted** for every report type. Section numbering is dynamic, so
  the following sections renumber automatically (verified in TOC + body).
- No Examination column anywhere.

## Round 4 — MPT form overhaul (Piping / Vessel / Tank)

### Data layer
- `prisma/schema.prisma`: +10 columns — `TypeOfInstrument`, `TypeOfMagnetization` for all three MPT
  field sets (`mpt*`, `vmpt*`, `tmpt*`) and the piping consumable Make / Product split
  (`mptWhiteContrastMake/Product`, `mptInkMake/Product`). Pushed with `prisma db push`; legacy
  Lot/Expiry columns kept for old records. POST/PUT routes accept and round-trip all new fields.

### Form — one shared parameter block
- New shared `MptParamRows` helper renders **all three** MPT parameter tables from a single source
  (labels, options, units, conditionals cannot drift apart). Vessel and Tank's near-duplicate
  hand-written blocks replaced, not duplicated; Piping's flat text-input table restructured into the
  same subsections (Surface & Preparation / Equipment Details / Testing Method / Testing Timing).
- Fields (every dropdown carries "Custom / Other"):
  Surface Preparation (Grinding / Wire Brushing / Buffing) · Surface Temperature (numeric, °C) ·
  Method of Pre-cleaning (Solvent Cleaning / Solvent Wipe / Degreasing) · Post Cleaning (Solvent
  Wipe / Water Wash / Dry Wipe) · **Type of Instrument** (Electromagnetic Yoke / Permanent Magnet
  Yoke / Magnetic Prod) · Instrument Serial No. (text) · **Type of Magnetization** (AC / DC / HWDC /
  Permanent Magnet) · **Yoke Lifting Capacity** ("AC Yoke – 4.5 kg" / "DC Yoke – 18.1 kg", shown
  only for the Electromagnetic Yoke) · Pole Spacing (numeric, mm) · MPT Method (Dry / Wet / Wet
  Fluorescent) · Type of Current (AC / DC / HWDC / Not Applicable) · Contrast Medium (White
  Contrast / Black Background) · Method of Applying White Contrast (Spray / Brush) · Magnetic
  Medium (Wet Magnetic Particle Suspension / Dry Magnetic Powder / Fluorescent Magnetic Particles) ·
  Method of Applying Magnetic Medium (Spray / Flow Application) · Development / Interpretation Time
  (numeric, minutes) · Lighting Equipment (500 lux / 1000 lux, free entry preserved).
- Conditional logic: picking Magnetic Prod / Permanent Magnet Yoke removes the capacity row; picking
  Permanent Magnet Yoke auto-suggests "Not Applicable" for Type of Current (never overwrites typed
  custom text).
- **Consumable Details**: 3-column table (Consumable | Make | Product / Description) with rows
  "White Contrast" and "Wet Magnetic Particle Ink / Suspension" — **Lot Number and Expiry Date
  removed** from the form for all three assets (Piping's two single text fields split into the same
  Make / Product table).

### Final PDF
- MPT parameter sections render the new rows with units (°C / mm / minutes), correct terminology,
  the conditional capacity row, and **skip empty fields** instead of printing "—" filler rows.
- Consumables render as the 3-column table without Lot/Expiry; the long second-row label wraps
  across two lines with adaptive row height. Piping keeps a fallback to legacy combined text.
- "Lightning Equipment" typo fixed; piping labels aligned with the other assets.

## Verification (all live against the running app)

| Check | Result |
|---|---|
| Piping DPT PDF: front page `ASME B31.3, 344.4.1 (2018 edition)`; no standards table / Governing Code / Examination Standard / cross-category codes | ✅ |
| Vessel DPT with the Sec-V article picked: `ASME Sec-V, Art. 6 (2021 edition)`; no B31.3 / API 650 | ✅ |
| Tank DPT custom: `Client Standard ABC-123 (Rev. 2) (2019 edition)` verbatim | ✅ |
| MPT piping PDF: Type of Instrument / Magnetization / capacity / units / consumables present; no Lot Number, Expiry Date, "Lightning" | ✅ |
| MPT vessel (Permanent Magnet Yoke): capacity row absent; "Not Applicable" current | ✅ |
| MPT tank (Magnetic Prod + custom entries): capacity absent, custom text verbatim | ✅ |
| PUT round-trip: all new fields retained; `examinationStandard` stays null | ✅ |
| Form browser check: dropdown = 2 predefined + Custom / Other; no Examination Standard label anywhere; conditional hides/shows the capacity row live | ✅ |
| TypeScript: touched files compile clean (remaining errors are pre-existing equipment-module debris, confirmed unchanged) | ✅ |

## Preview package (`download/preview/`)

Sample PDFs: `std-piping-dpt.pdf`, `std-vessel-dpt-article.pdf`, `std-tank-dpt-custom.pdf`,
`mpt-piping.pdf`, `mpt-vessel.pdf`, `mpt-tank.pdf` — with front-page and key-page images.

Form screenshots: `form-piping-dpt-dropdown.png` (2 options + Custom / Other, no Examination
Standard), `form-custom-other.png` (revealed text input), `form-mpt-vessel-conditional.png`
(capacity hidden for Permanent Magnet Yoke), `form-mpt-vessel-capacity-shown.png` (capacity shown
for Electromagnetic Yoke), `form-mpt-consumables.png` (3-column consumables, no Lot/Expiry).

The six verification drafts (search "S9523" in Report History) are kept for hands-on review.

---

# Round 2 — DPT fixes (Vessel / Tank front page, No. of Joints, Weld Dimension mm, Coromandel)

## 1–2. Vessel DPT & Tank DPT — conditional first-page details layout
- **WITH inspection photos**: 4-column key-value grid (Label | Value | Label | Value) —
  Report No. / Date, Client / Location, Plant Name / Unit Name, Equipment Description /
  Equipment Identification No., MOC / Applicable Standard, Inspector.
- **WITHOUT photos**: the vertically arranged 2-column Label | Value table.
- Both layouts render EVERY report field (empty ones as "—") — switching layouts never
  loses information, including the Inspector row. Table fills the page width with even
  row growth and clean borders, consistent with the existing design.
- Implemented in `src/lib/pdf/pipeline-report.ts` (the report preview is the rendered
  PDF, so form preview and download are always identical). MPT / UT / Weld Scan front
  pages are untouched.

## 3. Coromandel client restored
- Created **Coromandel International Limited** via the clients API (audit-trailed,
  uniqueness-checked) and attached its existing logo
  (`storage/logos/clients/Coromandel International Limited.png`).
- Verified: exactly one Coromandel row, no other clients modified, and it appears in the
  client selection dropdown (screenshot `preview/dpt/coromandel-in-dropdown.png`).

## 4. No. of Joints — all DPT categories (Piping, Vessel, Tank)
- Heading is exactly "No. of Joints" in form and PDF.
- Numeric-only entry (`NumericTextInput` sanitizes typing — letters cannot be entered),
  text placeholder removed from all three DPT tables.
- API guard in the DPT-observation POST/PUT routes: values that are not plain numbers
  are rejected to null, so invalid text can never be saved (legacy data untouched).
- Verified: "abc joints" → null via POST and PUT; numeric 16 saved and displayed in the
  downloaded PDF.

## 5. Weld Dimension — mm unit consistency (all DPT)
- Form: Vessel and Tank DPT Weld Dimension switched from free text ("e.g. 150 mm dia") to
  the numeric input with the mm suffix — identical to Piping.
- PDF: the shared DPT results table header now reads **Weld Dimension (mm)** (same pattern
  as "Size of Indication (mm)"); values print bare, and a legacy trailing "mm" in stored
  values is stripped so the unit never doubles up.

## Verification (live, all combos)
| Check | Result |
|---|---|
| Vessel DPT with photos: 4-col grid, all 11 fields, Report No. + Date paired on one row | ✅ |
| Vessel DPT without photos: 2-col vertical, all 11 fields incl. Inspector, no lost rows | ✅ |
| Tank DPT with photos / without photos: same two layouts verified | ✅ |
| Piping DPT: joints numeric-only (POST + PUT guards), 16 displayed in PDF | ✅ |
| PDF header "Weld Dimension (mm)" with bare values (no "150 mm" duplication) | ✅ |
| Coromandel: single client, logo attached, visible in dropdown | ✅ |
| TypeScript: touched files compile clean (pre-existing equipment-module errors unchanged) | ✅ |

Preview files: `download/preview/dpt/` — `vessel-dpt-with-photo.pdf`, `vessel-dpt-no-photo.pdf`,
`tank-dpt-with-photo.pdf`, `tank-dpt-no-photo.pdf`, `piping-dpt.pdf`, plus page images
(`page1-with-photo-1.png`, `page1-no-photo-1.png`, `page4-piping-results-4.png`) and the dropdown screenshot.
The five DPT review drafts (search "D5489" in Report History) are kept for hands-on review.

---

# Round 3 — MPT form/PDF fixes (Piping, Vessel, Tank) + Coromandel plant restoration

## 1–2. Duplicate "Testing Timing & Interpretation" section removed (Vessel MPT form)
- The vessel MPT form rendered the shared parameter rows (which already end with the
  Testing Timing & Interpretation group) AND an explicit second copy of the same heading
  and fields. The duplicate block was removed — Development Time, Interpretation Time and
  Lighting Equipment now appear exactly once, in one continuous table (matching the
  reference screenshot), bound to the same saved values so no data changes.
- Piping and Tank MPT forms were already clean; the PDFs never duplicated the section
  (verified: each of the three timing labels appears exactly once per PDF).

## 3. No. of Joints — numeric-only everywhere (DPT + MPT, Piping/Vessel/Tank)
- All six joints inputs (3 DPT + 3 MPT) use the numeric-only input — letters/symbols
  cannot be typed; no unit suffix on the field (it is a count, not a measurement); the
  PDF header stays exactly "No. of Joints" (never "(mm)").
- New server-side guard: the JSON row columns (vmptRows / tmptRows / tdptObservationRows)
  and the observation API reject any non-numeric joints value to null — verified live
  ("abc joints", "12 welds", "16 welds", "no joints" → null; numbers save and print).
- Admin review/edit uses the same editor (verified live by opening a draft via Edit);
  the review preview is the rendered PDF (verified).

## MPT consistency (all three categories)
- Added the "Instrument / Calibration Date" row to Vessel and Tank MPT (form + PDF),
  matching Piping; new nullable `tmptCalibrationDate` column (non-destructive push).
- Added the missing "Weld Dimension (mm)" header column to the five findings tables whose
  rows had the cell but no <th> (Piping/Vessel/Tank DPT + Vessel/Tank MPT) — tables are
  now aligned; Vessel/Tank MPT Weld Dimension cells converted to the mm-suffix numeric
  input; the MPT PDFs print "Weld Dimension (mm)" with legacy "mm" suffixes stripped.

## 4. Coromandel client + Plant Location restored
- Client renamed to the exact historical name **COROMANDEL INTERNATIONAL LIMITED**
  (the form's new-report default matches this), industry "Fertilizers & Agrochemicals",
  logo kept. Single Coromandel row — no duplicates.
- **18 plants restored** from the pre-cleanup backup (DEMO markers stripped):
  Visakhapatnam, Kakinada, Ennore Fertilizer Unit, Ranipet, Thyagavalli, Ankleshwar,
  Dahej, Sarigam, Nandesari, Jammu, Udaipur, Kota, Nimrani, Hospet/Munirabad,
  Raebareli, Pali, Cuddalore, Ennore — each with its location/address.
- Verified live: a new report defaults to COROMANDEL + "Ennore Fertilizer Unit · Chennai",
  the selection saves, and the PDF front page shows the client name, Plant Name and
  Location. No other clients or plants were touched (76 clients total).

## Verification (27/27 live checks + browser form checks)
| Check | Result |
|---|---|
| Vessel MPT form: 1 timing heading, each field once, saved values load | ✅ (browser) |
| Tank MPT form: same + Instrument / Calibration Date row | ✅ (browser) |
| All three MPT PDFs: timing fields exactly once, calibration row present | ✅ |
| Joints: numeric saved, text rejected (vessel/tank JSON + piping API + tank DPT JSON) | ✅ |
| "Weld Dimension (mm)" headers, no doubled units | ✅ |
| Coromandel: single client, 18 plants, Ennore default, PDF front page correct | ✅ |
| Existing reports + clients intact (S9523/D5489 batches untouched) | ✅ |
| TypeScript: changed files compile clean (24 pre-existing equipment errors unchanged) | ✅ |

Preview files in `download/preview/mpt/`: vessel-mpt.pdf, tank-mpt.pdf, piping-mpt.pdf,
tank-dpt.pdf, coromandel-mpt.pdf, vessel-mpt-form-fixed.png (fixed form section),
vmpt-p3-top.png (PDF parameters table), coro-front-1.png (Coromandel front page).
Review drafts kept: search "M5071" in Report History.

---

# Round 4 — Pipeline report formatting (DPT, MPT, Weld Scan, UT)

## 4. Header titles — redundant "Pipeline"/"Piping" removed
- Third header line is now the inspection title only (line 2 already says
  "Process Piping"): **Dye Penetrant Testing Report**, **Magnetic Particle
  Testing Report**, **Weld Scan Report**, **Ultrasonic Testing Report**
  (also Visual Inspection Report / Condition Assessment Report). One shared
  title source (`report-frontpage.ts`) drives the PDF, the front-page
  preview and the app detail view, so all surfaces stay identical.

## 3. Black bar in descriptive sections — root cause fixed
- **Cause:** the rich-text editor accepted ANY pasted `background-color` /
  text `color` from HTML (the toolbar palette cannot produce these). A pasted
  dark highlight stored `h:"#000000"`, and the PDF painted it as a solid
  black bar behind black text — the text was invisible. Same corruption
  rendered in the on-screen preview.
- **Fix (no overlay):** dark highlights (luminance < 0.5) and near-white text
  colours are now rejected at every layer — editor paste, stored-data parse
  (preview + editor) and PDF parse — plus a renderer-side guard. Existing
  corrupted reports render their text normally again (verified with a stored
  `#000000` highlight + `#FFFFFF` text colour: everything readable).

## 1–2. Spacing / fonts
- Descriptive sections (Inspection Description, Summary, Results, Conclusion)
  already render through the shared 12 pt path used by Vessel/Tank — verified
  on rendered pages (12 pt body, consistent heading gaps, left-aligned).
- **Tables → 10 pt** in the pipeline branches: MPT procedure (rows 18 → 22 pt
  like DPT), MPT consumables + results, Weld Scan multi-col tables (6 → 10)
  and scanning grid (7 → 10, shrink-floor adapts), UT thickness header
  (7.5 → 10) and rows (8 → 10). DPT tables already used the 10 pt
  DPT_TABLE_FONT. Column widths rebalanced so nothing wraps mid-word or
  truncates: UT portrait columns, MPT results columns (which overflowed the
  portrait page even before), DPT "Size of Indication" column.
- Fixed a real overlap bug: UT thickness rows drew 28 pt cells while the
  layout advanced 22 pt in portrait — rows now use the caller's height
  (22 pt portrait / 28 pt landscape).

## 5. Figures — vessel/tank formatting + automatic FIGURE numbering
- Pipeline photo cells now use the Tank/Vessel combined bordered box (caption
  strip + photograph in ONE border, aspect ratio preserved via fit).
- Filename fallbacks removed. Manual caption → "Figure N: <caption>";
  empty caption → automatic sequential "FIGURE N". Numbering spans the whole
  report: the front-page primary photo is FIGURE 1 (also drawn in the
  combined box now), gallery photos continue 2, 3, …

## 6. Verification
- 9/9 live checks: titles (line-aware) for all four types, corrupted-highlight
  text readable in the PDF, figure captions + no filenames.
- Rendered-page inspection: front page (title + FIGURE 1 box), descriptive
  sections (12 pt, black-bar text readable), DPT tables (10 pt), MPT
  procedure/consumables/results (10 pt, widths fit), gallery (Figure 2 /
  FIGURE 3 combined cells), UT thickness table (10 pt, no truncation, no
  row overlap).
- Preview = downloaded PDF: the detail view renders the same A4 pages
  ("Report Preview — A4 pages, identical to the downloaded PDF").
- Vessel/Tank regression: vessel MPT PDF re-rendered unchanged (title,
  10 pt parameter table, round-3 calibration row, Coromandel logo intact);
  Vessel/Tank code paths untouched (occurrence-scoped edits + audit greps).
- Review drafts kept: search **"76069"** (DPT with photos + MPT + WS) and
  **"S760609"** (UT with 2 measurement rows). All other test drafts deleted;
  existing batches (S9523 / D5489 / round-3 MPT) and all 76 clients intact.

---

# Round 5 — MPT form/PDF: duplicate section audit + strict numeric fields

## 1–2. Testing Timing & Interpretation — verified singular (root cause was fixed in round 3)
Inspected every surface; the duplicate that existed in the vessel MPT form
was removed in the previous round by deleting the second rendering block
(the form now calls the shared `MptParamRows` — one definition, one guarded
call per MPT type). Verified NOW, not assumed:
- **Form (rendered in the browser):** Piping MPT (edit + new-report flow),
  Vessel MPT, Tank MPT — step 2 counts `Testing Timing & Interpretation = 1`,
  `Development Time = 1`, `Interpretation Time = 1`, `Lighting Equipment = 1`.
- **PDF (all 10 MPT reports):** every piping/vessel/tank MPT PDF contains at
  most ONE of each timing row; empty drafts omit the rows (no filler).
- **Saved data:** no duplicated values in the DB.
- The section structure is exactly: Development Time (numeric input, fixed
  "minutes" suffix) → Interpretation Time (numeric input, fixed "minutes"
  suffix) → Lighting Equipment (dropdown) — one continuous table, one heading.

## 3. No. of Joints — strictly numeric, verified live
- Form (all three MPT findings tables): numeric input — typed live:
  "Five joints" → "" (rejected), "5mm" → "5", "abc!@#" → "" (rejected),
  "7" → "7" accepted. Paste goes through the same sanitiser (pasted "abc"
  left the field empty).
- API validation: piping DPT/MPT observations create+update normalise joints
  (now keeps a leading number from legacy text: "5mm" → "5"; pure words →
  null); vessel/tank JSON row columns get the same treatment on POST + PUT.
- Legacy saved values are handled safely: the form sanitises on LOAD
  (display only — stored reports are not rewritten) and the PDF prints
  digits only ("Five joints" → "—", "5mm" → "5"). Verified with seeded junk
  rows: PDF shows 5 / — / 12 for "5mm" / "Five joints" / "12".

## 4. Fixed unit — mm
- Piping MPT "Indication Size": free-text input replaced with a numeric
  input carrying the FIXED non-editable "mm" suffix (typed "9mm" → "9",
  "thirteen" → "", pasted text rejected). The unit is never stored in the
  value and never doubled. Vessel/Tank MPT tables carry the unit in their
  column headers ("Size of Indication Approx. (mm)") with numeric-only
  inputs; the PDF strips a typed "mm" from size cells so the unit is shown
  exactly once (header), in form, preview and PDF.

## 5. Coromandel — preserved
- New-report flow defaults to COROMANDEL INTERNATIONAL LIMITED with plant
  location "Ennore Fertilizer Unit · Chennai" selected; the plant dropdown
  lists all Coromandel plants (Ankleshwar, Cuddalore, Dahej, Ennore,
  Hospet/Munirabad, Jammu, Kakinada, …). Existing client details untouched.

## 6. Verification summary
- 3 edit flows + 1 new-report flow rendered in the browser and counted.
- 10 MPT PDFs audited (0/1 timing rows as expected, no duplicates).
- API tests: "5mm" → "5", "Five joints" → null, "12" → "12".
- DPT/UT/Weld Scan/Metro untouched (the MPT-only edits are occurrence- and
  branch-scoped; DPT-scoped PDF edits were applied and then reverted).

---

# Round 6 — Fresh-build re-verification (user re-reported the issues)

The re-report matched the pre-round-3 state, so the priority was ruling out a
stale served bundle: the dev server was restarted with a wiped `.next` build
cache and every check below was re-run against the fresh build.

## Re-verified on the fresh build (rendered, not just code)
- **Piping MPT** (edit flow): `Testing Timing & Interpretation` ×1,
  Development Time ×1, Interpretation Time ×1, Lighting Equipment ×1 —
  verified at the DOM level (`td` elements: counts 1/1/1/1, document order
  [heading → dev → interp → light], monotonically ordered).
- **Vessel MPT** (edit flow): 1/1/1/1; live-typed `150mm` into Weld Dimension
  → stored `150` (fixed mm suffix, numeric-only); `abc` into No. of Joints
  → rejected.
- **Tank MPT** (edit flow): 1/1/1/1; `250mm` → `250`; `5 joints` → `5`.
- **Detail/review view**: 0 timing fields (it renders the PDF preview only —
  nothing to duplicate).
- **PDFs**: all 10 MPT reports audited — at most one of each timing row, zero
  duplicate "Testing Timing" headings. The regenerated vessel MPT PDF was
  rendered to images and visually inspected: one continuous "3.1 Magnetic
  Particle Testing Parameters" table (Development Time 45 minutes,
  Interpretation Time 22 minutes, Lighting Equipment 1000 lux — each once),
  Coromandel logo in the header.
- **Coromandel**: new vessel MPT report defaults to COROMANDEL INTERNATIONAL
  LIMITED with "Ennore Fertilizer Unit · Chennai" selected; the plant
  dropdown lists 18 plants and switching to "Dahej Plant · Dahej" works.
- **Numeric input hardening (new this round)**: the vessel and tank MPT
  Weld Dimension inputs now pass `numericOnly` to the fixed-mm-suffix input,
  so a typed unit ("150mm") is stripped to `150` at the source instead of
  being stored as text. Piping MPT kept its round-5 numeric size input.

## Evidence files
- download/preview/pipeline/mpt-form-timing-section.png (piping form, timing section)
- download/preview/pipeline/mpt-form-vessel.png / mpt-form-tank.png
- download/preview/pipeline/mpt-vessel.pdf (regenerated; pages rendered + inspected)

Note: if the duplicate section still appears on your side, hard-refresh the
browser (Ctrl+Shift+R) — the served bundle was rebuilt this round; a cached
bundle from before the fix would still show the old UI.

---

# Round 7 — Numeric fields, certificate pagination, General Information table

## 1. Strict numeric input — all 16 report types (audit-driven)

Every field that captures a SINGLE numeric measurement now uses a strict
numeric control (`NumericTextInput`, or `UnitSuffixInput numericOnly` with a
fixed, non-editable unit suffix). Typing AND pasting are filtered to digits
and one decimal separator. Full inventory audit of every report-type section
was performed first; conversions applied:

- **Piping UT**: N/E/S/W o'clock thickness readings (mm); Pipeline Age (years).
- **Piping DPT**: Surface Temperature (°C), Drying/Penetrating/Development/
  Interpretation Times (min) — the shared param control now passes
  `numericOnly` for piping too (vessel/tank already had it); Weld Dimension
  (mm); Size of Indication (mm, "Nil" allowed).
- **Vessel/Tank DPT**: Weld Dimension (mm) numeric-only.
- **Vessel/Tank Weld Scan**: Cable Length (fixed suffix `m`), probe Frequency
  and result-row Probe Frequency (fixed suffix `MHz`).
- **Vessel/Tank UTM**: Surface Temperature (°C), manual Nominal Thickness
  (mm), LW probe Size (fixed suffix `mm Ø`).
- **Metro (both forms)**: FieldInput and CellInput gained `numericOnly`;
  applied to METRO_MPT joints/meters, METRO_DPT qty + Penetrant/Developing
  Times + Surface Temperature, METRO_UT number-of-joints, total meter,
  Reference/Scanning dB.
- saveHeader numeric validation now also covers PIPING DPT (it was gated out
  by a vessel-only condition) plus the newly converted cable-length and UTM
  surface-temperature fields (warn-only, never blocks legacy saves).

**Intentionally left free text** (compound multi-part values — a digits-only
field would corrupt legitimate data): weld-dimension specs like
"L600 mm × T24 mm", probe sizes like "10 mm × 10 mm", dual frequencies like
"2 MHz / 4 MHz", "Cable Length and Type" ("2.0 meters, Coaxial"), calibration
block descriptions, user-defined custom columns, probe No. identifiers.

**PDF unit display**: new numeric fields store the bare number, so the PDF
now wraps `formatWithUnit(value, unit)` for those fields (Cable Length m,
probe frequencies MHz, LW probe size mm Ø, Vessel/Tank UTM surface
temperature °C) — bare numbers print WITH their unit, legacy text values
print unchanged, units are never doubled. Existing saved reports display and
print exactly as before.

## 2. Certificate pagination — exactly two per A4 page, uniform size

- The per-type split was removed: ALL report types now use ONE continuous
  two-per-page certificate flow (the legacy non-DPT path — which rendered
  a lone certificate FULL-page and forced page breaks between categories —
  was deleted).
- **Uniform slot geometry**: every slot reserves the same overhead (category
  sub-heading band + certificate heading + caption band) and every
  certificate image area has the SAME fixed height. Previously the first
  slot of the first page (with the section sub-heading) produced smaller
  images than the second slot — certificates now render at one consistent
  size on every page.
- A final lone certificate occupies the TOP half at that same size; the
  bottom half stays empty. Never enlarged, never full-page.
- `fit` keeps aspect ratio; nothing is cropped or stretched; headings,
  captions, borders and multi-page-PDF continuation pages preserved.

**Measured verification** (PyMuPDF image-rect analysis of generated PDFs,
certificates attached through the app's own upload API, counts 1–5):
N=1 → top slot, bottom empty; 2 → one page; 3 → 2+1 (lone cert top-half,
same height); 4 → 2+2; 5 → 2+2+1. All certificate image heights identical
(254 pt), landscape A4 ratio preserved, never > 2 per page. Layout evidence:
certs-page-two-up.png, certs-final-lone-top-half.png, cert-test-{1..5}.pdf.

## 3. General Information table — 10 pt, no value highlighting

- Labels AND values render at 10 pt (portrait was 9 pt) in all three
  front-page layouts (no-photo, tank/vessel, piping two-pairs grid).
- The "prominent" styling (larger BOLD font for Client / Plant Name values,
  e.g. COROMANDEL INTERNATIONAL LIMITED) was removed — every value uses the
  same regular 10 pt styling; labels keep their consistent bold headers.
- The on-screen preview rasterizes the actual generated PDF pages, so the
  preview inherits the fix automatically.

**PDF-span verification** on the exact report from the user's screenshot
(report "56"): labels {10.0}, client name Geist-Regular 10.0 (was bold
enlarged), zero spans > 10.6 pt inside the table (only the page banner
keeps its heading sizes). Evidence: general-info-10pt.png.

## 4. Live numeric tests (rendered forms, fresh build)
Piping DPT: "28 °C"→28, "abc" rejected, "15 minutes"→15, "150mm"→150,
"9mm"→9, "Nil" kept, "12 joints"→12. Vessel Weld Scan: "2.0 meters"→2.0,
"abc" rejected, "4 MHz"→4, Cable Type still text. Tank UTM: "abc" rejected,
"34" kept. Metro UT: "12 joints"→12, "abc" rejected, "8 M"→8, "x8"→8,
"-12"→12 (dB stored unsigned, as before). Metro DPT: "10 minutes"→10,
"28 °C"→28. MPT ×3 + vessel/tank DPT were verified numeric in the previous
round and remain so.

---

# Round 8 — Conditional front-page layout (photo → 4-col, no photo → 2-col)

Applied to ALL Piping / Vessel / Tank report types. **Metro reports untouched**
(separate generator, `metro-report.ts`, never modified).

Per the user's two reference screenshots (the exact visual references):
- **No inspection photograph** → two-column `Label | Value` table, one field
  per row, every field shown (empties as "—"), rows filling the band, and the
  Sign-Off at the bottom of page 1 — no large blank band. (User's text said
  "four-column" for this case, but their Screenshot 1 — and the existing
  Piping behaviour — shows the two-column layout; the screenshots were
  followed as instructed.)
- **Inspection photograph uploaded** → compact four-column
  `Label | Value | Label | Value` grid for EVERY family, then the
  photo/figure section, Sign-Off bottom-anchored. (User's text said
  "two-column"; Screenshot 2 shows the four-column grid.)

**The actual defect**: the with-photo case branched by family — Piping and
Vessel/Tank DPT rendered the four-column grid, but VESSEL_MPT / VESSEL_UTM /
VESSEL_WELD_SCAN / TANK_MPT / TANK_WELD_SCAN / TANK_UTM with a photo still
rendered the two-column table. That branch was removed so the four-column
grid renders for every family whenever a primary photograph exists
(`dptFourCol` flag deleted). The no-photo branch, the photo/figure section
(Piping: FIGURE 1 caption style; Tank/Vessel: their existing combined
caption-strip box), the sign-off positioning and 10 pt/no-highlight styling
are unchanged.

**Verification on downloaded PDFs** (PyMuPDF row-geometry analysis + visual
renders; photos toggled through the app's own primary-photo API, then
restored):
- No photo ×6 types — Piping UT, Piping MPT, Vessel Weld Scan, Vessel UTM,
  Tank Weld Scan, Tank DPT: two-column table, no figure, Sign-Off y=734
  (page bottom) on every one.
- Photo ×5 — Piping DPT (existing), Tank DPT (existing), plus Vessel Weld
  Scan / Vessel UTM / Tank Weld Scan with a test photo uploaded: four-column
  table on every one, photograph present at preserved aspect (test photo
  1200×800 → ratio 1.5 exactly), Sign-Off bottom-anchored (y=734).
Evidence: frontpage-nophoto-2col.png, frontpage-photo-4col.png,
fp-nophoto-*.pdf, fp-photo-*.pdf. The Employee/Admin preview rasterizes the
actual generated PDF bytes, so preview and download match exactly.

---

# Round 9 — Primary Inspection Photograph shows only the user's caption

Applied to all Piping / Vessel / Tank report types. **Metro untouched.**

The front-page primary photo previously always stamped an automatic figure
label — "FIGURE 1" when no caption was stored, "Figure 1: <caption>" when the
user had entered one. Per this round's requirement the primary photograph now
displays **only the caption the user entered, verbatim**:
- blank / default ("Primary inspection photo", stored by the upload endpoint)
  → no caption strip at all (`capStripH` collapses to 0 — no empty band);
- caption entered → exactly that text, no figure prefix;
- filename fallback and automatic labels never apply to the primary photo.

**Automatic figure numbering elsewhere is untouched**: `figureCounter` still
counts the primary photo as FIGURE 1, so the Piping inspection-photograph
galleries keep numbering from FIGURE 2, and Tank/Vessel DPT galleries keep
their existing Figure numbering scheme. No other caption logic changed.

**Verification on downloaded PDFs** (PyMuPDF text analysis; test photos
uploaded via the app's primary-photo API and restored afterwards):
- Fresh upload (default stored caption) × Vessel Weld Scan, Vessel UTM,
  Tank Weld Scan → no auto/default caption on page 1, aspect 1.5 preserved.
- User caption set (e.g. "Bottom annular plate, weld B3") → caption verbatim
  on page 1, no figure label, aspect preserved.
- Existing photo reports 56 (Piping DPT) and 001 (Tank DPT) → front page no
  longer carries any FIGURE label.
- Piping DPT gallery still numbered from FIGURE 2; Tank DPT gallery still
  numbered from Figure 1 — numbering unchanged.
Evidence: primary-caption-evidence.png, cap-blank-*.pdf, cap-entered-*.pdf,
cap-existing-*.pdf. The Employee/Admin preview rasterizes the generated PDF
bytes, so preview and download match exactly.

---

# Round 10 — Metro reports: calendar pickers, 10 pt tables, Approvals footer

Applied to all four Metro report types (MPT, DPT, UT, WPQT) across the form
UI, the PDF generator and the review preview. **Piping / Vessel / Tank
untouched.**

**1. Calendar picker for every date field** — new shared `FieldDate` control
(popover + the app's shadcn Calendar, react-day-picker): month/year dropdowns,
day grid, Clear button. All 14 Metro date fields now use it — MPT Inspection
Date + both sign-off dates; DPT Inspection Date, Date, Date of Inspection,
approval Date; UT Test Date, Calibration Due Date, inspected Date; WPQT Date,
Date of Issue, Accepted-by Date — including the three fields that were plain
text inputs. Zero `type="date"`/text date inputs remain. Values still store
as yyyy-MM-dd strings (same as the old native inputs), so saving, persistence
and PDF generation are unchanged; legacy saved values (dd.mm.yyyy,
dd-MMM-yyyy, …) are parsed for the calendar and displayed verbatim when
unparseable. "Date and Place of Test" (WPQT) intentionally stays text — it is
a combined date+place field; a calendar cannot fill the place part and
splitting it would change report fields and saved data.

**2. All Metro tables at 10 pt** — cell/cellH/dataTable defaults, per-type
infoSize, info/note strips, section headings, certificate tables and the
column-width measurement helper all set to 10 pt; minimum row heights raised
20 pt so nothing clips; fixed rows whose labels wrap (DPT "Sub Contract",
UT "UT Procedure No:"/"Acceptance Standard:", UT/WPQT info rows, WPQT NDT
header) now grow with content — verified no clipping in rendered pages.
Letterhead (company name/address/report title) and the page-number footer are
not table text and keep their sizes.

**3. Approvals footer (reference layout)** — one unified bordered footer for
all four types: `Approvals | Inspected & Reviewed By | Approved By` with
Organization (Arun Tech Industrial Services Pvt Ltd | client organization),
Name, tall Signature row and Date rows, 10 pt. It replaces the three bespoke
sign-off blocks (MPT/DPT two-column sign-off, UT INSPECTED BY row, WPQT
rotated "Accepted by" table) and moves to a fresh page instead of overlapping
content. Approval dates print dd-MMM-yyyy as in the reference image.

**4. Preview mirrors the PDF** — the Metro review/detail preview's sign-off
was replaced with the same Approvals table (ApprovalsPreview) on all four
type previews, footer dates formatted identically, and preview table text
bumped to 13 px (≈10 pt).

**Verification** — on downloaded PDFs (PyMuPDF): all four types show only
10 pt table text (no 8.5/9/9.5 remnants; letterhead 11/10.5/8 and page
number 7.5 excluded), the Approvals footer with all reference rows and no
old labels, and existing saved reports render unchanged. UI test
(agent-browser, Metro DPT 001): calendar opens with month/year dropdowns,
picking 29 Nov writes yyyy-MM-dd into the form, Save Draft persists it, the
reopened form shows "29-Nov-2026" on the field, and the test value was
cleared afterwards to restore the original data. Evidence:
date-picker-calendar.png, date-picker-selected.png, approvals-footer-dpt.png,
approvals-footer-ut.png, metro-{mpt,dpt,ut,wpqt}-*.pdf.

---

# Round 11 — Metro standardization: DPT time inputs, Review workflow, header & tables

**1. Metro DPT — Penetrant Time / Developing Time** — the form default
`"10 MIN"` is removed (new reports start empty; empty stays empty). The two
fields accept digits only (the existing typing/paste filter strips letters
and special characters — verified in the browser: "12ab!c34" → "1234",
"abc!@#x" → ""). A fixed, non-editable **min** unit sits beside each input;
the user types only the number. The value is saved as the plain number and
printed in the review preview and the PDF as "<n> MIN" (legacy stored values
like "10 MIN" pass through unchanged; empty prints empty).

**2. Review workflow on all four Metro forms (DPT, MPT, UT, WPQT/Weld Scan)** —
the report form's **Save Draft** and **Save & Submit for Review** buttons are
removed. The form now has the same **Review Report** button as the 12
Piping/Vessel/Tank reports (same design, position, icon, behaviour): it saves
the draft and opens the review/preview screen. The existing submission
("Submit for Review" on the preview), approval and permission flow continues
from there — unchanged shared workflow, no new Metro-specific process.

**3. DPT header** — the company address is removed from the Metro DPT PDF
(preview mirrors it); the header is now the compact logo + company name +
report-title layout, like the reference.

**4. Logo / border overlap (all four Metro headers)** — the header block was
rebuilt: the logo cell no longer extends under the heading row, so no
horizontal or vertical border crosses the logo; the logo is drawn fitted
inside its own cell (aspect preserved). Address layouts (MPT/UT) keep the
full-width heading row below the logo, exactly like the reference sheet;
no-address layouts (DPT/WPQT) stack the name and heading beside the logo.

**5. DPT table alignment** — "Date of Inspection" / "Location" label column
widened to 72 pt (no more mid-word "Date of In/spection" wrap); surface-
condition key cells widened so "Machined" fits on one line; the
"Weld Type/Configuration" label gets a clean two-line break with a wider
value cell ("AWS.D 1.1" on one line); stage-grid columns widened so
"Before PWHT" stays on one line; results "Sl.No" header widened (no "SL.N/o"
break) and the DPT results columns now total exactly the full content width.
The same full-width/one-line fixes were applied to the MPT results table
("SLN/o", "Remar/ks", "Demagnetize" label) and the UT probe and results
tables ("Frequency" wrap, "SL.N/o") — identical defects, same cure, tables
now span the full page width like every other section.

**6. Untouched** — report fields, dropdown options, validation, permissions,
approval logic, the 12 Piping/Vessel/Tank reports, and all saved Metro data
(the test values entered during verification were reverted afterwards).

**Verification** — PDFs regenerated and analyzed for all four types (10 pt
tables, approvals footer, address removed on DPT only, no wrap fragments,
logo cell clean); browser test on Metro DPT 001: numeric-only input verified
letter-by-letter, empty-stays-empty verified, values saved via the new
Review Report button, review preview shows "15 MIN"/"25 MIN", downloaded PDF
matches; Review Report presence confirmed on all four Metro forms and
"Submit for Review" confirmed on the review screen. Evidence: dpt-header-
tables.png, mpt-header.png, dpt-time-fields-min.png, dpt-review-screen.png.

---

# Round 12 — DPT layout, approvals footer, multi-image upload, fixed units, header address, pdf.js review

**1. Uniform table alignment (Metro DPT)** — the surface-condition grid now
always draws its full 3×3 lattice: the empty ninth pair renders as bordered
empty cells instead of an unbordered gap. All sections (Inspection Details,
Surface Condition, Stage of Examination, Examination Results, Approvals)
share the same 10 pt text, border weight, padding and full content width.

**2. Approvals as a fixed footer** — the DPT approvals block is pinned at
the bottom of the page (page height − margin − block height, exactly the
P/V/T sign-off pattern, `pinned` flag added so the block never re-paginates
from inside). The results table stops 8 pt above the footer band (extra
rows paginate first) and the inspection-photograph gallery flows before it,
so the footer can never overlap or clip content and is never split. Two
photo-gallery bugs fixed on the way: it now resets to the page top after an
automatic page break (photos previously drew mid-page after the break) and
advances only by the rows actually drawn (a 2-photo page no longer reserves
a phantom 3-row gap that pushed the footer onto an extra page).

**3. Multi-image upload** — the "Add photograph" input in Inspection
Photographs accepts multiple files at once; they upload sequentially in
selection order with a live "Uploading n/N…" counter, existing photos are
untouched, the list refreshes once at the end, and a mid-batch failure
names the failed file with a progress count and Resume-style Retry of the
remaining files. Individual Remove per photo still works. Verified in the
browser: two images selected together → both stored (sort order 0, 1) →
both render in the PDF photo page; both then removed via the UI.

**4. Fixed units** — the Metro unit suffix now behaves exactly like the
Piping/Vessel/Tank UnitSuffixInput: a small non-editable unit drawn inside
the field (not beside it), shown only while the value is empty or a bare
number, so legacy values that already carry a unit ("10 MIN") can never be
doubled. Numeric-only typing (digits + decimal) unchanged.

**5. Company address on all four Metro headers** — "No.249, 2nd Main Road,
East Avenue, Korattur, Chennai - 600080" now appears below the company name
on DPT, MPT, UT and Weld Scan PDFs and review previews (smaller font,
inside the header band, no overlap with logo or title).

**6. Review screen standardized with P/V/T** — the Metro review screen now
renders the ACTUAL downloaded PDF page by page with pdf.js inside A4 frames
(the shared PdfPagePreview component, parameterized with a per-module PDF
URL + cache signature). The old continuous HTML mock preview and its
separate photo card were removed; the Download PDF button shares the
review's single cached generation, so the review and the downloaded file
can never drift apart. Review button behavior, workflow actions
(Submit/Approve/Return/Revise) and permissions unchanged.

**7. Untouched** — inspection fields, calculations, dropdowns, permissions,
approval logic, the 12 Piping/Vessel/Tank reports, and all saved data (the
two verification photos were removed and the time values verified back at
their stored originals after testing).

**Verification** — all four Metro PDFs regenerated and checked (address
text on every page-1 header, old address absent, approvals heading at the
pinned position on DPT with the complete block and no content overlap,
10 pt tables, legacy time values rendered); browser test: two images
uploaded in one selection with order preserved, review screen shows the
A4 page frames (Page 1/Page 2 canvases), photo page + footer verified in
the downloaded PDF, per-photo removal verified. Evidence: dpt-footer-
address.png, dpt-photos-footer.png, dpt-review-pdfjs.png, dpt-unit-inside-
field.png, metro-dpt-001-withphotos.pdf.

---

# Round 13 — Weld Scan (Piping / Vessel / Tank) Machine Make & Model dropdowns

**1. Machine Make restricted** — the Weld Scan instrument dropdowns now offer
exactly Olympus, Modsonic and Other / Custom. Krautkramer, GE, Sonatest and
every other make are gone from all three categories.

**2. Model restricted** — exactly the four reference models (Epoch 600,
Epoch 650, USM Go, MasterScan — kept verbatim from the shared reference list
that matches the UT Weld Scan template, e.g. OLYMPUS EPOCH 600) plus
Other / Custom. No other model options exist.

**3. Custom entry** — both fields now use the app's existing preset +
"Other / Custom" selector: picking Other / Custom reveals a free-text input
("Enter machine make" / "Enter model"), the typed value is what gets saved,
and it renders in the review and the downloaded PDF. Values that don't match
a preset (including every previously saved one) display as Other / Custom
with the stored value prefilled — legacy data keeps displaying unchanged
(e.g. a saved 'EPOCH 650' or 'MULTI GAUGE' shows in the custom input, and a
saved 'GE' shows as Other / Custom with "GE" prefilled, never deleted).

**4. All three categories identical** — Piping Weld Scan's instrument-rows
table and Vessel/Tank Weld Scan's Equipment Make/Model rows (previously free
textboxes) now use the same option lists and custom-entry behaviour. Serial
Number, Instrument Type, Calibration Due Date and all other fields remain
untouched; DPT/MPT/UT and Metro reports untouched.

**Verification (browser + PDF)** — dropdown contents asserted in the live UI
for all three categories (only the required options present); Piping: legacy
row displayed via custom input, custom "Modsonic NanoX" + preset "Epoch 600"
saved, survived form reload; Vessel: custom "Modsonic Ultratech" + "Epoch
650" saved; Tank: "Modsonic" + "MasterScan" saved. Downloaded PDFs of all
three contain the custom and preset values in their instrument tables
(weldscan-NUM-TEST-PWS/VWS/TWS.pdf). tsc clean.

---

# Round 14 — Metro DPT: Approvals footer on Page 1 + Surface Condition bounds

**A. Approvals — bottom of Page 1 only.** The DPT generator now pins the
complete Approvals table (Approvals / Inspected & Reviewed By / Approved By /
Organization / Name / Signature / Date) as an unbroken band at the bottom of
Page 1, drawn before the results table so the table reserves the band. The
results table flows around it: rows that don't fit continue on Page 2+ at
full page height (new per-page limit hook in `dataTable`, opt-in via
`maxRowYFor`), Inspection Photographs follow the table (starting on a fresh
page when the table ends on Page 1), and the block is never split and never
repeated on any later page. This matches the reference template layout
(pasted screenshot: approvals directly under Examination Results on Page 1).

**B. Surface Condition table in bounds.** The grid's right info block
(Acceptance Standard / Surface Temperature / Weld Type-Configuration) drew
82 + 58 = 140pt against a 130pt budget — 10pt past the report's right table
edge. The cells are now 72 + 58 = 130pt, so the grid ends flush with every
other table (right edge = 565.28pt = content margin, verified numerically on
every generated DPT). Labels (Welded, Brushed, Cast, Ground, Forged, Bent,
Rolled, Machined and the right-column labels incl. the two-line Weld
Type/Configuration) wrap and centre inside their cells; row heights measure
the true cell widths.

**C. Verification on the actual generated PDFs.** dpt-001 (3 pages, photos)
and 002/102/RC1: approvals detected on Page 1 only, never on later pages,
never split; SC right edge 565.28 exactly. A temporary 40-row stress copy
confirmed the flow-around behaviour across 5 pages (deleted afterwards).
Visual page renders checked Page 1 (approvals under the results table, SC
grid aligned), Page 2 (rows continue, header repeated, no approvals) and the
photo page (no approvals). The review preview renders the same PDF endpoint,
so preview and download match. MPT/UT/WPQT flows untouched (MPT's misplaced
edit from mid-round was fully reverted and its approvals call restored;
approved MPT reports keep serving their frozen at-approval PDFs by design).

---

# Round 15 — Project-wide standardization (Piping / Vessel / Tank / Metro)

**1+8. Fonts.** The reference typography (Piping report standard) is Geist
Sans at 10 pt for tables and report data — already embedded (Geist-Regular /
Bold / Medium TTFs) in both PDF generators, so downloads render identically.
Changes: the Piping/Vessel/Tank page-number footer now uses Geist instead of
Helvetica; all monospace (`font-mono`) styling was removed from report form
fields so forms, review screens and PDFs share one family; Vessel and Tank
Weld Scan parameter text was raised 8.5 pt → 10 pt (with the existing
shrink-to-fit safety for long values) to match the reference size.

**2. Metro DPT times.** Penetrant Time / Developing Time already take
numbers only (sanitizeNumericInput strips everything but digits and one
decimal point), show a fixed non-editable `min` unit, default to empty and
never auto-fill 10 — verified by generating a DPT with empty times: the PDF
shows blank, no "10 MIN". Legacy stored values (e.g. a saved "10") still
print as "10 MIN".

**3. Metro Review workflow.** All four Metro report forms (DPT / MPT / UT /
WPQT) already end in the single "Review Report" button that saves and opens
the review/preview screen, and the review screen carries the standard
Submit for Review / Approve / Return / Revise actions — identical to the 12
Piping/Vessel/Tank reports. No separate Save/Submit buttons exist in the
forms. Nothing was changed for the 12 reference reports.

**4. Weld Scan make/model.** Piping, Vessel and Tank Weld Scan already use
the restricted dropdowns; the option lists were extracted to shared
constants (WS_MACHINE_MAKES: Olympus / Modsonic; WS_MACHINE_MODELS: Epoch
600 / Epoch 650 / USM Go / MasterScan) and the Metro UT instrument details
now use the same ConsumableSelector dropdowns with an Other / Custom
free-text entry (saved values not on the list keep rendering as custom).

**5. Weld Scan P/V/T PDFs.** Answer/value cells are white with clear
borders (labels keep the light header tint), headings sit directly above
their tables, tables fill the printable width with wrapped headings and
shrink-to-fit cells — verified on generated PWS/VWS/TWS PDFs (no text past
the right margin, no 8.5 pt body text).

**6. Photograph captions.** Figure numbering is now a SEPARATE drawn
element: the label "Figure N" prints left in the caption strip and the
caption text (Title Case, stored text never modified) prints beside it —
changing the number never alters the caption. The front-page primary photo
is labelled Figure 1 (Tank/Vessel and Piping branches), galleries continue
2, 3, … sequentially; Metro galleries are numbered from Figure 1 too, and
no filename or section label is ever printed. Tank/Vessel galleries now
carry the same numbering as Piping.

**7. Calendars.** All date fields keep their date-picker (FieldDate /
input type=date); none were converted to text inputs.

**9. Shared footer image.** The shared footer band image (teal banner,
src/assets/report-footer-band.png) is now drawn on EVERY page of every
report PDF — both generators — at a fixed 148×34 pt, horizontally centred,
bottom-anchored above the page number, aspect preserved (never stretched).
Content limits in both generators were reduced by the band height so tables,
photographs, approvals and page numbers can never overlap it.

**10. Headers.** Metro headers: the address row is removed on ALL four Metro
reports (MPT/UT/DPT/WPQT) and the logo box border was dropped — the logo
prints clean with no line through or around it. Piping/Vessel/Tank headers
already had no address (dual-logo layout untouched).

**11. Layout.** Covered by the above (table alignment, spacing, page
breaks handled by the existing pagination logic which now reserves the
footer band).

**13. Verification.** 48/48 automated PDF checks pass across 10 generated
reports (mdpt, mdpt-empty, mmpt-draft, mut, mwpqt, pws, vws, tws, pmpt,
vutm): footer band on every page, Geist-only embedded fonts, no text past
the right edge, approvals on Page 1 only, address absent, empty time fields
stay empty, no 8.5 pt body text, sequential Figure labels from Figure 1.
Visual page renders confirmed the Metro DPT header/footband/approvals and
both gallery styles. Approved reports keep serving their frozen
at-approval PDFs by design (re-approve to pick up the new layout).

---

# Round 16 — Piping / Vessel / Tank standardization (no Metro changes)

**1+8+12+13. Fonts, tables, layout.** Verified on regenerated reports: Geist
Sans throughout (Helvetica absent from every PDF except the frozen approved
NUM-TEST-PMPT artefact), 10 pt table text, no text past the right margin,
footer band and reserved space intact. Nothing further needed — this round's
new work is below.

**2. Justification.** Paragraph content (Inspection Description, Summary Of
Site Observations, Results, Conclusion) is now justified in the PDFs. Two
paths were fixed: plain text uses pdfkit's align:"justify", and the
rich-text engine (which all descriptions actually flow through) now emits
standalone space chunks and stretches them on every wrapped line except the
last — verified numerically: 5/5 wrapped body lines end exactly at the
right margin (567.3 pt), while short/list lines stay left-aligned. Numbers,
dates and table cells are never stretched; the form editor is unchanged
(justification is a paragraph-rendering rule).

**3. Weld Scan machine make/model.** Already restricted (round 15): Make =
Olympus / Modsonic + an Other/Custom entry with free text; Model = Epoch
600 / Epoch 650 / USM Go / MasterScan + Other/Custom. The dropdown entry is
labelled "Other / Custom" (contains Custom; renaming the shared component
would also touch Metro, which is out of scope this round).

**4. Weld Scan uses DPT dropdown options.** Vessel + Tank Weld Scan "Other
Testing Parameters": Surface Preparation is now a strict dropdown with the
DPT options (Grinding / Buffing / Wire Brushing) + Custom free text, reusing
the same DptSelectControl component as DPT. Piping Weld Scan's parameter
rows were already dropdown-driven (frequency, probe size, calibration
block). Legacy saved free-text values load in Custom mode with their stored
text — nothing is rewritten.

**5. Surface Temperature in °C.** Vessel + Tank Weld Scan Surface
Temperature now uses the DPT UnitSuffixInput: numeric-only (digits + one
decimal point), fixed non-editable °C suffix, no symbol typing. The PDFs
already print the value with °C via formatWithUnit on both Weld Scan
parameter rows.

**6. Blue backgrounds.** WS answer/value cells are white in forms and PDFs;
only the label column keeps the light reference tint (matches the reference
layout). Nothing further found to remove.

**7. Heading/description spacing.** The shared paragraph helper's
heading→body gap dropped 14 pt → 8 pt for all P/V/T paragraph sections, and
headings sit directly above their content; table sections keep the Piping
reference spacing (heading → 20 pt → table).

**8. Photograph layout labels.** Verified on renders: only the section
heading and the per-photo "Figure N" + caption appear — no filenames, no
section labels beside captions.

**9. Photographs and captions.** Gallery numbering now STARTS AT FIGURE 1
for every report (verified: VESSEL_DPT gallery = Figure 1..20; VWS = 1..7);
the primary inspection photograph shows ONLY its caption — no Figure 1
label, no section label — and the caption size was raised to the reference
body size (12 pt bold, Title Case). Gallery captions keep Title Case at the
same 12 pt reference size.

**10. Footer.** Teal band on every page of every P/V/T report (verified
again on all regenerated files).

**11. Header.** The logo container border is no longer drawn when a logo
exists — no line can frame or cross either logo (verified on the VESSEL_DPT
page-1 render: both logos print clean). The placeholder box remains only
when a logo file is missing. Address: P/V/T headers never print one.

**14+15. Scope + verification.** No Metro file was edited this round; the
shared photo-caption/rich-text engines Metro reuses behave identically for
Metro (Metro galleries keep their existing numbering and Metro has no
paragraph sections). All Draft reports regenerate with the new layout;
approved reports keep their frozen at-approval PDFs by design. Automated
sweep: band on every page, Geist-only fonts, no right-edge overflow,
sequential Figure labels starting at 1 — all pass across 12 regenerated
PDFs (the only "failure" is the frozen NUM-TEST-PMPT approved artefact).

---

# Round 17 — P/V/T only: model list, centred captions, pagination efficiency

**3. Weld Scan dropdowns.** Equipment Make unchanged (Olympus / Modsonic +
Other/Custom). Equipment Model updated to the handwritten reference sheet:
**EPOCH 600, EPOCH 650, Arjun 30, Einstein II DGS** + Other/Custom (manual
entry). Applied through WS_MACHINE_MODELS, used by the Piping instrument
rows and the Vessel/Tank Equipment Model selectors only — the UT (UTM)
sections and Metro are untouched. Legacy saved values that no longer match
a preset open in Custom mode with their stored text, so saved data is
preserved. Vessel/Tank Weld Scan placeholders updated accordingly.

**4+5. DPT dropdowns + °C.** Carried over from the previous round and
re-verified: Weld Scan Surface Preparation uses the DPT options
(Grinding / Buffing / Wire Brushing + Custom); Surface Temperature is
numeric-only with a fixed °C suffix and prints "value °C" in the PDF.

**9A. Photo repetition.** Verified there is none: photographs are drawn
only on the front-page primary slot and the Inspection Photographs pages —
a per-page image-rect scan shows no photo on any other page. No change was
needed.

**9B/9C. Numbering + centring.** Galleries start at Figure 1 and run
sequentially (VWS 1..7, VESSEL_DPT 1..20, PDPT 1..12). Figure numbers and
captions are now CENTRED in a uniform two-line caption strip across all
P/V/T galleries (number centred on its own line, Title-Case caption
centred beneath it) — verified numerically: every figure label sits within
1 pt of its column centre. The primary photograph keeps its caption-only
strip (no Figure 1 label), also centred. Metro galleries keep their
existing layout (the centring is opt-in per call site).

**13. Blank pages / awkward breaks.** Three fixes, all verified by a
near-empty-page scan over nine regenerated reports:
- The photo gallery no longer demands a full 2×3 grid before using the
  current page: the heading plus as many photo rows as fit flow onto the
  page that just ended (Vessel WS went from 9 pages with a 21%-filled page
  to 8 pages with none).
- Table widow rule: a continuation page never holds a single data row —
  the break moves a row earlier so at least two rows sit under the
  repeated header (Vessel/Tank Weld Scan details, Vessel/Tank UT
  clock-position tables).
- Empty tables (heading + "no rows" note) no longer push a big empty
  header block to its own page (Vessel UT went from 4 to 3 pages).

**Fonts / justification / footer / header / tables.** Regression sweep on
nine reports (DPT, MPT, Weld Scan, UT for all three categories): footer
band on every page, Geist-only fonts, no text past the right margin,
justified paragraphs still end exactly at the right margin (5/5 wrapped
lines at 567.3 pt), logos clean with no border or address. The only
non-conforming file is the frozen at-approval PDF of an approved report,
which is intentionally never regenerated.

---

# Round 18 — Vessel DPT only: table font matches the paragraph font

**Finding.** The paragraph/description text renders at 12 pt Geist
(FONT_SIZE_BODY); the DPT tables rendered at 10 pt (DPT_TABLE_FONT) — the
mismatch visible in the screenshot.

**Change (VESSEL_DPT only).** All Vessel DPT table text now uses the exact
paragraph font — Geist, 12 pt, bold labels / regular values:
- Dye Penetrant Testing Parameters (label + value columns),
- Consumable Details (header row, consumable names, entered values),
- Dye Penetrant Testing Details (column headers and every data cell),
- the first-page details table (Report No. / Client / Plant grid).
The three shared DPT table functions gained an optional fontSize argument;
only the Vessel DPT call sites pass FONT_SIZE_BODY, so Piping DPT and Tank
DPT keep the previous 10 pt rendering (verified byte-identical PDFs).
The parameter rows now wrap long labels/values and grow the row height —
no value is ever truncated, and no table text is smaller than the
description text. Column widths, borders and alignment are unchanged.

**Verification.** Regenerated Vessel DPT: every span on the table pages
measures 12.0 pt (only section headings 13/14 pt and the 7 pt footer page
number differ, both intentional), Geist-only fonts, footer band on every
page, no overflow, no near-empty pages. Rendered page 4 visually confirms
the parameters + consumables tables match the paragraph typography.
Metro, Weld Scan, UT, MPT, Piping and Tank reports untouched.

---

# Round 19 — ALL P/V/T reports: every table now uses the paragraph font

**Standard.** Every table in every Piping / Vessel / Tank report now
renders in the exact paragraph font — Geist 12 pt (FONT_SIZE_BODY), bold
labels / regular values — never smaller than the description text. The
PDF-generation logic was changed directly (no CSS), so the form, review
preview and downloaded PDF all draw from the same rendering.

**Coverage (all 12 report types).**
- DPT (P/V/T): Testing Parameters, Consumable Details, Testing Details /
  Inspection Results + the first-page details grid.
- MPT (P/V/T): Testing Parameters, Consumable Details, Testing Details /
  Inspection Results (incl. the Piping custom-column results table and
  its Accept/Reject highlight styling).
- Weld Scan (P/V/T): Instrument Details, Test Probe Details, Scanning
  Details, Test Results (Piping), Weld Scan Testing Parameters incl. the
  group bands, Probe Details grids, Testing Details.
- UT Thickness (P/V/T): parameter groups, Probe Details grids, the
  clock-position / direction measurement tables, the Piping multi-table
  thickness renderer (numbered headings, index, measurement rows).
- Front-page information grid: 12 pt for every pipeline family.

**Mechanics.** Shared 12 pt table primitives were added (wrap-cell
metrics, grid/row drawing, header-height computation). All cell text now
WRAPS instead of being shrunk or truncated with an ellipsis — a truncated
value would hide report data — and rows and header rows grow with their
wrapped line counts. Column widths, borders, alignment and structures are
unchanged; page-break checks use the real wrapped heights (rows never
cross into the footer band), and the widow rules from earlier rounds are
preserved. Narrow clock-position columns keep their width: headers wrap
within the column exactly as they did before, only at the readable size.

**Verification.** 16 reports regenerated across all 12 types (incl. multi-
photo and multi-page ones): every table span measures 12.0 pt; the only
sub-12 pt text left is non-table by design (sign-off block labels,
certificate name captions, UT intro lines, sub-headings and the footer
page number — heading styles intentionally untouched). Geist-only fonts,
footer band on every page, no text past the right margin, no near-empty
pages. Visual checks confirm the Weld Scan parameters, UT clock table and
MPT parameter tables match the paragraph typography.
Metro reports are untouched (drawPhotoCell, FONT_* and MARGIN — the only
symbols Metro imports — were not modified). Approved reports keep their
frozen at-approval PDF and pick this change up on the next approval.


## Round 16 — Metro PT (DPT) Conclusion/Remarks + Reviewed By auto-population (PT & MPT)

**Scope.** Metro DPT and Metro MPT only. UT, WPQT, Piping/Vessel/Tank,
approval workflows and saved reports are untouched.

**PT Conclusion / Remarks.** The DPT form had no conclusion field at all,
so the conclusion could only be written by hand on the printed report.
Added a "Conclusion" card with an editable Conclusion / Remarks textarea
to the DPT form (state key `conclusion`, accepted by the save
normalizer), and the DPT PDF now prints it as a strip below the
Examination Results — same style as the MPT conclusion strip, always kept
above the pinned Approvals band (breaks to the next page when the
remaining space is too small). When the field is left empty nothing is
printed — no default conclusion text is invented. The MPT conclusion
field already existed and was left as is.

**Reviewed By = selected Client.** The client-side approval field on both
forms was a free-text input ("Reviewed by / Approved by (client
heading)") that each user had to type by hand and that silently went
stale when a different client was used; the PDFs ignored it entirely and
always printed the report header's client. The header-mirror helper
`withMetroHeaderValues` — the existing single source of truth used by the
form's live sync, the save route, the preview and the PDF generators —
now also mirrors the selected client name into the Reviewed By field
(DPT top level, MPT sign-off), and both form fields are read-only displays
labelled "Reviewed By (auto from Client)". The value can no longer be
typed, so it can no longer be stale: it follows the selected client in
the form, is re-synced on every save, and the PDF/preview print the same
client name. Name, Signature and Date fields remain editable as before.

**Verification.** Live end-to-end via the API: a new DPT report with the
conclusion "Can use for 3 years – ACCEPTED" round-trips save → state →
PDF strip (page 1, above the Approvals band); a new MPT report saved
without any Reviewed-By text comes back with the client name synced into
the sign-off; both PDFs print the client in the approvals Organization
cell; changing the test report's client switches the printed Reviewed By
to the new client with no stale name left; the legacy DPT report "001"
(PDF regenerated read-only) is unchanged — no conclusion strip, approvals
still show its client. Test reports were removed afterwards; evidence
PDFs are in download/preview/metro/r16-*.pdf.

## Round 17 — Report formatting cleanup: descriptive sections removed + 12 pt typography everywhere

**Scope.** All Piping / Vessel / Tank pipeline report types (DPT, MPT, UT
Thickness, Weld Scan, Thickness) and all Metro reports (DPT, MPT, UT, WPQT).
Forms, input fields, workflows, permissions and saved report data are
untouched.

**Descriptive sections removed.** The three repeated method-description
sections — "2.1 Inspection Description", "2.2 Summary Of Site
Observations" and "2.3 Results" — are no longer printed in any pipeline
report, regardless of type. Headings, numbering, boilerplate paragraphs
and their reserved space are gone; the user-entered Conclusion now
renumbers automatically to 2.1 via the shared TOC counter, and the pages
after it move up (verified: no near-empty pages in any regenerated
report). The form fields and saved values for these sections remain —
only the PDF output changed. Metro reports never had these sections.

**Typography standardized at 12 pt** (the size of the form tables and the
round-15 pipeline table standard — Screenshot 3's reference):
- Metro PDFs moved from 10 pt to 12 pt for every content surface: info
  grids, results tables, UFD/probe/scanning tables, note and conclusion
  strips, approvals footer (block height 142→162 pt), photo headings,
  WPQT welder/NDT/validity tables and certificate statement. Letterhead
  company name 11→14 pt, report title 10.5→13 pt, page numbers 7.5→7 pt
  (pipeline chrome parity).
- Pipeline stragglers bumped to 12 pt: sign-off block (heading, labels,
  names, dates — box height 48→64 pt), thickness table index entries,
  visual-observation/MPT empty-row placeholders, UT accent info lines,
  condition-assessment label/value grids and multi-line boxes, certificate
  headings and captions, drawing-page headers (band 36→48 pt) and
  placeholders, DPT/MPT observation rows and table headers (now drawn at
  the same 12 pt their heights were already measured with).
- Heading hierarchy (13/14/16 pt) and chrome (7 pt page numbers) preserved.
  Bold formatting for headings and table labels is unchanged.

**12 pt layout fit.** Column widths that could not hold 12 pt text without
mid-word breaks were rebalanced with measured Geist metrics: Metro DPT
surface-condition grid (keys 62 pt, right column 92/66 pt) and stage-of-
examination rows (82/63 pt, per-row heights now grow with wrapped text —
the previous fixed 20 pt rows overlapped at 12 pt); Metro MPT info grid
rebuilt on an 86/110/86/96/86 grid and results columns (Meter 44,
Result 61, Remarks 60 — Description gives up the width). Everything else
reflows parametrically.

**Verification.** All 16 report types regenerated live through the API
(drafts; the one approved Metro report keeps its frozen PDF by design):
every PDF measures 12 pt content with only the 13/14/16 pt heading
hierarchy and 7/8 pt chrome remaining; zero occurrences of the removed
section headings or boilerplate phrases; zero near-empty pages; ToC shows
"2.1 Conclusion" with continuous numbering; visual page checks confirm
aligned tables, pinned approvals and no overlaps (Metro DPT/MPT/UT/WPQT
page 1s, pipeline DPT cover + ToC). tsc clean in both generators.

## Round 18 — Metro reports: image speed, header/logo clearance, Page-1 approvals, 9 pt font

**Scope.** Metro DPT, MPT, UT and WPQT (the Metro "Weld Scan" card — the
Welding Performance Qualification Test report). Piping/Vessel/Tank
reports are untouched; the 12 pipeline types keep their established
sizes (re-verified: 12/13/14/16 pt unchanged after this round).

**1. Image upload & loading speed.** The Metro photo hook now downscales
large photos in the browser BEFORE upload (longest edge ≤ 2200 px, JPEG
quality 0.86, transparency flattened onto white, GIFs/undecodable files
and already-small files sent untouched, and only swapped when the
re-encode actually shrinks the file). An 8 MB phone photo becomes a
~350 KB upload — measured 13.5× faster server handling, far larger gains
on real networks. Uploads stay strictly sequential on purpose: the
server orders photos by arrival, so parallel uploads could scramble the
selection order — order is preserved (verified sortOrder 0,1,2…), the
duplicate-click guard prevents repeated/duplicate requests, existing
photos are never touched when adding more, per-file progress now names
the file ("Uploading 2/5 — IMG_123.jpg"), the Retry path keeps failed
batches resumable, and gallery/certificate images load lazily
(loading="lazy", decoding="async") so the form paints fast with many
photos. The PDF generators already cache decoded images per process —
no repeated processing there.

**2. Header/logo alignment.** The ArunTech logo now renders with real
clearance (fit box reduced to w−8 / h−12, centered), so the CLIENT-row
border and every other rule line stay well clear of the wordmark in all
four reports — no line passes through, touches or visually interferes
with the logo; the logo is centered in its area, not stretched or
cropped; the reference header design is otherwise unchanged.

**3. Approvals box position.** The Approvals table is now PINNED to the
bottom of PAGE 1 in all four Metro reports (DPT already was; MPT, UT and
WPQT previously flowed it after the content — possibly onto the last
page). It is drawn as one unbroken block before the content, so it can
never split across pages or overlap report content: every Page-1 element
(info strips, UFD/probe/scanning tables, results tables, conclusion and
note strips, WPQT welder/NDT/validity/statement rows) breaks to Page 2
rather than crossing the reserved band. It never appears as a footer on
the last page. Verified numerically: approvals at the same Page-1
position in all four reports, absent from every later page, ≥23 pt clear
of the content above.

**4. 9 pt font for Metro only.** All Metro report tables and content
render at 9 pt (info grids, results/UFD/probe/scanning/welder tables,
note and conclusion strips, approvals footer — block height 162→126 pt,
photo captions via a new captionFontSize parameter on the shared photo
cell, defaulting to the pipeline's 12 pt so pipeline output is
byte-identical in sizing). Letterhead: company name 11 pt, report title
10.5 pt; page numbers 7 pt chrome. Row heights, padding and wrapping
adjust automatically; the DPT/MPT grid widths from round 17 carry over
and give 9 pt text extra room.

**Verification.** tsc clean in all touched files; all four Metro types
regenerated live and font-censused (9 pt content, 10.5/11 pt letterhead,
7 pt page numbers — no other sizes); pipeline DPT/MPT regenerated and
confirmed unchanged (12/13/14/16 pt); approvals position + no later-page
footer + no overlap verified numerically and visually on page renders of
all four types; logo clearance confirmed at 300 dpi; upload order/no-loss
verified through the live API with test photos (cleaned up afterwards);
review preview and Download share the same generated PDF (single fetch),
so they always match.

## Round 19 — Removed the unwanted duplicate image from the bottom of every report page

**Root cause.** The shared footer asset `src/assets/report-footer-band.png`
was not a footer band at all: the file contained a screenshot of the UT
"Test Results" form editor (teal header, "+ Add Row" button, dropdown
row). Both PDF generators (pipeline-report.ts for Piping / Vessel / Tank
and metro-report.ts for Metro DPT / MPT / UT / WPQT) embedded it through
`drawFooterImage()` at the bottom of EVERY page of EVERY report — that
was the "unwanted image of the report table" below the page content.

**Fix (source removed, not hidden).** The `drawFooterImage` function, its
constants and both call sites were deleted from the two generators, and
the screenshot asset was removed from the repository (git rm). No CSS or
cropping involved — the image is no longer drawn, so it cannot reappear
on save, edit, regeneration or download, in the downloaded PDF or the
review preview (both render the same generated PDF).

**Preserved.** Page-number footers unchanged (every page still numbered),
report tables, client/company logos, inspection photographs, figure
captions, approvals/sign-off blocks all intact. Layout ceilings keep
their exact previous values (the former band area is now clean
whitespace), so no report layout shifted.

**Verification.** All 120 saved reports in the database (16 report types:
Pipeline DPT/MPT/Thickness/Weld Scan, Tank DPT/MPT/UTM/Weld Scan, Vessel
DPT/MPT/UTM/Weld Scan, Metro DPT/MPT/UT/WPQT) were regenerated live:
410 pages total — zero images in the bottom zone of any page, every page
still numbered, and visual inspection of Metro and Vessel pages confirms
tables, logos, photographs and approvals intact.

## Round 20 — Metro reports: Approvals moved to the final section (after photographs)

**Change (all four Metro types — DPT, MPT, UT, WPQT/Weld Scan).** The
Approvals table is no longer pinned/anchored to the bottom of Page 1.
The required order is now: **Report tables → Inspection Photographs →
Approvals**:

- All report tables and their contents flow first (page-1 bottom
  reservation removed, tables use the standard content bottom).
- After the final table (and conclusion/note), the "Inspection
  Photographs" gallery starts on a fresh page and keeps flowing 2×3 per
  page ("(cont.)" headings), all uploaded photos in upload order with
  sequential Figure numbering.
- After the final photo, the complete Approvals table (Approvals /
  Organization / Name / Signature / Date — fields, values and signature
  space unchanged) is drawn as the FINAL section. The block moves whole
  to a fresh page when the remaining space cannot hold it, so it is
  never split across pages and never appears before or between the
  tables and photographs.

**Scope.** Only `src/lib/pdf/metro-report.ts` changed. Piping, Vessel and
Tank reports are untouched (pipeline generator not modified).

**Approved-report downloads.** One Metro report (ATL/MTR-MPT/2026/001) is
Approved with a persisted PDF that the download route serves frozen; its
persisted bytes were refreshed with the same persist mechanism the app
uses on approval (scripts/refresh-metro-persisted-pdf.mts), so the
downloaded file follows the new order too.

**Verification.** All 31 Metro reports regenerated and checked
programmatically: approvals appear exactly once, strictly after the last
photo page, with every approval row on a single page; figure numbers run
1..N in upload order; report tables, captions, logos and photographs
intact; page numbers on every page. Visual inspection confirms photos
with the Approvals table below them and "(cont.)" gallery pages kept
together.

## Round 21 — Piping / Vessel / Tank reports: descriptive font size matches the reference

**Reference measurement.** The attached reference screenshot (full DPT
report page) was measured pixel-precisely: the page grid calibrates at
2.077 px/pt (all nine results-table columns match the generator's known
pt widths), and both the table header text and the value cells measure
**12.0 pt** — exactly the generator's `FONT_SIZE_BODY = 12` standard
(13 pt section headings, 14 pt titles, 16 pt main title).

**Finding.** The Piping/Vessel/Tank generator already draws ALL
descriptive text — Inspection Description, Summary of Site Observations,
result descriptions, conclusions and every explanatory paragraph — at
that same 12 pt standard, uniformly across DPT, MPT, UT/UTM, Thickness
and Weld Scan, with tables at the identical 12 pt. The reports that
actually rendered smaller were the **Approved** reports whose PDFs are
frozen at approval time: NUM-TEST-PMPT (approved before the 12 pt
standardization) was served from its persisted file at the old 7.5–10 pt
scale, and its review preview showed the same stale bytes.

**Fix.** Both approved reports' persisted PDFs were regenerated through
the application's own generation path (API route → gen-worker) and
rewritten in place; status, report data and `pdfPath` are unchanged.
Previous bytes kept as `.bak` next to each file. No source code changed —
table formatting, row heights, column widths and borders are untouched
by construction, and Metro reports were not modified.

**Verification (all 89 Piping/Vessel/Tank reports regenerated and
checked).** Font-size census: only 12/13/14/16 pt text plus the 7 pt
page footers (and one 8 pt "Page N of M" caption that labels pages of an
embedded multi-page PDF certificate — an auxiliary label, not
descriptive text). No 7.5/8.5/9/10 pt text remains anywhere. Descriptive
sections confirmed at 12 pt; visual inspection of the refreshed approved
report shows the full standard scale (info table, TOC, conclusion,
results).

## Round 22 — Metro reports: complete header border around the logo

**Defect.** In all four Metro report types (DPT, MPT, UT, Weld Scan /
WPQT) the header's logo area had no border at all: the header's
bordering started only at the company-name box, leaving the logo cell
open on its top, left and bottom edges (visible in the attached
screenshot of Metro UT report 67).

**Fix** (src/lib/pdf/metro-report.ts, headerBlock). The adjacent
company-name / report-title cells already draw their left borders at the
logo cell's right edge, so that shared edge was kept as-is (no doubled
line). The logo cell's missing edges are now drawn explicitly with the
same stroke as the rest of the header (#555, same 1pt width):
- top edge — joins the company-name box's top border into one
  continuous line;
- left edge — closes the box on the page-margin side;
- bottom edge — joins the report-title box's bottom border into one
  continuous line (skipped in the unused full-width-heading variant,
  where the heading row's own top border covers that edge).

The logo keeps its aspect-fit placement, centered with 8/12pt clearance,
so no border line touches or crosses the wordmark and its proportions
are unchanged. Company name and report title positions are untouched.

**Verification.** All 31 Metro reports regenerated through the
application's generation path and inspected page-1 headers of one report
per type (DPT, MPT, the screenshot's UT 67, WPQT): the logo is enclosed
by one connected rectangle whose edges meet the adjacent header borders
cleanly, with no doubled, missing or crossing lines. Font-size census
across all 31 PDFs unchanged ({7, 9, 10.5, 11} pt as before) — no text,
table or layout changes. The Approved Metro MPT report's persisted PDF
was refreshed through the same path (previous bytes kept as .bak), so
its review preview and download show the corrected header too. Piping /
Vessel / Tank reports were not modified.

## Round 23 — Metro reports: photos use available space, approvals at the end

**Required order (now implemented for DPT, MPT, UT and Weld Scan/WPQT):
report tables → Inspection Photographs → Approvals at the bottom of the
final page.

**Photo gallery (photoGallery, src/lib/pdf/metro-report.ts).** The four
generators no longer force the gallery onto a fresh page. The gallery now
starts in the remaining space directly below the final table (and
conclusion/note strip): it places as many FULL rows of two photographs
as fit there, at the same cell size as a dedicated gallery page (clear,
properly sized, aspect preserved, never cropped or stretched). If not
even one row fits, it starts on a fresh page. Photos remain in upload
order with sequential "Figure N" numbering and continue across as many
2×3 "(cont.)" pages as needed.

**Approvals (drawApprovalsFooter).** The block is one unbroken band and
is now pinned to the BOTTOM of the final page (bottom edge at the
content limit). When the space below the final photograph cannot hold
it, it moves whole to the next page and pins to the bottom there —
never split, never a mid-page band, never a Page-1 footer. Fields,
values, signature space and formatting are unchanged.

**Verification.** All 31 Metro reports regenerated through the
application's generation path (0 failures) and checked:
- UT 67 (4 photos): tables fill page 1, gallery on page 2, approvals
  pinned at the bottom.
- DPT 002 (2 photos): the two figures sit directly below the tables on
  page 1 (previously a forced page break), approvals moved whole to the
  bottom of page 2.
- DPT 003 (7 photos): first two figures below the tables on page 1,
  figures 3–7 as a "(cont.)" page, approvals at the bottom of page 3.
- MPT approved (persisted PDF refreshed through the same path, previous
  bytes kept as .bak) and WPQT 001: gallery page + approvals pinned.
- No-photo reports (e.g. DPT 001, UT 09): approvals pinned to the bottom
  of the final table page.
Font-size census across all 31 PDFs is identical to before
({7, 9, 10.5, 11} pt) — no table or text changes. Review preview and
downloads serve the same generated bytes. Piping / Vessel / Tank reports
were not modified.

## Round 24 — Metro UT & Weld Scan: form input and report layout corrections

Scope: Metro UT (METRO_UT) and Metro Weld Scan / WPQT (METRO_WPQT) only —
DPT / MPT / Piping / Vessel / Tank untouched.

**Metro UT**
1. Reference Documents is now a SECTION heading, not a typable table row.
   The old "Reference Documents:" info-grid cell and the form's single
   free-text input were removed; the PDF shows a "Reference Documents:"
   heading strip with the actual detail fields below it (UT Procedure No,
   Acceptance Standard), and the form mirrors that with a "Reference
   Documents" card containing those two inputs.
2. Acceptance Standard: free-text input, no predefined options, no
   default value ("AWS D1.1" default removed) — the user types the
   required standard; it flows to the review preview (the preview renders
   the actual PDF) and the PDF.
3. UFD Equipment Type: the predefined "A Scan Pulse Echo" default was
   removed — the field starts blank and the user enters it manually.
4. Test Probe Details: no defaults and no preselections — probe type /
   angle / frequency / size start blank (emptyUtProbe returns blanks),
   the selects show a "Select" placeholder and offer a "Clear" entry to
   return to blank.
5. Units: results columns are headed "Thickness (mm)" and
   "Total Meter (m)" (single-line; column widths rebalanced). Any unit
   the user types in the cell ("12.5 mm", "3.5 m") is stripped on render
   so the unit never appears twice; plain numbers pass through.

**Metro Weld Scan (WPQT)**
6. Reference Number no longer defaults to "N/A" — blank, editable text.
7. Date and Place of Test: the form now has two separate inputs
   ("Date of Test" date picker + "Place of Test" text); the PDF keeps the
   certificate's single "Date and Place of Test" row and renders the two
   values together ("01.12.2026, Chennai Fabrication Yard"). Legacy
   reports keep their old combined string as the fallback.
8. Code / Testing Standard: the "BS 4871 Part:1 and BS 4872 Part:1"
   default was removed — blank until typed, printed as typed.
9. Joint Type: fixed options plus a "Custom" entry that reveals a
   separate text input; the TYPED value (not the word "Custom") is stored
   and printed in the report.
10. NDT details: the form has separate "Type of NDT Test" and "NDT Report
   Number" inputs; the PDF renders them together in the existing
   "Type of NDT Test & Report No." row ("UT — Report No: UT-118"). Legacy
   combined string remains the fallback; neither value is lost.
11. Validity: the "Until This Project" default was removed — blank until
   the user enters it.

New state keys (testDate, testPlace, ndtTestType, ndtReportNo) were added
to the WPQT form model and are accepted by the normalizer; existing saved
reports keep their old values unchanged (no data migration).

**Verification (mandatory checklist)**
Three real reports were created through the app API and exercised in the
browser, then deleted after testing (evidence PDFs kept in
download/preview/r24/):
- UT-VERIFY-01 (filled): Reference Documents heading + custom acceptance
  standard + typed equipment/probes in form and PDF; thickness/total-meter
  units correct with typed units stripped.
- UT-VERIFY-02 (defaults untouched): PDF and form completely blank — no
  "AWS D1.1", "A Scan Pulse Echo", preset probe values or "N/A".
- WS-VERIFY-01: typed reference number, separate date/place inputs shown
  combined in the report row, custom joint type value printed (never the
  word "Custom"), separate NDT inputs combined in the report row, typed
  code/standard and validity; no "N/A" anywhere.
Form checks in the live UI: acceptance standard and equipment type are
editable text, probe selects are blank with "Select" + "Clear", UT results
headers show the units, WPQT shows separate Date/Place and NDT inputs and
the Joint Type select with the Custom option + custom text input. The
review preview renders the actual generated PDF (pdf.js page frames), so
preview and download are identical by construction. All 31 metro PDFs
regenerated with the final code (0 failures); the Approved MPT report's
persisted PDF was refreshed (previous bytes kept as .bak). tsc --noEmit
is clean for src/. A legacy report (UT 67) was re-rendered to confirm the
new layout preserves its saved data.

## Round 25 — Vessel & Tank reports: remove unwanted form section headers

Scope: all Vessel and Tank report forms (VESSEL_DPT/MPT/WELD_SCAN/UTM,
TANK_DPT/MPT/WELD_SCAN/UTM). Piping and Metro untouched.

The grouped section-header bars — General Information, Surface &
Preparation, Equipment Details, Testing Method, and the same-style
Testing Timing & Interpretation / Cable Details / Cable & Crystal
Details / Calibration Details / Other Testing Parameters bars — were
removed from the data-entry forms. Every input field, label, dropdown,
saved value and validation is unchanged; the fields simply render as one
continuous list per step.

- pipeline-report-form-view.tsx: 22 inline header-bar rows removed from
  the VESSEL_MPT / VESSEL_WELD_SCAN / VESSEL_UTM / TANK_MPT /
  TANK_WELD_SCAN / TANK_UTM branches, and the subsection() helper +
  its 4 call sites removed from the shared MptParamRows component
  (used only by those three forms). VESSEL_DPT and TANK_DPT never had
  such bars and were left unchanged.
- The Vessel/Tank PDFs used the SAME unwanted headers, so the matching
  group-header bars were removed there too (drawVwsGroupHeader /
  drawUtmGroupHeader / drawTwsGroupHeader / drawTutmGroupHeader calls
  and helpers deleted). All parameter rows remain, printed as one
  continuous table under the numbered section headings; the UTM TOC
  sub-entries that numbered these bars were removed with them, so the
  table of contents stays consistent. The Piping PDFs never had these
  bars and are byte-identical in structure (verified with a control
  generation).

Verification: VESSEL_MPT (ATL-MPT-2026-M50714) and TANK_UTM (TK-RT-001)
forms exercised in the live app — zero section headers on step 2, all
field rows present with saved values (screenshot checked); Vessel Weld
Scan and Tank UTM PDFs regenerated and inspected page-by-page (no bars,
all rows, clean TOC); a Piping thickness PDF generated as an untouched
control. tsc clean for both edited files.

## Round 26 — Final Review: restore descriptive sections for all 12 report types

Symptom: the Final Review (the PDF-page review, which renders the exact
generated PDF) showed only the Conclusion for Pipeline, Vessel and Tank
reports.

Root cause: commit ed40b22 had removed the three step-3 descriptive
sections (Inspection Description, Summary Of Site Observations, Results)
from the PDF generator "per client request", leaving only the
auto-numbered Conclusion. The form fields, Prisma columns, API
save/load and the stored data were all intact — reports across all 12
types still carry populated descriptive text in the database.

Fix (src/lib/pdf/pipeline-report.ts): restored the three sections with
their original names, order, gaps and font sizes, drawn only when they
contain text (empty sections stay hidden), between the Inspection
Details heading and the Conclusion, which renumbers automatically
(2.1–2.4). Rich-text values keep bold/italic/underline, colours and
highlights via the existing rich-run layout engine.

Verification:
- Audit: form defaults + load mapping + API PUT all round-trip the four
  fields; DB audit shows populated content for all 12 types.
- Scripted check over one filled report per type (12 × 4 assertions):
  every populated section appears in the generated PDF with its content
  and every empty section is absent — ALL 12 TYPES PASS.
- TANK_UTM test report (TK-RT-001) had empty descriptive fields: filled
  via the API PUT (GET→PUT→GET identical — live save/load proof).
- Browser: reopened VESSEL_DPT '001' in the editor and advanced to
  step 3 — all saved descriptive text loads back into the form.
- Visual: rendered TANK_DPT PDF page shows 2.1 Inspection Description,
  2.2 Summary Of Site Observations, 2.3 Results, 2.4 Conclusion with
  rich-text bold formatting preserved (download/preview/r26/TANK-DPT.pdf).
- tsc clean for the edited file. Metro untouched; no form or workflow
  behaviour changed.

## Round 27 — "Proceed to Next" 500 on the report-details (Primary Inspection Photo) step

Symptom: clicking "Proceed to Next" on step 1 (Report Details — the step
that contains the Primary Inspection Photo section) showed
"Request failed (500)".

Trace: Network tab → POST /api/pipeline-inspections → 500. Server log
(dev.log) → PrismaClientValidationError: `Unknown argument
'mptTypeOfInstrument'` at src/app/api/pipeline-inspections/route.ts:154.

Root cause: prisma/schema.prisma had gained new columns (e.g.
mptTypeOfInstrument, used by the route code), but the generated Prisma
client (node_modules/.prisma/client) had never been regenerated and the
dev server still had the old client loaded. Schema and SQLite database
agreed; only the generated client was stale — so every create/update
whose payload touches the new columns threw a validation error (500).
Not a photo-data problem: the photo endpoint and the button's payload
were correct.

Fix:
- Regenerated the Prisma client (bun run db:generate) and restarted the
  dev server (force-killed the stale process; .zscripts/dev.sh).
- .zscripts/dev.sh now runs `prisma generate` on every boot (new step
  2b) so a schema edit can never ship with a stale client again.
- POST /api/pipeline-inspections and PUT /api/pipeline-inspections/[id]
  wrap their Prisma create/update in a validation guard: a payload the
  client cannot map now returns HTTP 400 with the real validator message
  ("Invalid report data: …") instead of a raw 500. Real validation is
  kept — nothing is bypassed or suppressed; unexpected errors still
  propagate.

Test results:
- Valid: new report R26-TEST-004 → valid PNG upload POST …/primary-photo
  → 201 "Photo uploaded successfully" → Proceed to Next → PUT 200 →
  wizard advanced to step 2. Full form payload incl. all mpt*/tws*/tutm*
  fields → POST 201.
- Missing/invalid: empty Proceed → toast "Please fill in all required
  fields before proceeding.", zero network requests. Invalid photo file
  (text/plain) → 400 {"error":"Unsupported file type: text/plain.
  Allowed: JPEG, PNG, WebP, GIF."}. Missing required fields → 400
  {"error":"Field 'reportNumber' is required"}.
- Cleanup: the four R26-TEST / R26-API-TEST drafts created while testing
  were deleted; all pre-existing reports untouched.

## Round 28 — Justify in the text toolbar + Calibri 12 pt report tables

### 1. Justify added to the rich-text toolbar (src/components/rich-text.tsx)
The floating toolbar (B / I / U / colours / clear / undo / redo) on every
rich-text field gained a Justify button (AlignJustify icon, Ctrl+J). It
aligns the paragraph containing the selection to both edges (real
justification — inter-word spacing, never manual spaces); clicking again
un-justifies it. The final line of every paragraph stays left-aligned.

Storage: the "RT1:" run model gained a paragraph-alignment flag
`j` (true = justify, false = explicitly left, absent = inherit the field's
PDF default). Text content is never modified; the sanitizer still strips
everything outside the whitelist. Alignment applied by the toolbar is
made explicit on every paragraph at toggle time, so what the editor shows
is exactly what is saved, reopened, edited and exported.

Rendering chain: editor DOM (per-paragraph blocks) → RichTextDisplay
(preview) → PDF (src/lib/pdf/pipeline-report.ts): drawRichBlock now lays
out one paragraph at a time and stretches only the justified paragraphs'
non-final lines (per-paragraph rule; the old whole-block behaviour for
existing reports is preserved via the call-site defaults — narrative
sections justify, boxed fields stay left).

Verified in the browser: typed two paragraphs, justified para 1 (DOM div
text-align:justify), saved, reopened (alignment intact), toggled para 2
off (explicit left), saved again — stored JSON carries j:true / j:false.
PDF re-rendered: justified paragraph wraps with line 1 stretched to both
edges and the final line left; existing (flagless) reports render exactly
as before.

### 2. Table sections → Calibri 12 pt (editor + PDF)
- Editor: all 37 report tables (the 12 table sections across Pipeline,
  Vessel and Tank report types, incl. dynamic thickness tables) got a
  `report-table-font` class + one CSS rule in src/app/globals.css —
  Calibri 12 pt for headers, body cells and editable inputs inside those
  tables ONLY. Headings, paragraphs, descriptions, certificates and all
  other content keep the app font (verified via computed styles: non-table
  inputs and the rich-text editor are unchanged; table cells/inputs are
  Calibri 16px).
- PDF: Carlito (the metric-compatible Calibri clone) is registered as
  "Calibri"/"Calibri-Bold" and every table text site now draws AND
  measures with it (86 + 6 sites swapped inside the table helpers/sections
  only; section headings kept Geist by a size guard — reviewed line by
  line). Table sizes were already 12 pt via the shared constants, so
  layouts are unchanged; pdffonts confirms Carlito-Regular/Bold embedded.
- Metro reports use a separate PDF pipeline and were intentionally not
  touched.

Cleanup: test report R26-UI-TEST-1 deleted; no existing records modified.

## Round 29 — Table layout fix + Observation/Result split (12 report types)

### 1. Root cause of the overlapping headers
`drawDptResultsTable` hard-coded column widths tuned for a 10 pt font
(`[30, 96, 58, 64, 46, 74, 58]`), but the table renders at the 12 pt body
font: header words like "Indication"/"Dimension" (~50 pt) no longer fit the
58 pt columns. `drawDptTableHeader` only split headers on their hard-coded
`\n`s and drew each segment as a raw `doc.text` — on overflow PDFKit's
internal line-breaker hard-broke the word ("Indicatio") and consumed an
extra line, desynchronising from the fixed 3-line `headerH`, so the next
segment ("(mm)") was drawn on top of it. Fix:
- `drawDptTableHeader` now wraps EVERY header segment to the column width
  via the same `wrapPdfCellLines` the height measurement uses — measure and
  draw share one code path, so they can never desync (all tables that draw
  with this helper benefit: DPT results, MPT results, VMPT/TMPT details,
  consumables).
- `drawDptResultsTable` header height is now measured (`gridHeaderHeight`)
  instead of a fixed formula, and column widths come from a new
  `distributeColumnWidths`: every column starts at its widest header word
  (+ padding, measured at the real font), slack is shared proportionally.
  Works in portrait and landscape; the Result column additionally enforces
  the widest option word ("Accepted"/"Rejected" bold) so the status never
  breaks mid-word.
- Verified with the original failing case: "Weld Dimension (mm)" and
  "Size of Indication (mm)" now wrap cleanly onto two lines, no clipping,
  no overlap.

### 2. "Observation & Result" → separate "Observation" + "Result" columns
Applied to every combined-column table — 7 of the 12 types: PIPELINE_DPT,
VESSEL_DPT, TANK_DPT (Prisma `DptObservation` rows) and VESSEL_MPT,
TANK_MPT, VESSEL_WELD_SCAN, TANK_WELD_SCAN (JSON blob rows). The other 5
types have no observation/result columns (THICKNESS/UTM types) or were
already split (PIPELINE_MPT: Result select + Remarks; PIPELINE_WELD_SCAN:
Observation + Result inputs) and are unchanged.

- Editor: the combined `<th>` and free-text cell became an editable
  Observation textarea + a new shared `ResultSelectCell` (exactly two
  options: Accepted / Rejected — never free text). Colours: Accepted =
  emerald-700 text on emerald-50, Rejected = red-700 on red-50.
- Data: `DptObservation.resultStatus` column added (Prisma db push; null =
  not selected). JSON rows store a `result` key. Legacy rows keep their
  stored text as the Observation (fallback chain preserved) and show
  "—" for Result — no value is fabricated or lost.
- API: POST/PUT `dpt-observations` accept `resultStatus`, sanitised to
  exactly "Accepted"/"Rejected"/null.
- PDF: both columns render; Result cells are colour-filled with the
  matching dark green/red text, centered, bold-measured so rows grow with
  content.

### 3. Test results
- Editor (new PIPELINE_DPT report): typed long observations into both rows,
  set Accepted/Rejected (computed colors verified: emerald/red), saved both
  rows — API shows `resultStatus` stored; reopened the report: values and
  styling intact.
- PDF (same report): headers wrap cleanly with no overlap/clipping;
  Observation | Result are separate; Accepted/Rejected render green/red on
  their light highlights, one line each.
- VESSEL_MPT (JSON rows): row persisted with `result: "Accepted"`, PDF
  table shows split columns with the styled Result.
- Legacy report (31 pre-existing rows untouched): Observation keeps the
  stored text, Result renders "—" (nothing fabricated).
- Test reports R26-UI-TEST-2/3 deleted; no existing records modified.

## Round 30 — Calibri standard + paste normalization + sign-off updates

### 1. Calibri everywhere (Metro, Vessel, Piping, Tank — editor, saved reports, previews, PDF)
- PDF: `FONT_REGULAR/BOLD/ITALIC/BOLD_ITALIC` constants in
  `src/lib/pdf/pipeline-report.ts` now point at the Calibri faces (Carlito
  TTFs subset-embedded, so exports render identically even where Calibri is
  not installed). Geist stays as a secondary embedded fallback, Helvetica as
  a last resort — Arial is never used. Sizes, weights, hierarchy and layout
  untouched (family only). Metro generator (`metro-report.ts`) registers the
  same faces; verified via pdffonts: pipeline + Metro PDFs now embed ONLY
  Carlito-Regular/Bold.
- Editor: `@theme --font-sans` + a base-layer html/body rule +
  `.report-table-font` all use the stack `Calibri, Carlito, "Segoe UI",
  sans-serif` (no Arial fallback); report-number/ID/reference inputs lost
  their font-mono styling so every editable field renders Calibri.

### 2. Paste normalization
- `src/components/rich-text.tsx` (the ONE rich-text component shared by
  every inspection module) now intercepts paste: markup and inline styles
  are stripped, plain text inserted with source line/paragraph breaks kept,
  so pasted Times New Roman / PDF content immediately renders in the
  field's Calibri formatting. The strict RT1 serializer already prevented
  foreign fonts from persisting; paste now matches visually too.

### 3. Sign-off labels + date fields
- "Second Reviewed By" → "Reviewed By" in the editor labels and the PDF
  sign-off block of all 12 pipeline-family reports (data fields
  secondReviewedByName/secondReviewedAt unchanged — existing names,
  signatures and approval records preserved).
- New editable calendar date fields (native date inputs, the app's
  existing pattern): "Inspected By — Date" (new `inspectedByDate` column,
  Prisma db push + PUT route accepts it) and "Reviewed By — Date" (existing
  `secondReviewedAt`, now exposed in the editor).
- Approved By keeps its automatic date from the approval action — no
  picker added; PDF falls back to the examination date for legacy reports
  with no inspectedByDate.

### 4. Test results
- Editor (new DPT test report): both date inputs set (2026-12-01 /
  2026-12-02), saved; API shows inspectedByDate/secondReviewedAt stored;
  PDF sign-off shows "Reviewed By" with the chosen dates, Approved By
  automatic ("—").
- Paste: synthetic clipboard paste carrying Times New Roman + Arial +
  inline styles into a rich-text field → text content inserted, zero
  spans/b tags/font-family in the editor DOM, computed font = Calibri
  stack.
- Fonts: pdffonts on the new pipeline PDF and a Metro PDF — only
  subset-embedded Carlito-Regular/Bold (all sections, sizes unchanged).
- Legacy reports: names intact, "Reviewed By" label, Inspected By date
  falls back to the stored examination date; nothing fabricated.
- Test report deleted; no unrelated workflow logic, values or layouts
  changed.

## Round 31 — Vessel UT / Tank UT: table cleanup + Engineering Drawings

### 1. Placeholder/empty rows removed from report tables
- `drawDptResultsTable` (the "Dye Penetrant Testing Details" table in the
  screenshot, section 2.3): the bordered "No DPT details recorded." row is
  no longer drawn — the table ends directly after the last actual data row
  (an empty table shows just its header). Data rows are never touched.
- Same cleanup applied to every table that rendered the identical
  zero-rows placeholder pattern across the shared generator: visual
  observations, Vessel/Pipeline/Tank MPT details, Vessel/Tank Weld Scan
  details, component measurement rows, and Tank UT course/plate rows
  ("No course / plate measurement rows recorded." gone from Tank UT).
- Verified: fresh VESSEL_UTM and TANK_UTM PDFs plus a legacy DPT PDF
  contain zero "No … recorded." placeholder rows.

### 2. Engineering Drawings upload for Vessel UT + Tank UT
- Editor: `INCLUDES_DRAWINGS` now includes VESSEL_UTM and TANK_UTM — the
  same Step-1 "Engineering Drawings" card as Piping (drag-and-drop or
  file picker, PNG/JPG/JPEG/WEBP/PDF up to 50 MB, multiple files, tile
  list with remove/reorder). Attachments persist via the existing
  DrawingInspectionLink flow (/api/pipeline-inspections/[id]/drawings),
  surviving save, reopen, preview and export.
- PDF: VESSEL_UTM and TANK_UTM removed from NO_DRAWINGS_REPORT_TYPES, so
  the existing drawing-pages section renders for them: each uploaded
  image = one page, each PDF drawing rasterized page-by-page, one page
  each, with a TOC entry ("Engineering Drawings") and the drawing
  metadata band. Missing files render a labelled placeholder page so the
  structure stays visible.

### 3. Drawing page layout (reuses the Piping/photo-page styling)
- Each drawing is centered on the page with its aspect ratio preserved —
  scaled down proportionally to fit the printable area between the
  margins, never stretched or cropped, and never overlapping the report
  header, metadata band, or footer/page number. Verified visually on the
  rendered VESSEL_UTM page (4:3 PNG drawn 4:3, centered, clean page).

### 4. Tests completed
- API: created VESSEL_UTM + TANK_UTM test reports, uploaded a test PNG to
  each (201), exported PDFs (200).
- PDF: TOC "Engineering Drawings" entry; drawing on its own page,
  centered, aspect preserved; zero placeholder rows; 5 pages total, no
  stray blank page.
- Editor: opened the VESSEL_UTM test report — Engineering Drawings card
  with Add Drawing + the uploaded tile shown on Step 1 (persisted via
  drawingLinks).
- Legacy reports unchanged (PDF renders, data rows intact, no placeholder
  rows). Test reports deleted; no unrelated workflow logic changed.

## Round 32 — UT thickness tables: Vessel Horizontal / Vertical / Tank UT

### 1. Vessel Horizontal UT — unchanged except the group heading
- Clock-position columns stay exactly as they were: 12 / 3 / 6 / 9
  O'clock (same order, same values, same behavior). Only the editor's
  grouped heading changed: "Clock-Position Readings (mm)" →
  "Readings (mm)". PDF layout is untouched (verified render).

### 2. Vessel Vertical UT — compass directions, same table as horizontal
- The separate vertical direction-rows table is gone. Vertical reports now
  render the SAME table implementation as Vessel Horizontal UT — MOC |
  Component Type | Component ID | Pipe Size | Schedule | Nominal Thickness |
  [Readings (mm)] with four reading columns | Minimum Thickness | Wall Loss |
  Actions — with the four columns labeled North / East / South / West.
- Underlying fields are the same c12/c3/c6/c9 reading groups using the
  codebase's existing direction mapping (north=12 o'clock, east=3,
  south=6, west=9), so the size/schedule chart logic, Add-Reading slots,
  minimum-thickness derivation, and wall-loss behavior all carry over
  unchanged. No other Vessel Vertical fields changed.
- Data migration is transparent: stored legacy vertical rows
  ({direction, readings}) convert to the clock shape on save/load —
  verified: a seeded North row landed in the North column, a West row in
  the West column, with min/wall-loss recomputed.

### 3. Tank UT — matches the Vessel Horizontal UT table
- Editor + PDF now use the vessel horizontal column set: MOC | Component
  Type | Component ID | Pipe Size | Schedule | Nominal Thickness (mm) |
  [Readings (mm): 12/3/6/9 O'clock] | Minimum Thickness (mm) | Wall Loss
  (%) with the same "Include in Final Report" checkbox | Actions. The old
  "Course / Section" and "Plate / Location ID" labels became Component
  Type / Component ID (same fields, same stored data — legacy course/
  plate rows render unchanged in the new columns, verified with a seeded
  Course-1/Plate-1 row).
- New optional schema flag `tutmWallLossInReport` (Boolean, default true)
  gates the Wall Loss column exactly like the vessel flag. Row model
  gained size/schedule fields; minimum thickness and wall loss stay
  derived (vutmMinOfSpots / vutmWallLossPct), never stale.
- Tank row JSON (tutmPlateRows) and the save payload builder are reused —
  no separate table implementation.

### 4. Files changed
- src/lib/vutm-rows.ts — both orientations normalize/persist the unified
  clock-row shape (legacy direction rows convert transparently);
  emptyVutmRow returns the clock shape for both.
- src/lib/pdf/pipeline-report.ts — vessel table unified (one
  implementation; labels 12/3/6/9 vs North/East/South/West per
  orientation; section heading "Component Measurements (Clock Positions)"
  / "(Directions)"); tank table rebuilt on the same column set with
  Pipe Size / Schedule / Wall Loss.
- src/components/views/pipeline-report-form-view.tsx — vertical
  direction-rows table removed (one grid, orientation-dependent reading
  labels); grouped heading "Readings (mm)" on vessel + tank; tank grid
  gains Pipe Size / Schedule / Wall Loss + include checkbox; tank row
  model + parser gain size/schedule; header state/load/save gain
  tutmWallLossInReport; tank card title/button mirror the vessel card.
- src/app/api/pipeline-inspections/route.ts and [id]/route.ts —
  tutmWallLossInReport accepted on create/update.
- prisma/schema.prisma — tutmWallLossInReport Boolean?; pushed to the DB.

### 5. Tests completed
- Typecheck clean for all touched files (remaining repo errors are
  pre-existing: equipment routes, vessel-thickness experimental routes,
  toast module).
- Seeded test reports: VESSEL_UTM horizontal (clock rows), VESSEL_UTM
  vertical with LEGACY direction rows, TANK_UTM with LEGACY course/plate
  rows. All saved via the API (rows normalized), PDFs exported (200).
- PDFs (rendered pages inspected): horizontal keeps 12/3/6/9 O'clock with
  readings in place; vertical shows North/East/South/West with the legacy
  North/West readings mapped to the right columns; tank shows the full
  vessel-horizontal column set with Course-1/Plate-1 mapped into
  Component Type/ID and derived minimum (14.7) + wall loss (8.1%).
- Editors (browser): vertical grid shows North/East/South/West +
  "Readings (mm)"; tank grid shows Component Type/ID, Pipe Size,
  Schedule, "Readings (mm)", Minimum Thickness, Wall Loss + "Include in
  Final Report" checkbox, with the stored legacy row visible; a UI save +
  reload round-trip preserved the row.
- Vessel horizontal layout unchanged apart from the heading. All test
  reports deleted afterwards.

## Round 33 — UT form fields & dropdowns: reuse existing option lists + Piping dropdown design

### Fields given dropdowns (field → existing list it now reuses)
- Equipment Make → WS_MACHINE_MAKES (Olympus / Modsonic) — the Piping Weld
  Scan instrument-table list, via the same ConsumableSelector the Vessel and
  Tank Weld Scan sections already use; Other / Custom free text retained.
- Equipment Model → WS_MACHINE_MODELS (EPOCH 600 / EPOCH 650 / Arjun 30 /
  Einstein II DGS) — same source and component.
- Type of Crystal → VUTM_CRYSTAL_SUGGESTIONS (Dual / Single Element) —
  replaced the browser datalist with a clean Select + Other / Custom.
- Method → VUTM_METHOD_SUGGESTIONS (Contact Pulse Echo / Contact /
  Immersion) — same swap.
- Couplant → VUTM_COUPLANT_SUGGESTIONS (Gel / Oil / Glycerine / Water /
  Grease) — same swap (superset of the metrology UT_COUPLANTS).
- Surface Preparation → DPT_SURFACE_PREPARATION_OPTIONS (Grinding / Buffing /
  Wire Brushing) — the Piping DPT/MPT list, with Other / Custom retained.
- Calibration Block Dimension / MOC → CALIBRATION_BLOCK_OPTIONS (the five
  canonical blocks the Piping Weld Scan field selects from) — plain Select,
  stored legacy free-text stays selectable (calibrationBlockOptionsWithLegacy).
- Probe-grid Frequency → UT_FREQUENCIES (2 / 2.25 / 4 / 5 / 10 Mhz) from the
  metrology UT probe table — Select with the stored free-text value kept
  selectable. Applied to both Vessel UT and Tank UT probe grids.

### Deliberately unchanged (no existing list / different meaning / free text)
- Equipment Serial Number, Testing Standard, Acceptance Criteria, UT
  Procedure, Cable Length and Type, Surface Finish (no list exists in any
  form), Surface Temperature (numeric °C), probe Size (element diameter in
  mm Ø — the metrology UT_PROBE_SIZES are crystal dimensions, a different
  meaning), probe S.No.

### Dropdown design now matches Piping
- All eight UT selects use the same shadcn Select / ConsumableSelector
  markup as the Piping forms (h-8 trigger, same borders/radius/font;
  h-8 text-xs inside the probe grid). Menus render in a portal, so they
  open over table cells without clipping; keyboard type-ahead works; the
  selected value stays visible; ConsumableSelector keeps an Other / Custom
  input and a — None — clear option.
- ConsumableSelector now also accepts plain string lists (normalized
  internally), so Vessel UT and Tank UT share one component with the Weld
  Scan sections.

### Tests
- Seeded VESSEL_UTM + TANK_UTM reports with legacy free-text values
  (Krautkramer / USM Go / custom calibration block / "2 MHz"): all render
  correctly — non-preset makes/models open in Other / Custom mode with the
  stored text; legacy calibration block and frequency values appear as
  selectable options alongside the presets; presets (Dual Element, Gel,
  Wire Brushing, Contact Pulse Echo) show as selected.
- Editor menus inspected: crystal = Dual/Single Element; calibration block
  = 5 canonical blocks + legacy value; frequency = 5 metrology values +
  legacy value. Tank editor identical to vessel.
- PDFs exported (200) and values render unchanged (PDF code untouched).
- tsc clean for the form view; test reports deleted afterwards.

## Round 34 — UT thickness measurement tables (Vessel UT + Tank UT)

Shared rules live in `src/lib/vutm-rows.ts` and are used by both report
types (editor + PDF):

1. **Component ID follows Component Type.** Nozzle rows offer N1, N2, N3,
   N4, Custom; every other type offers Custom only. Picking Custom reveals
   a free-text input (with a back button to the preset picker). Changing
   the Component Type clears a predefined N1–N4 ID that is no longer
   valid; legacy stored IDs (a saved N1–N4 on a non-Nozzle row, or old
   plate labels like "Plate-3") stay visible — non-preset IDs reopen in
   Custom mode with their saved text. Tank rows gained this picker (they
   previously had a free datalist input); legacy plate labels are never
   rewritten.
2. **Nominal Thickness shows its unit.** The value is displayed as
   "17.48 mm" in the editor cells (a small unit label next to the input)
   and in the PDF. A stored value that already carries "mm" (legacy free
   text) is shown as-is — no duplicate units.
3. **Carbon Steel schedule options are now exact:** 10, 20, 30, 40S, STD,
   40, 60, XS, 80, 100, 120, 140, 160, XXS — replacing the chart-filtered
   list for Carbon Steel rows in both tables. Stainless Steel keeps the
   chart-driven B36.19M list (WT auto-populate unchanged) and Custom MOC
   keeps the free-text input. Stored labels like "SCH 40" display as "40";
   a legacy label outside the set stays selectable. Switching MOC
   revalidates the Schedule: to Carbon Steel keeps only in-set values
   (otherwise cleared so the user selects again, with the existing
   "no chart value" hint when the WT lookup fails); to Stainless/Custom
   keeps the previous behavior.
4. **Readings stack vertically with separators.** Vessel reading slots
   moved from a horizontal strip to the tank's vertical layout; both tables
   now show a subtle dashed separator between consecutive readings (editor)
   and a light-gray separator line between readings in the PDF (row height
   accounts for the gaps; single readings stay clean). Per-reading delete
   and the Add Reading button are unchanged.
5. **Minimum Thickness (mm)** heading verified in both editors and in the
   PDF output (already present; unchanged).

Files changed: `src/lib/vutm-rows.ts` (VUTM_CS_SCHEDULE_OPTIONS,
utmIsValidCsSchedule, utmIsNozzleType, utmFormatMm),
`src/components/views/pipeline-report-form-view.tsx` (vessel + tank tables),
`src/lib/pdf/pipeline-report.ts` (vessel + tank PDF tables). Also fixed two
pre-existing display bugs in the vessel table while verifying: a stray
"/* ─── HORIZONTAL … */" JS comment rendering as literal page text, and
"12 O&apos;clock" showing raw (HTML entity inside a JS string).

Tests: seeded VESSEL_UTM/TANK_UTM rows (Nozzle+CS+SCH 40 multi-readings,
legacy Shell+N3, Plate-3/"ODD"/"12 mm"); verified in the editors — ID
options per type + revalidation, exact CS schedule menus, MOC-change
revalidation (CS→SS cleared an out-of-chart schedule; tank MOC away from CS
kept free text), mm unit with no duplicates, vertical readings with
separators; Save Draft persisted rows unchanged; both PDFs exported (200)
and inspected — values, units, stacked readings and separators render
correctly; wall loss / minimums unchanged. tsc clean; test reports deleted.

# Round: UT drawings + captions + MPT alignment + Tank UT Custom + section removal

1. **Drawing pages cleaned (all UT drawing sections — Piping/Vessel/Tank UT).**
   The drawing page header (drawing title, "Drawing No | Revision | Type |
   Page x of y", client—plant line) and the bottom filename·EXT line are
   REMOVED. Each drawing page now shows: the shared company page header
   (logo + report title, unchanged), the drawing image fitted/centered in
   the printable area, an editable caption directly below the image, and a
   footer with only the page number. Placeholder pages (missing/unsupported
   files) follow the same layout.
2. **Editable drawing captions.** New `caption` column on
   DrawingInspectionLink (prisma db push applied). Captions default to
   "Drawing 1", "Drawing 2", … per report; the editor shows a Caption input
   on every drawing tile (placeholder = the automatic default) and persists
   edits immediately via a new PATCH handler on
   /api/pipeline-inspections/[id]/drawings. The caption travels into the PDF
   (pdf route + approve route both pass it; cache fingerprint + the client
   review-preview signature include it so edits refresh the PDF).
3. **Photographs never share a page with drawings/body.** The photo gallery
   again always starts on a fresh page (a regression had let it flow onto
   the page that just ended). The drawings loop also resets the layout
   cursor so body content can never draw on top of a drawing page
   (startBodyOnFreshPage / thickness heading now assign the returned
   cursor). Review-preview cache key now reads drawingLinks (raw API shape)
   as well, so drawing changes invalidate stale reviews.
4. **Equipment Type / Inspection / Orientation block removed** from the
   Vessel UT and Tank UT PDF bodies (it was drawn above "UT Thickness
   Measurement Parameters"). Page header → section 1 flows directly; the
   on-screen preview uses the same PDF.
5. **MPT table alignment fixed in all four MPT reports.** Vessel/Tank MPT
   "Testing Details" tables took an exact remainder for the Observation
   column (was Math.max(80,…), making portrait tables 5pt wider than the
   margins with header/body right borders misaligned). PIPELINE_MPT results
   table: custom columns now shrink (min 34pt) and Remarks takes the exact
   remainder, so the table always ends at the right margin (was Math.max(100)
   → overflowed with ≥1 custom column). drawDptTableHeader now sizes its
   band from the column sum (identical to body rows) and drawDptRow lost its
   second, conflicting outer border. Metro MPT audited — widths exact.
6. **Tank UT Component ID Custom fixed.** Selecting "Custom" now flips a
   UI-only componentIdCustom flag and reveals a text input (with the
   N1–N4/Custom back button), exactly like Vessel UT — previously picking
   Custom did nothing and no input could ever appear. The flag is stripped
   on save and re-derived on load; the word "Custom" is never stored.
   App-wide Custom audit: ConsumableSelector, metro shared select, DPT
   select control, vessel MOC/type/ID flags and Weld Scan size all already
   reveal text inputs and never save the literal option word.

Files: prisma/schema.prisma (+caption), src/app/api/pipeline-inspections/[id]/
drawings/route.ts (PATCH), .../pdf/route.ts + approve/route.ts (caption passthrough
+ fingerprint), src/lib/pdf/pipeline-report.ts (drawing pages, captions, gallery
fresh page, y sentinel, UT block removal, MPT widths, header/row helpers),
src/components/views/pipeline-report-form-view.tsx (caption input + PATCH,
tank componentIdCustom flow), src/components/views/pdf-page-preview.tsx
(signature). Verified: seeded VUTM (2 drawings + photo, captions default),
TUTM (custom caption "Tank shell layout DWG-104", custom ID P-7), PMPT (2
custom columns + long-text rows) — PDFs inspected page by page: drawing pages
clean with captions + page-number footers, gallery on own page, no Equipment/
Orientation block, MPT tables within margins; P-7/P-7-style custom IDs and
captions persisted. tsc: no new errors. Test reports deleted.

# Round: captions above drawings + heading/table pagination + 12pt table font

1. **Drawing captions now sit ABOVE the drawing** (drawDrawingImagePage +
   drawDrawingPlaceholder) — bold, centered, right under the company page
   header; the image area shrinks accordingly. Automatic "Drawing 1/2/…"
   numbering and editable captions unchanged.
2. **Headings travel with their tables (all 12 report types).** Root cause:
   section headings were drawn before the table with only small fixed
   estimates, and several blocks had a SECOND page-break check after the
   heading (measuring the real header height) — when it fired, the heading
   stayed behind alone. Fixes in src/lib/pdf/pipeline-report.ts:
   - VESSEL_UTM + TANK_UTM "UT Thickness Measurement Readings" (the exact
     case in the client's screenshot): heading + "Component Measurements"
     sub-heading + table header + first row now guarded as ONE block before
     anything is drawn; the old weak `y + 24 + 30` guard is gone.
   - VESSEL/TANK MPT "Testing Details": real header height measured BEFORE
     the heading; post-heading break removed.
   - PIPELINE_MPT "MPT Inspection Results": same measure-first restructure.
   - VESSEL/TANK MPT "Consumable Details" (×3 copies): heading moved after
     the exact gridHeaderHeight measurement.
   Already-correct sites verified (no change needed): all DPT tables +
   procedure/consumable helpers, PIPELINE_WELD_SCAN drawWsMultiColTable,
   Vessel/Tank Weld Scan probe + details + parameters, all parameter
   label/value grids, thickness tables, certificates, photo gallery.
3. **12pt table content.** The PDF already draws every table body at 12pt
   Calibri (TABLE_BODY_FONT / DPT_TABLE_FONT = 12) — verified by measuring
   glyph boxes in exported PDFs (14.65pt bbox = 12pt Carlito) on UT and MPT
   tables. In the EDITOR, `.report-table-font` already forces 12pt Calibri
   on th/td/input/select/textarea; radix SelectTriggers (dropdown-selected
   values inside tables) are <button> elements and were NOT covered — the
   CSS block now covers [data-slot="select-trigger"] and its value span at
   12pt Calibri too. Headers/headings/captions untouched.

Verification: seeded VESSEL_UTM (2 drawings + photo + rows) and TANK_UTM
(custom caption "Tank shell layout DWG-104") — captions render above
drawings; the readings heading + table share one page (was: heading alone on
p6, table on p7). Scripted audit `scripts/audit_pagination.py` exported a
PDF for EVERY one of the 12 report types (79 pages total) and found 0 orphan
headings and 0 near-blank pages. tsc: no new errors. Test reports deleted.

Files: src/lib/pdf/pipeline-report.ts (drawing page layout, pagination
guards ×7 sections), src/app/globals.css (select-trigger 12pt).

# Round: darker report content text (charcoal)

Content text darkened across all report types per client request:
- PDF: new shared constant `CONTENT_TEXT = "#2b2b2b"` in pipeline-report.ts;
  applied to content-toned text that was lighter than charcoal — bold table
  values in Vessel/Tank UT grids (#333), signature-block label/designation/
  date (#666/#444), TOC index entries (#374151), empty-table notes (#6b7280),
  photo captions (#333) and photo fallback text (#444). Pure-black body text
  (#000), section headings + table headers (#1f2937), footers, placeholders
  and Accepted/Rejected status colours untouched.
- Editor: `.report-table-font` body cells/inputs/selects/textareas and
  select-trigger value spans pinned to #333333 (th/labels keep colour;
  status spans keep their own classes). The Review tab renders the exported
  PDF, so the preview follows automatically.
- Metro reports already draw tables at #000 — nothing lighter found there
  (its #666 is a footer page number, kept).

Verification (scripts/verify_dark_text.py): decompressed the content streams
of exported TANK_MPT + PIPELINE_THICKNESS PDFs — 64 ops at the new #2b2b2b,
0 leftovers of the old #333/#374151/#444/#6b7280, headings #1f2937 (53 ops)
and body #000 (929 ops) intact. Rendered pages inspected: design unchanged.
Also fixed a leftover variable rename in the TANK_MPT details table
(realVHeaderH -> realVHeaderH0) that tsc flagged.

Files: src/lib/pdf/pipeline-report.ts, src/app/globals.css.

# Round: RLA module — fifth main category (Remaining Life Assessment)

New module added alongside Piping / Vessel / Tank / Metro. Nothing in the
four existing modules was modified (new files + additive schema only).

- DB: new `RlaAssessment` table (backup taken first: db/backups/custom.db.before_rla_*),
  additive `prisma db push`; Client gained an optional `rla` scope flag.
  Existing data untouched (100 pipeline + 31 metro rows verified after push).
- lib/rla-form.ts: shared RLA form model (main image path + three
  sign-off blocks), pure module like metro-form.ts — future RLA sections
  extend it.
- lib/pdf/rla-report.ts: first-page PDF generator — same header as the
  Piping/Vessel/Tank pages (ArunTech logo left, company name + title
  centered, dynamic client logo right), large framed main image (aspect
  preserved, centered, frame hugs the image), three-column sign-off
  (Inspected/Reviewed/Approved By with signature image or signing line),
  footer page number only. NO information table (confirmed client spec).
- API: /api/rla (list/create), /api/rla/[id] (get/put/delete),
  /api/rla/[id]/upload (main + signature image upload/replace/remove +
  GET bytes), /api/rla/[id]/pdf (same persisted-at-approval contract),
  /api/rla/[id]/actions (submit/approve/return/revise workflow).
  /api/clients gained ?scope=rla (RLA form currently lists all clients).
- UI: RLA card in the module selector (Stage 1, rose accent) + first-page
  option (Stage 2); new rla-report-form-view (creation step, image
  manager with upload/replace/remove + instant preview, sign-off editor,
  save, export); rla-report-detail-view (pdf.js preview + workflow);
  Report History merges RLA rows; store + page.tsx wired.
- Fixed en route: phantom second page from a pdfkit footer line-break
  (footer drawn width-less like pipeline-report documents).
- Verification: tsc clean for all touched files; live e2e (create →
  upload 532 KB image → save sign-off → export PDF 1 page → image bytes
  served → submit → approve with frozen PDF); headless-browser run of the
  real UI (selector card → creation → editor → history row → live pdf.js
  preview with dynamic client logo); pipeline/metro PDFs + lists still
  200. One example report kept: ATL/RLA/2026/LIVE-01 (Draft).

Files: prisma/schema.prisma, src/lib/rla-form.ts, src/lib/pdf/rla-report.ts,
src/app/api/rla/**, src/components/views/rla-report-form-view.tsx,
src/components/views/rla-report-detail-view.tsx,
src/components/views/pipeline-report-type-selector-view.tsx,
src/components/views/pipeline-reports-list-view.tsx,
src/components/ui/report-detail-header.tsx, src/lib/store.ts,
src/app/page.tsx, src/app/api/clients/route.ts.

# Round: RLA page-2 sections (Result / Observation and Summary / heading placeholders)

- lib/rla-form.ts: sections model — `result` + `observationSummary` rich-text
  sections (shared "RT1:" run model), `remanentLifeSummary` and
  `remanentLifeCalculation` (+ 7 subheadings, exact client wording/order) as
  heading-only sections. Every section carries `enabled`; normalize merges
  older formState with defaults (nothing lost for existing RLA rows).
- lib/pdf/rla-report.ts: pages 2+ flow — Result and Observation and Summary
  drawn through the shared drawRichBlock engine (same fonts/sizes 14/12,
  1.28 line-height, justification, colours, highlights as the other reports),
  heading-only sections printed without content, keep-with-content rule
  applied (heading + ~3 lines must fit or both move to a new page), footer
  "Page N" on every page. Excluded (enabled=false) sections never render;
  empty rich sections stay hidden like the other families. Exported
  pipeline-report.ts rich helpers (parseRt1/sanitizeRt1Segs/drawRichBlock/
  richBlockHeight/PdfRtSeg) — additive exports only.
- rla-report-form-view.tsx: two large RichTextArea editors with the shared
  floating toolbar (bold/italic/underline/colour/highlight/justify/undo/redo),
  read-only RichTextDisplay when not editable, − remove control beside every
  optional section heading (incl. the 7 subheadings), "Removed sections"
  restore panel; CardHeader flex fix (`!flex`) so controls sit beside titles.
- Verified live: e2e (all-enabled export = 2 pages, 13 headings in exact
  order; excluded sections absent from PDF; restore brings data back; RT1
  value round-trips), headless-browser walk-through (typed selection pops the
  toolbar, remove → restore panel → restore, live preview shows "2 pages").
  LIVE-01 ships with sample Result/Observation text (editable) and every
  section enabled.

Files: src/lib/rla-form.ts, src/lib/pdf/rla-report.ts,
src/lib/pdf/pipeline-report.ts (exports only),
src/components/views/rla-report-form-view.tsx.

# Round: RLA page-by-page wizard (same workflow as Piping / Vessel / Tank)

- rla-form.ts: RlaDrawing model (id/heading/caption/imagePath/enabled) +
  drawings array in formState; renumberRlaDrawings renumbers auto-named
  "Drawing N" headings among enabled entries (custom headings untouched);
  normalize adds drawings (older rows get one empty page 5); upload kinds +
  "drawing".
- rla-report.ts: wizard-mirroring PDF — 1 cover · 2 auto TABLE OF CONTENTS
  with EXACT page numbers (two-pass generation, same architecture as
  pipeline-report: pass 1 into a sink collects section/drawing start pages,
  pass 2 draws the TOC from collected entries) · 3 Result / Observation and
  Summary / Remanent Life Summary · 4 calculation on its own fresh page ·
  5+ one drawing per page (heading above, caption below, aspect preserved,
  faint frame, vertically centered). Excluded sections/drawings never reach
  PDF or TOC; no blank pages (page 3 created lazily).
- rla-report-form-view.tsx: full wizard rework — circular step indicator
  (amber active / emerald ✓ done / grey upcoming, "Page N of M — label"),
  only the current page rendered, Previous + Save & Next on every page
  (both save before navigating; failed save stays on page), auto-TOC
  preview page, drawing pages with heading field, drag-drop upload zone /
  preview with Replace / Remove, caption field, Add Drawing; removed
  drawings leave the wizard (clamped step, data restorable); by-id drawing
  handlers; saveAll override for same-tick array changes.
- upload route: kind=drawing — POST stores file (+replacePath unlink,
  metadata stays in formState PUT), GET streams by path, DELETE unlinks.
- Verified: e2e 7/7 (persist, upload, 6-page structure, TOC numbers == real
  pages, removal renumber + TOC shift, exclusion absence, round-trip);
  browser walk-through (indicator, one page at a time, Save & Next 1→6,
  Add Drawing → page 7, remove → page 6 + restore panel, restore → page 7,
  Previous); PDF pages visually checked (TOC style, drawing page layout);
  tsc clean.

Files: src/lib/rla-form.ts, src/lib/pdf/rla-report.ts,
src/app/api/rla/[id]/upload/route.ts,
src/components/views/rla-report-form-view.tsx.

# Round: complete local-runnable export

- Portability: 22 hard-coded /home/z/my-project path literals (storage dirs,
  client/service logos, Geist PDF fonts) now resolve from process.cwd() via
  new src/lib/workspace-root.ts — identical behavior in the sandbox (verified
  with smoke tests after a dev-server restart: client logo, RLA drawing
  fetch, RLA PDF 6 pages, pipeline PDF 6 pages) and runnable from any
  checkout directory.
- README.md added at the project root (Node version, install, env config,
  SQLite database, prisma generate, dev server, storage dirs, known
  limitations: npm run build type-check blocked by pre-existing legacy
  experiment code; dev mode fully functional).
- .env.example added (DATABASE_URL placeholder only; the real .env with its
  machine-specific absolute path is intentionally not shipped).
- scripts/export_project.py exports the full workspace to
  download/ArunTech_Complete_Application_Latest.zip with a consistent SQLite
  backup snapshot, documented exclusions (node_modules/.next/.git, sandbox
  tooling dirs, logs, heap dump) and full validation (CRC, 1:1 namelist vs
  tree, 15/15 report types, storage 592/592, extraction + DB readability).
