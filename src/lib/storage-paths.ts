// ─── Portable storage-path resolution ─────────────────────────────────────
// The original codebase hardcoded `/home/z/my-project/storage/...` — the
// absolute path of the original development machine — so the project could
// not run anywhere else (uploads failed, stored files 404'd). Every storage
// directory now resolves from the process working directory (the project
// root when started with `npm run dev` or `npm run start`), with an optional
// `STORAGE_ROOT` environment variable override.
//
// Legacy absolute paths already stored in the committed SQLite database
// (`/home/z/my-project/storage/...`, `/home/z/my-project/db/approved-pdfs/…`)
// are re-rooted automatically by `resolveStoredFile()` when the literal path
// does not exist on this machine — so the original database keeps working
// unmodified on any computer.
//
// NOTE: `src/lib/client-logo-mapping.ts` must stay dependency-free (it is
// imported by browser bundles), so it derives its own CLIENT_LOGO_DIR from
// `process.cwd()` with plain string concat — keep the two in sync
// (`<project root>/storage/logos/clients`).

import { existsSync } from "fs";
import { isAbsolute, join } from "path";

/** Project root — the directory the dev/production server is started from. */
export const PROJECT_ROOT = process.cwd();

/** Root of all uploaded/generated assets. Override with STORAGE_ROOT=... */
export const STORAGE_ROOT = process.env.STORAGE_ROOT
  ? isAbsolute(process.env.STORAGE_ROOT)
    ? process.env.STORAGE_ROOT
    : join(PROJECT_ROOT, process.env.STORAGE_ROOT)
  : join(PROJECT_ROOT, "storage");

export const PHOTO_DIR = join(STORAGE_ROOT, "photos");
export const CERTIFICATE_DIR = join(STORAGE_ROOT, "certificates");
export const DRAWING_DIR = join(STORAGE_ROOT, "drawings");
export const LOGO_DIR = join(STORAGE_ROOT, "logos");
export const CLIENT_LOGO_DIR = join(STORAGE_ROOT, "logos", "clients");
export const PDF_DIR = join(STORAGE_ROOT, "pdfs");
export const APPROVED_PDF_DIR = join(PROJECT_ROOT, "db", "approved-pdfs");

// ─── Fonts ────────────────────────────────────────────────────────────────
// Carlito (the metric-compatible Calibri used for every PDF) is bundled with
// the project under assets/fonts so PDF rendering is identical on machines
// without Calibri installed. The original dev-machine system path remains a
// secondary candidate, and Geist from node_modules is the tertiary fallback.
const CARLITO_DIR_CANDIDATES = [
  join(PROJECT_ROOT, "assets", "fonts"),
  "/usr/share/fonts/truetype/english",
];

function firstDirContaining(candidates: string[], file: string): string {
  for (const d of candidates) {
    if (existsSync(join(d, file))) return d;
  }
  return candidates[0];
}

export const CARLITO_DIR = firstDirContaining(CARLITO_DIR_CANDIDATES, "Carlito-Regular.ttf");

/** Geist sans font directory (installed with node_modules). */
export const GEIST_SANS_DIR = join(PROJECT_ROOT, "node_modules", "geist", "dist", "fonts", "geist-sans");

// ─── Legacy-path resolver ─────────────────────────────────────────────────
const LEGACY_ROOT = "/home/z/my-project";

/**
 * Resolve a file path stored in the database to a path that exists on this
 * machine. Accepts absolute paths (current or legacy prefix) and project
 * relative paths ("storage/...", "db/..."). Returns null when nothing fits.
 */
export function resolveStoredFile(
  stored: string | null | undefined,
): string | null {
  if (!stored) return null;
  const candidates: string[] = [];
  if (isAbsolute(stored)) {
    candidates.push(stored);
    if (stored.startsWith(LEGACY_ROOT + "/")) {
      const rel = stored.slice(LEGACY_ROOT.length + 1);
      candidates.push(join(PROJECT_ROOT, rel));
      if (rel.startsWith("storage/")) {
        candidates.push(join(STORAGE_ROOT, rel.slice("storage/".length)));
      }
    }
  } else {
    candidates.push(join(PROJECT_ROOT, stored));
    if (stored.startsWith("storage/")) {
      candidates.push(join(STORAGE_ROOT, stored.slice("storage/".length)));
    }
  }
  for (const c of candidates) {
    if (existsSync(c)) return c;
  }
  return null;
}
