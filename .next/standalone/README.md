# ArunTech — Complete Application (Latest)

Full source code + database + all uploaded assets. Extract, open the folder in
VS Code, install, run — everything below.

## 1. Requirements

- **Node.js 20 or newer** (LTS recommended; the dev script also runs fine under
  Bun ≥ 1.1 if installed — either runtime works, npm is enough).
- npm 10+ (ships with Node 20).

## 2. Install dependencies

```bash
npm install
# or:  bun install
```

Both lockfiles are included (`package-lock.json` and `bun.lock`); use one
package manager consistently.

## 3. Configure environment variables

```bash
cp .env.example .env
```

Then edit `.env` and set an **absolute** path to the database file:

```
DATABASE_URL="file:/absolute/path/to/this/project/db/custom.db"
```

The shipped `db/custom.db` already contains the real application data —
point `DATABASE_URL` at it and you keep every client, equipment, report,
inspection history and uploaded-file association. Optional: Google sign-in
variables (see `.env.example`) — leave unset for email/password login.

> `.env.example` contains placeholder values only; no secrets are shipped.

## 4. Database

- Engine: **SQLite** via Prisma (`prisma/schema.prisma`).
- The live database is `db/custom.db` (plus dated backups under `db/`).
- Do **not** delete `db/custom.db` — it is your data.

## 5. Prisma generate & safe migrations

```bash
npx prisma generate          # regenerate the client (required after install)
npx prisma migrate status    # check migration state against db/custom.db
```

The schema's history lives in `prisma/migrations/*.sql`. If Prisma reports the
database is missing migration records, baseline it instead of pushing a fresh
schema (that would wipe data):

```bash
npx prisma migrate resolve --applied 0001_initial_schema.sql
npx prisma migrate resolve --applied 0002_immutable_approved_revisions.sql
```

Only create new migrations with `npx prisma migrate dev --name <change>` after
backing up: `cp db/custom.db db/backups/custom.backup-$(date +%Y%m%d-%H%M%S).db`.

## 6. Start the development server

```bash
npm run dev
```

## 7. Access the app

Open **http://localhost:3000** and sign in with your existing credentials
(they live inside `db/custom.db`).

## 8. Uploads & storage directories

All uploaded/generated assets live under `storage/` (~500 MB shipped):
`storage/logos/clients` (client logos), drawings, photographs, equipment and
inspector certificates, report templates and approved PDFs — original folder
structure preserved. The app resolves this root from `src/lib/storage-paths.ts`
which uses `process.cwd()`, so run `npm run dev` from the project root. To move
storage elsewhere, set the `STORAGE_ROOT` environment variable to an absolute
path; the folder layout inside it must stay the same.

## Included top-level layout

`src/` (app, components, lib, hooks), `prisma/`, `db/`, `storage/`, `public/`,
`docs/`, `scripts/`, `mini-services/`, `assets/`, config files
(`next.config.ts`, `tsconfig.json`, `tailwind/postcss/eslint configs`,
`components.json`), lockfiles, `.env.example`.

Excluded on purpose: `node_modules/`, `.next/`, `.git/`, `download/`, the old
partial export folder, `dev.log`, heap snapshots and the real `.env`.

---

# ArunTech — Inspection Report Automation

A full-stack Next.js application for generating, editing, reviewing, approving
and exporting professional inspection report PDFs: **Pipeline** (Thickness,
Visual, Condition, DPT, MPT, Weld Scan), **Vessel** (DPT, MPT, Weld Scan,
UT Thickness, Visual), **Tank** (DPT, MPT, Weld Scan, UT Thickness), **Metro**,
**RLA (Remaining Life Assessment)**, **VBT (Vacuum Box Testing)**,
**ECT (Eddy Current Testing)** and **RFET (Remote Field Electromagnetic
Testing — front-page module; technical sections pending the client's
reference)** — all with page-by-page editors, drawing and photograph uploads,
client logos, certificates and a two-pass Table-of-Contents PDF generator.

---

## 1. Requirements

| Component   | Version                                            |
| ----------- | -------------------------------------------------- |
| Node.js     | **20.9 or newer** (Next.js 16 requirement) — 20 LTS or 22 LTS recommended |
| npm         | bundled with Node (or `bun` ≥ 1.1 if you prefer Bun) |
| OS          | Windows, macOS or Linux                            |
| Database    | SQLite (a ready-populated `db/custom.db` ships with the project) |

No external database server is needed — the application runs entirely on a
local SQLite file.

## 2. Install dependencies

```bash
npm install        # uses package-lock.json
# or, if you use Bun:
# bun install      # uses bun.lock
```

This installs everything under `node_modules/` (roughly 1 GB — one time only).

## 3. Configure environment variables

```bash
cp .env.example .env
```

Then open `.env` and set `DATABASE_URL` to the **absolute path** of the
database file, for example:

```
DATABASE_URL="file:/Users/you/ArunTech/db/custom.db"       # macOS
DATABASE_URL="file:C:/projects/ArunTech/db/custom.db"      # Windows
DATABASE_URL="file:/home/you/ArunTech/db/custom.db"        # Linux
```

These are the only environment variables the application uses. There is no
API key, no session secret and no external service — authentication is
cookie/header based and fully local.

## 4. Configure the database

**The repository ships with a live, populated SQLite database**
(`db/custom.db` — clients, users, inspections, drawings, photo links,
approvals). Nothing else is required:

```bash
npx prisma generate     # generates the Prisma client from prisma/schema.prisma
```

`prisma generate` reads the schema and does **not** touch your data.

Notes:

* If you ever want a **fresh empty** database instead, delete/move
  `db/custom.db` and run `npx prisma db push` (this creates the schema).
  Avoid `npm run db:push` — that script contains `--accept-data-loss` and is
  meant for development experimentation only.
* The SQL files under `prisma/migrations/` are historical reference dumps
  from an earlier Postgres-era schema. They do **not** need to be applied to
  the shipped SQLite database.
* Never run `prisma migrate reset` against the shipped database — it deletes
  all data.

## 5. Run the development server

```bash
npm run dev
```

Then open **http://localhost:3000**.

Demo sign-in (account present in the shipped database):

| Role            | Email                    | Password    |
| --------------- | ------------------------ | ----------- |
| Admin           | `admin@inspections.demo` | `admin123`  |

Other employee accounts exist in the database; an admin can reset any
password from the Employees screen.

## 6. Uploads and storage directories

All uploaded and generated files live under `storage/` and **ship with the
project** — keep the folder next to the code:

| Directory              | Contents                                        |
| ---------------------- | ----------------------------------------------- |
| `storage/photos/`      | inspection photographs                          |
| `storage/drawings/`    | engineering drawings (images + PDFs)            |
| `storage/certificates/`| inspector/personnel certificates                |
| `storage/logos/`       | service-company logo + per-client logos         |
| `storage/pdfs/`        | generated / approved report PDFs                |
| `storage/rla/`         | RLA main images, signatures, drawing attachments|
| `db/`                  | SQLite database + database backups              |

The application resolves these directories from the directory the dev server
is started in (`process.cwd()`), so **start the server from the project root**
(e.g. run `npm run dev` inside VS Code's integrated terminal with the project
folder open — that is the default behavior).

**Portable paths — no manual fixing needed.** The database stores absolute
paths for uploaded assets from the machine each upload happened on. The
server automatically resolves any stored path that does not exist locally by
mapping its `/storage/…` (or `/db/approved-pdfs/…`, `/db/backups/…`,
`/upload/…`) tail onto the project root — see `src/instrumentation.ts`.
Uploaded files from the shipped database therefore render correctly on any
machine, and every **new** upload is written under the project root's
`storage/` directory (`WORKSPACE_ROOT = process.cwd()`).

If you move the project, move `storage/` and `db/` together with `src/` — the
database stores absolute file paths for uploaded assets.

## 7. Project layout

```
src/app/                 Next.js App Router pages + API routes
                         (incl. src/app/api/ect + src/app/api/rfet)
src/components/views/    one editor/detail/list view per module
src/components/rich-text rich-text editor shared by all report forms
src/lib/pdf/             PDFKit generators (pipeline, metro, RLA, VBT, ECT, RFET)
src/lib/                 form models (incl. ect-form.ts / rfet-form.ts),
                         auth, db client, report config
prisma/schema.prisma     database schema (28 models)
db/custom.db             shipped SQLite database (with data)
storage/                 all uploaded assets (photos, drawings, logos, …)
docs/                    restore procedure + export change log
scripts/                 test/verification scripts used during development
tests/                   sandbox container scripts (not needed locally)
```

## 8. Known limitations

* `npm run build` (production build) currently fails the TypeScript check
  because of pre-existing legacy experiment code (an unfinished
  "equipment master" removal and a few API routes referencing a Prisma model
  that no longer exists). **Development mode (`npm run dev`) is fully
  functional** and is the supported way to run the application.
* `examples/`, `mini-services/`, `skills/`, `.zscripts/`, `tool-results/`,
  `upload/` and `scripts/fixtures|out|tmp` are sandbox/tooling leftovers and
  are **not part of the application** — they are excluded from the export ZIP
  on purpose. Everything the app needs at runtime (`src/`, `prisma/`,
  `public/`, `db/`, `storage/`, configs and lockfiles) ships in the ZIP.
