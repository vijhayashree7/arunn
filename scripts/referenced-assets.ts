// Compute the set of storage/* files referenced by the database (all file-path
// columns + JSON-stored paths), so the export ZIP can be validated against it.
import { PrismaClient } from "@prisma/client";
import { writeFileSync } from "fs";
import { execSync } from "child_process";

const prisma = new PrismaClient();
const clean = (v: unknown): string | null => {
  if (!v || typeof v !== "string") return null;
  let s = String(v).trim();
  if (!s) return null;
  s = s.replace(/^\/api\/storage\//, "").replace(/^\/storage\//, "").replace(/^storage\//, "");
  s = s.split("?")[0];
  return s;
};

async function jsonPaths(root: unknown, out: Set<string>, depth = 0): Promise<void> {
  if (root === null || root === undefined || depth > 6) return;
  if (typeof root === "string") {
    if (/^\/?(api\/)?storage\//.test(root) || /\.(png|jpe?g|gif|webp|svg|pdf)$/i.test(root)) {
      const c = clean(root);
      if (c) out.add(c);
    }
    return;
  }
  if (Array.isArray(root)) { for (const v of root) await jsonPaths(v, out, depth + 1); return; }
  if (typeof root === "object") { for (const v of Object.values(root as Record<string, unknown>)) await jsonPaths(v, out, depth + 1); }
}

async function main() {
  const ref = new Set<string>();
  const addAll = (rows: Array<Record<string, unknown>>, keys: string[]) => {
    for (const r of rows) for (const k of keys) { const c = clean(r[k]); if (c) ref.add(c); }
  };

  addAll(await prisma.reportPhoto.findMany({ select: { filePath: true } }), ["filePath"]);
  addAll(await prisma.inspectionCertificate.findMany({ select: { filePath: true } }), ["filePath"]);
  addAll(await prisma.drawingRevision.findMany({ select: { filePath: true } }), ["filePath"]);
  addAll(await prisma.metroPhoto.findMany({ select: { filePath: true } }), ["filePath"]);
  addAll(await prisma.ectPhoto.findMany({ select: { filePath: true } }), ["filePath"]);
  addAll(await prisma.rfetPhoto.findMany({ select: { filePath: true } }), ["filePath"]);
  addAll(await prisma.vbtPhoto.findMany({ select: { filePath: true } }), ["filePath"]);
  addAll(await prisma.hardnessPhoto.findMany({ select: { filePath: true } }), ["filePath"]);
  addAll(await prisma.utGovPhoto.findMany({ select: { filePath: true } }), ["filePath"]);
  addAll(await prisma.client.findMany({ select: { logoPath: true } }), ["logoPath"]);

  // JSON formState fields that may embed storage paths
  for (const [model, sel] of [
    ["rlaAssessment", { formState: true }],
    ["metroInspection", { formState: true }],
    ["vbtInspection", { formState: true }],
    ["ectInspection", { formState: true }],
    ["rfetInspection", { formState: true }],
    ["hardnessInspection", { formState: true }],
    ["utGovReport", { formState: true }],
    ["pipelineInspection", { dptPhotosJson: true, mptPhotosJson: true, utGovSignatures: true }],
  ] as Array<[keyof typeof prisma, Record<string, boolean>]>) {
    try {
      const rows = await (prisma[model] as never as { findMany: (a: unknown) => Promise<Array<Record<string, unknown>>> })
        .findMany({ select: sel });
      for (const r of rows) for (const v of Object.values(r)) await jsonPaths(v, ref);
    } catch { /* column absent on this schema — skip */ }
  }

  const referenced = [...ref].filter((p) => p.startsWith("storage/") || /^[a-z]+s\//.test(p) || p.includes("/"));
  const missing: string[] = [];
  const present: string[] = [];
  for (const p of ref) {
    try { execSync(`test -f "${p}"`); present.push(p); } catch { missing.push(p); }
  }
  writeFileSync("/tmp/referenced-assets.txt", present.sort().join("\n"));
  const sizeOf = (paths: string[]) => {
    let total = 0;
    for (const p of paths) { try { total += Number(execSync(`stat -c%s "${p}"`).toString().trim()); } catch {} }
    return total;
  };
  console.log(`referenced: ${present.length} present, ${missing.length} missing`);
  console.log(`referenced size: ${(sizeOf(present) / 1024 / 1024).toFixed(1)} MB`);
  if (missing.length) console.log("MISSING (first 10):", missing.slice(0, 10));
  process.exit(0);
}

main().finally(() => prisma.$disconnect());
