# Arun Tech — Project Component Map

Repository: https://github.com/Sheerentaj29/ArunTech.git — branch `main`, commit `6f21ec03` (`Initial commit - Complete ArunTech Inspection Application`). Restored to `/home/z/my-project/ArunTech/` and running on the development server (port 3000).

The app is a **single-page Next.js application**: one route (`src/app/page.tsx`) that swaps view components managed by a Zustand store (`src/lib/store.ts`, `ViewKey` union). There are no page URLs per screen; navigation is in-app state. API endpoints are real Next.js routes.

## 1. Application entry & shell

| Component | Location | Role |
|---|---|---|
| Root page | `src/app/page.tsx` | Renders the login screen or the authenticated shell |
| Root layout | `src/app/layout.tsx` | Fonts (Geist), metadata, toaster |
| Sidebar | `src/components/layout/sidebar.tsx` | Nav: dashboards, Report History, Clients & Plants, Employees, Drawings, Audit Log, Set Password |
| View state store | `src/lib/store.ts` | Zustand: `ViewKey` navigation, report drafts, current user |
| API client | `src/lib/api-client.ts` | Fetch wrapper used by all views |

## 2. Views (screens) — `src/components/views/`

| ViewKey | File | What it shows |
|---|---|---|
| `admin-dashboard` | `admin-dashboard-view.tsx` | Admin dashboard (counts, approvals, users) |
| `employee-dashboard` | `employee-dashboard-view.tsx` | Employee dashboard (my reports, tasks) |
| `clients` | `clients-view.tsx` | Clients & plants management + logo upload |
| `employees` | `employees-view.tsx` | Employee management (admin) |
| `audit-logs` | `audit-log-view.tsx` | Audit log viewer |
| `drawings` | `drawings-view.tsx` | Engineering drawing register (upload, revisions, links) |
| `pipeline-reports` | `pipeline-reports-list-view.tsx` | Report History list (Piping + Vessel + Tank) with filters |
| `pipeline-report-type-selector` | `pipeline-report-type-selector-view.tsx` | 3-step wizard: Equipment (Piping/Vessel/Tank/Metro) → Test type → Vessel orientation (VESSEL_UTM only) |
| `pipeline-report-form` | `pipeline-report-form-view.tsx` (11,805 lines) | The full report editor for all 12 Piping/Vessel/Tank types: header, UT thickness tables, DPT/MPT/Weld-scan tables, drawings, photos, certificates, sign-off, review & approval |
| `pipeline-report-detail` | `pipeline-report-detail-view.tsx` | Read-only report detail + PDF preview |
| `metro-report-form` | `metro-report-form-view.tsx` (1,175 lines) + `metro-report-form-ui.tsx` (687 lines) | Metro MPT/DPT/UT/WPQT editor (independent storage) |
| `metro-report-detail` | `metro-report-detail-view.tsx` | Metro report detail + PDF preview |
| (history) | `report-history-view.tsx` | Report revision history |
| (imports) | `import-view.tsx` | Excel/CSV bulk import wizard |
| (equipment) | `equipment-list-view.tsx`, `equipment-form-view.tsx`, `equipment-detail-view.tsx` | Equipment master (list/form/detail) |
| (inspections) | `inspections-view.tsx` | Legacy inspection list (Inspection model, unused by the 5 modules) |
| (pdf preview) | `pdf-page-preview.tsx` | In-browser PDF page renderer (pdf.js) used by both detail views |

## 3. Module → component mapping (the five modules)

| Module | Status in repo | Where |
|---|---|---|
| Piping | ✅ Fully present | Type selector `PIPING_OPTIONS` → `pipeline-report-form-view.tsx` → `src/lib/pdf/pipeline-report.ts` (report types `PIPELINE_DPT/MPT/WELD_SCAN/THICKNESS`) |
| Vessel | ✅ Fully present | `VESSEL_OPTIONS` (+ orientation step for `VESSEL_UTM`) → same editor/PDF (`VESSEL_DPT/MPT/WELD_SCAN/UTM`) |
| Tank | ✅ Fully present | `TANK_OPTIONS` → same editor/PDF (`TANK_DPT/MPT/WELD_SCAN/UTM`) |
| Metro | ✅ Fully present | `METRO_OPTIONS` → `metro-report-form-view.tsx` → `src/lib/pdf/metro-report.ts` (`METRO_MPT/DPT/UT/WPQT`) |
| RLA | ⚠️ NOT in GitHub repo | No code, route, model or data exists in the repository — the separately-developed first page was not part of this GitHub history |

## 4. Report / PDF generation components

| File | Role |
|---|---|
| `src/lib/pdf/pipeline-report.ts` | PDF generator for all Piping/Vessel/Tank reports (pdfkit; Calibri via embedded Carlito; 12 pt body; two-pass TOC; drawings, photo galleries, certificate pages, sign-off, page numbers; orphaned-heading page-break logic) |
| `src/lib/pdf/metro-report.ts` | PDF generator for the four Metro official-document reports (own header band, approval block, page numbers) |
| `src/lib/pdf/gen-worker.ts` | Worker wrapper to run generation off the request thread |
| `src/lib/report-frontpage.ts` | Shared front-page building blocks |
| `src/lib/thickness-tables.ts` | UT thickness table model (clock positions, minimums) |
| `src/lib/vutm-rows.ts` / `src/lib/vessel-ut-reference.ts` | Vessel UT row model + orientation references |
| `src/lib/measurement-utils.ts` | Measurement rounding/minimum computation |
| `src/lib/dpt-units.ts` | DPT units handling |
| `src/lib/metro-form.ts` / `src/lib/metro-result-columns.ts` | Metro form state + removable result-column model shared by form/preview/PDF |
| `src/components/ui/download-pdf-button.tsx` | PDF download button |
| `src/components/views/pdf-page-preview.tsx` | pdf.js-based page preview (uses `public/pdf.worker.min.mjs`) |

## 5. API endpoints — `src/app/api/` (all Next.js route handlers)

| Endpoint(s) | Methods | Purpose |
|---|---|---|
| `auth/route.ts` | POST login, GET session, DELETE logout | bcrypt + session cookie; rate-limited |
| `auth/google/route.ts`, `auth/google/callback/route.ts` | GET | Google OAuth sign-in (PENDING accounts need admin approval) |
| `auth/set-password/route.ts` | POST | First-time password set for Google accounts |
| `clients`, `clients/[id]`, `clients/[id]/logo`, `clients/[id]/logo/raw` | CRUD | Client master + logo upload/serve |
| `plants`, `plants/[id]` | CRUD | Plant master |
| `users`, `users/[id]` | CRUD | Employee/user management (admin) |
| `pipeline-inspections` | GET list (filters/pagination), POST create | Piping/Vessel/Tank reports |
| `pipeline-inspections/[id]` | GET full, PUT header, DELETE | Report fetch/update |
| `pipeline-inspections/[id]/measurements`, `/measurements/[mid]` | CRUD | UT thickness rows |
| `pipeline-inspections/[id]/vessel-thickness`, `/vessel-thickness/[rowId]` | CRUD | Vessel UT rows |
| `pipeline-inspections/[id]/thickness-tables/[tableId]` | PUT | UT table settings |
| `pipeline-inspections/[id]/visual-observations`, `/[oid]` | CRUD | Visual inspection observations |
| `pipeline-inspections/[id]/dpt-observations`, `/[oid]` | CRUD | DPT observations |
| `pipeline-inspections/[id]/photos`, `/[photoId]`, `/[photoId]/raw`, `/primary-photo` | CRUD/serve | Report photographs |
| `pipeline-inspections/[id]/certificates`, `/[certId]`, `/[certId]/raw` | CRUD/serve | Equipment & personnel certificates |
| `pipeline-inspections/[id]/drawings` | GET/POST/DELETE | Drawing links per report |
| `pipeline-inspections/[id]/pdf` | GET | On-the-fly PDF generation |
| `pipeline-inspections/[id]/revisions/[rid]/pdf` | GET | Revision snapshot PDF |
| `pipeline-inspections/[id]/submit`, `/approve`, `/return`, `/revise`, `/override` | POST | Draft → Review → Approved workflow (+ admin override) |
| `metro-inspections`, `metro-inspections/[id]` | CRUD | Metro reports |
| `metro-inspections/[id]/actions` | POST | Submit/approve/return/revise actions |
| `metro-inspections/[id]/pdf` | GET | Metro PDF generation |
| `metro-inspections/[id]/photos`, `/[photoId]`, `/[photoId]/raw` | CRUD/serve | Metro photographs |
| `drawings`, `drawings/[id]`, `drawings/[id]/revisions/[rid]/download`, `drawings/[id]/download`, `drawings/[id]/preview` | CRUD/serve | Engineering drawing register |
| `equipment`, `equipment/[id]`, `equipment/[id]/inspections`, `equipment/catalog` | CRUD | Equipment master + catalog |
| `pipe-standards`, `pipe-standards/[id]` | CRUD | Pipe standard reference data (nominal wall thickness) |
| `component-types`, `component-types/[id]` | CRUD | Component type reference data |
| `dashboard`, `admin-summary`, `employee-summary` | GET | Dashboard aggregates |
| `audit-logs` | GET | Audit trail |
| `import-export/template`, `/preview`, `/commit` | GET/POST | Bulk Excel/CSV import |
| `settings/service-logo` | GET/POST | Arun Tech service logo |
| `client-logo/[slug]` | GET | Public client logo by slug |
| `route.ts` (health) | GET | API root |

## 6. Database models — `prisma/schema.prisma` (SQLite, 21 models)

| Model | Purpose |
|---|---|
| `User` | Accounts: ADMIN/EMPLOYEE (+INSPECTOR/APPROVER aliases), Google OAuth fields, password state |
| `Client` | Client master (`metro` flag scopes Metro dropdown) + `logoPath` |
| `Plant` | Client plants |
| `Equipment` | Equipment master (dimensional data, category) |
| `Inspection` | Legacy inspection table (not used by the 5 modules) |
| `AuditLog` | Full audit trail (3,959 rows) |
| `PipeStandard` | 80 pipe standards (nominal wall thickness) |
| `ComponentType` | 6 component types |
| `PipelineInspection` | One Piping/Vessel/Tank report incl. header data, description blocks, sign-off, status, revision no. (100 rows) |
| `ThicknessMeasurement` | UT thickness rows (clock positions) |
| `VisualInspectionObservation` | Visual inspection rows |
| `ReportRevision` | Immutable approved-revision snapshots (+ MetroReportRevision for Metro) |
| `ReportPhoto` | Report photographs (222) |
| `MetroInspection` / `MetroPhoto` | Metro reports (31) and photos (30) |
| `EngineeringDrawing` / `DrawingRevision` / `DrawingInspectionLink` | Drawing register (19 drawings, 19 revisions, 11 links) |
| `InspectionCertificate` | 72 equipment/personnel certificate files |
| `DptObservation` | 29 DPT observation rows |

Migrations: `prisma/migrations/0001_initial_schema.sql`, `0002_immutable_approved_revisions.sql`.
Live database: **`db/custom.db`** (committed to GitHub — real data, not reset). Approved-PDF archive: `db/approved-pdfs/`.

## 7. Shared styles & UI kit

| Item | Location |
|---|---|
| Tailwind 4 config | `tailwind.config.ts`, `postcss.config.mjs`, `src/app/globals.css` |
| shadcn/ui components (48) | `src/components/ui/` (button, table, dialog, select, tabs, …) |
| Radix primitives | `package.json` `@radix-ui/*` |
| Rich text editor with justification | `RichTextArea` inside `pipeline-report-form-view.tsx` (bold/italic/underline + Justify, `defaultJustify` for Description / Observations / Results / Conclusion) |
| Client logo mapping (54 verified entries) | `src/lib/client-logo-mapping.ts` → files in `storage/logos/` |

## 8. Uploads & generated files (all committed to GitHub)

| Folder | Contents | Files |
|---|---|---|
| `storage/photos/` | Inspection photographs (240 MB) | 373 |
| `storage/certificates/` | Equipment & personnel certificates (65 MB) | 119 |
| `storage/drawings/` | Engineering drawings (8.5 MB) | 19 |
| `storage/logos/` | Client logos (5.4 MB) | 6 |
| `storage/pdfs/` | Generated report PDFs (2.7 MB) | 4 |
| `db/approved-pdfs/` | Approved-report archive | 1 |
| `public/` | Arun Tech logo (`aruntech-logo.png`, `logo.svg`), icons, pdf.js worker | — |

**Path note:** the database stores absolute file paths under `/home/z/my-project/storage/...` (the original development workspace). The restored app lives at `/home/z/my-project/ArunTech/`, and two symlinks (`/home/z/my-project/storage` → `ArunTech/storage`, `/home/z/my-project/db` → `ArunTech/db`) make every stored path resolve. All 393 referenced files verified present — zero missing.

## 9. Tests & docs in the repo

| Item | Location |
|---|---|
| Runtime smoke-test scripts | `tests/database-runtime-build.sh`, `tests/python-runtime-build.sh`, `tests/python-runtime-container.sh` |
| DB backup/restore procedure | `docs/restore-procedure.md` |
| Change log (2,000+ lines, all corrections) | `CHANGES.md` |
| Development work log | `worklog.md` |
| Application README | `README.md` |

## 10. Corrections verified in the restored code (Phase-4 checklist)

| Correction | Evidence |
|---|---|
| Calibri font for table sections | Carlito TTFs registered as Calibri faces in both PDF generators (`metro-report.ts:74-80`, `pipeline-report.ts:88-95`) |
| 12 pt table content font | `FONT_SIZE_BODY = 12` (`pipeline-report.ts:135`), 12 pt-era column widths noted at `pipeline-report.ts:5839` |
| Text justification toolbar | `RichTextArea` with `defaultJustify` on Description/Observations/Results/Conclusion (`pipeline-report-form-view.tsx:~10770-10820`) |
| Separate Observation & Result columns | `src/lib/metro-result-columns.ts` (removable column model shared by form/preview/PDF); result dropdowns in tables |
| Accepted / Rejected dropdown styling | `RESULT_STATUS_OPTIONS` with emerald/red classes (`pipeline-report-form-view.tsx:1241-1252`) |
| No overlapping headers / column widths / wrapping | `CHANGES.md` §1651+ (overlap root-cause fixes); width comments at `pipeline-report.ts:5839` |
| Page breaks keep headings with tables | orphan-prevention logic at `pipeline-report.ts:2679, 2869, 3623, 3989, 4051, 4474` |
| Drawing captions above drawings + auto numbering | `updateDrawingCaption` (`pipeline-report-form-view.tsx:3990`), default caption “Drawing 1/2/3…” (`pipeline-report.ts:5233`) |
| UT layout: Equipment Type / Inspection / Orientation lines removed | “── REMOVED” markers at `pipeline-report.ts:3504` and `:4370` |
| Sign-off sections | sign-off block positioned above footer (`pipeline-report.ts:1379-1387`) |
| Footer & page numbering | page-number band, two-pass TOC with exact page numbers (`pipeline-report.ts:978-994`) |
| Dashboard / auth / approval workflows | login + Google OAuth, Draft → Submitted for Review → Approved/Returned/Revise/Override routes and audit logging — all present and live-tested |

## 11. How to run locally

```bash
cd /home/z/my-project/ArunTech
npm install                 # Node 20+ (Node 24 used here)
npx prisma generate
echo 'DATABASE_URL="file:/home/z/my-project/ArunTech/db/custom.db"' > .env
npm run dev                 # http://localhost:3000
```

Login (preview): `preview-admin@inspections.demo` / `ArunTech#Preview2026` (ADMIN — added additively for preview access). Original accounts keep their original bcrypt passwords.
