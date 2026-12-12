// ─── Metro report photos: list + upload ───
// Same persistent on-disk storage model as pipeline photos
// (storage/photos/). Gallery photos: category INSPECTION (unlimited).
// The WPQT certificate photo: category CERTIFICATE — uploading a new one
// replaces the previous single certificate photo (exactly one, ever).
import { NextRequest, NextResponse } from "next/server";
import { db } from "@/lib/db";
import { getSession } from "@/lib/auth";
import { recordAudit } from "@/lib/audit";
import { writeFileSync, mkdirSync, unlinkSync, existsSync } from "fs";
import { join } from "path";
import { WORKSPACE_ROOT } from "@/lib/workspace-root";

const PHOTO_STORAGE_DIR = `${WORKSPACE_ROOT}/storage/photos`;
const MAX_FILE_SIZE = 10 * 1024 * 1024; // 10 MB
const ALLOWED_MIME_TYPES = ["image/jpeg", "image/png", "image/webp", "image/gif"];

export async function GET(req: NextRequest, ctx: { params: Promise<{ id: string }> }) {
  const session = await getSession(req);
  if (!session) return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  const { id } = await ctx.params;
  const report = await db.metroInspection.findUnique({ where: { id } });
  if (!report) return NextResponse.json({ error: "Not found" }, { status: 404 });
  const isAdmin = session.dashboardRole === "ADMIN";
  if (!isAdmin && report.inspectorId !== session.id) {
    return NextResponse.json({ error: "Forbidden" }, { status: 403 });
  }
  const category = new URL(req.url).searchParams.get("category") ?? "INSPECTION";
  const photos = await db.metroPhoto.findMany({
    where: { metroInspectionId: id, category },
    orderBy: { sortOrder: "asc" },
  });
  return NextResponse.json({ items: photos });
}

export async function POST(req: NextRequest, ctx: { params: Promise<{ id: string }> }) {
  const session = await getSession(req);
  if (!session) return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  const { id } = await ctx.params;
  const report = await db.metroInspection.findUnique({ where: { id } });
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

  const form = await req.formData();
  const file = form.get("file");
  const caption = (form.get("caption") ?? "").toString();
  const category = (form.get("category") ?? "INSPECTION").toString() === "CERTIFICATE"
    ? "CERTIFICATE" : "INSPECTION";

  if (!(file instanceof File)) {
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

  // WPQT certificate box holds exactly ONE photo — replacing it removes
  // the previous certificate image from disk and from the database.
  if (category === "CERTIFICATE") {
    const existingCert = await db.metroPhoto.findFirst({
      where: { metroInspectionId: id, category: "CERTIFICATE" },
    });
    if (existingCert) {
      if (existsSync(existingCert.filePath)) {
        try { unlinkSync(existingCert.filePath); } catch { /* already gone */ }
      }
      await db.metroPhoto.delete({ where: { id: existingCert.id } });
    }
  }

  const arrayBuffer = await file.arrayBuffer();
  const buffer = Buffer.from(arrayBuffer);

  mkdirSync(PHOTO_STORAGE_DIR, { recursive: true });

  const ext = file.name.split(".").pop() || "jpg";
  const timestamp = new Date().toISOString().replace(/[:.]/g, "-").slice(0, -1) + "Z";
  const randomSuffix = Math.random().toString(36).slice(2, 8);
  const fileName = `metro_${report.reportNumber.replace(/[^a-zA-Z0-9._-]+/g, "_")}_${timestamp}_${randomSuffix}.${ext}`;
  const filePath = join(PHOTO_STORAGE_DIR, fileName);

  writeFileSync(filePath, buffer);

  const existingPhotos = await db.metroPhoto.findMany({
    where: { metroInspectionId: id },
    select: { sortOrder: true },
    orderBy: { sortOrder: "desc" },
    take: 1,
  });
  const nextSortOrder = (existingPhotos[0]?.sortOrder ?? -1) + 1;

  const photo = await db.metroPhoto.create({
    data: {
      metroInspectionId: id,
      fileName: file.name,
      filePath,
      fileSize: file.size,
      mimeType: file.type,
      caption: caption?.trim() || null,
      sortOrder: nextSortOrder,
      category,
      uploadedById: session.id,
      uploadedByName: session.name,
    },
  });

  await recordAudit({
    userId: session.id,
    userName: session.name,
    action: "UPLOAD_PHOTO",
    entity: "MetroInspection",
    entityId: id,
    details: `Uploaded ${category === "CERTIFICATE" ? "certificate" : "inspection"} photo to Metro report ${report.reportNumber}`,
  });

  return NextResponse.json(photo, { status: 201 });
}
