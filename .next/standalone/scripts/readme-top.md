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

All uploaded/generated assets live under `storage/` (455 MB shipped):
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

