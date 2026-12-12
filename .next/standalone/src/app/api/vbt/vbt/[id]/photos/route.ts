// ─── VBT report photos: list + upload ───
// One endpoint for every VBT image pool, keyed by category:
//   INSPECTION      — vacuum box test photographs (gallery, unlimited)
//   CERTIFICATE     — calibration certificates (gallery, unlimited)
//   DRAWING         — tank bottom plate drawing (single; re-upload replaces)
//   SIGN_PREPARED / SIGN_REVIEWED / SIGN_APPROVED — cover signature scans
//                     (single each; re-upload replaces)
// Same on-disk storage model as the Piping / Metro photo routes
// (storage/photos/, sanitized filenames — report numbers legitimately
// contain slashes).
import { NextRequest, NextResponse } from "next/server";
import { db } from "@/lib/db";
import { getSession } from "@/lib/auth";
import { recordAudit } from "@/lib/audit";
import { writeFileSync, mkdirSync, existsSync, unlinkSync } from "fs";
import { join } from "path";
import { WORKSPACE_ROOT } from "@/lib/workspace-root";

const PHOTO_STORAGE_DIR = `${WORKSPACE_ROOT}/storage/photos`;
const MAX_FILE_SIZE = 10 * 1024 * 1024; // 10 MB
const ALLOWED_MIME_TYPES = ["image/jpeg", "image/png", "image/webp", "image/gif"];

const PHOTO_CATEGORIES = [
  "INSPECTION",
  // Legacy single-pool certificate category + the separate certificate
  // sections (Vessel arrangement) — kept in sync with /api/vbt/[id]/photos.
  "CERTIFICATE",
  "CERT_CALIBRATION",
  "CERT_INSPECTION",
  "CERT_EQUIPMENT",
  "DRAWING",
  "SIGN_PREPARED",
  "SIGN_REVIEWED",
  "SIGN_APPROVED",
] as const;

function photoCategoryFrom(value: string | null): (typeof PHOTO_CATEGORIES)[number] {
  const v = (value ?? "").trim().toUpperCase();
  return (PHOTO_CATEGORIES as readonly string[]).includes(v)
    ? (v as (typeof PHOTO_CATEGORIES)[number])
    : "INSPECTION";
}

export async function GET(req: NextRequest, ctx: { params: Promise<{ id: string }> }) {
  const session = await getSession(req);
  if (!session) return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  const { id } = await ctx.params;

  const report = await db.vbtInspection.findUnique({ where: { id } });
  if (!report) return NextResponse.json({ error: "Not found" }, { status: 404 });

  const isAdmin = session.dashboardRole === "ADMIN";
  if (!isAdmin && report.inspectorId !== session.id) {
    return NextResponse.json({ error: "Forbidden" }, { status: 403 });
  }

  // Optional ?category= filter (default: the INSPECTION gallery pool).
  const requested = photoCategoryFrom(new URL(req.url).searchParams.get("category"));
  const photos = await db.vbtPhoto.findMany({
    where: { vbtInspectionId: id, category: requested },
    orderBy: { sortOrder: "asc" },
  });

  return NextResponse.json({ items: photos });
}

export async function POST(req: NextRequest, ctx: { params: Promise<{ id: string }> }) {
  const session = await getSession(req);
  if (!session) return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  const { id } = await ctx.params;

  const report = await db.vbtInspection.findUnique({ where: { id } });
  if (!report) return NextResponse.json({ error: "Not found" }, { status: 404 });

  const isAdmin = session.dashboardRole === "ADMIN";
  if (!isAdmin && report.inspectorId !== session.id) {
    return NextResponse.json({ error: "Forbidden" }, { status: 403 });
  }

  const editableStatuses = ["Draft", "Returned for Revision", "Changes Pending Review"];
  if (!isAdmin && !editableStatuses.includes(report.status)) {
    return NextResponse.json(
      { error: `Cannot upload photos to a report in "${report.status}" state.` },
      { status: 403 },
    );
  }

  const formData = await req.formData();
  const file = formData.get("file") as File | null;
  const caption = formData.get("caption") as string | null;
  const category = photoCategoryFrom(
    typeof formData.get("category") === "string" ? String(formData.get("category")) : null,
  );

  if (!file) {
    return NextResponse.json({ error: "No file provided" }, { status: 400 });
  }
  if (!ALLOWED_MIME_TYPES.includes(file.type)) {
    return NextResponse.json(
      { error: `Unsupported file type: ${file.type}. Allowed: JPEG, PNG, WebP, GIF.` },
      { status: 400 },
    );
  }
  if (file.size > MAX_FILE_SIZE) {
    return NextResponse.json(
      { error: `File too large: ${file.size} bytes. Maximum: ${MAX_FILE_SIZE} bytes (10 MB).` },
      { status: 400 },
    );
  }

  const arrayBuffer = await file.arrayBuffer();
  const buffer = Buffer.from(arrayBuffer);

  mkdirSync(PHOTO_STORAGE_DIR, { recursive: true });

  // Unique, filesystem-safe filename: report numbers contain slashes.
  const ext = file.name.split(".").pop() || "jpg";
  const timestamp = new Date().toISOString().replace(/[:.]/g, "-").slice(0, -1) + "Z";
  const randomSuffix = Math.random().toString(36).slice(2, 8);
  const safeReportNumber = report.reportNumber.replace(/[^a-zA-Z0-9._-]+/g, "_");
  const fileName = `${safeReportNumber}_${category}_${timestamp}_${randomSuffix}.${ext}`;
  const filePath = join(PHOTO_STORAGE_DIR, fileName);

  writeFileSync(filePath, buffer);

  // Single-image pools (DRAWING / SIGN_*) replace their previous image.
  const singleImageCategories: string[] = ["DRAWING", "SIGN_PREPARED", "SIGN_REVIEWED", "SIGN_APPROVED"];
  if (singleImageCategories.includes(category)) {
    const previous = await db.vbtPhoto.findMany({
      where: { vbtInspectionId: id, category },
    });
    for (const p of previous) {
      try {
        if (p.filePath && existsSync(p.filePath)) unlinkSync(p.filePath);
      } catch { /* old file already gone */ }
    }
    await db.vbtPhoto.deleteMany({ where: { vbtInspectionId: id, category } });
  }

  // sortOrder appends within the category pool.
  const sameCategory = await db.vbtPhoto.findMany({
    where: { vbtInspectionId: id, category },
    select: { sortOrder: true },
  });
  const nextSortOrder = sameCategory.length > 0
    ? Math.max(...sameCategory.map((p) => p.sortOrder)) + 1
    : 0;

  const photo = await db.vbtPhoto.create({
    data: {
      vbtInspectionId: id,
      fileName: file.name,
      filePath,
      fileSize: file.size,
      mimeType: file.type,
      caption: caption?.trim() || null,
      sortOrder: nextSortOrder,
      uploadedById: session.id,
      uploadedByName: session.name,
      category,
    },
  });

  await recordAudit({
    userId: session.id,
    userName: session.name,
    action: "UPLOAD",
    entity: "VbtPhoto",
    entityId: photo.id,
    details: `Uploaded ${category} image to VBT report ${report.reportNumber}`,
  });

  return NextResponse.json(photo, { status: 201 });
}
