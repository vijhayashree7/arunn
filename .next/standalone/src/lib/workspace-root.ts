// Absolute root of the project checkout on disk.
//
// Storage directories (photos, drawings, certificates, logos, uploads,
// generated PDFs) and the bundled Geist font files live under the project
// root. They are resolved from process.cwd() — the directory `next dev` (or
// the standalone production server) is started from — so the application
// runs unchanged from any checkout directory. Previously these paths were
// hard-coded to /home/z/my-project, which only worked in the original
// sandbox workspace.
import { join } from "path";

export const WORKSPACE_ROOT = process.cwd();

/** Root of all uploaded/generated application files. */
export const STORAGE_DIR = join(WORKSPACE_ROOT, "storage");
