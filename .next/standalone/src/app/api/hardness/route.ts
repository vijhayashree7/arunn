// ─── HARDNESS (Eddy Current Testing): list + create ───
// Seventh main report module. Lives in its own table (HardnessInspection), fully
// independent from PipelineInspection (Piping / Vessel / Tank),
// MetroInspection, VbtInspection and RfetInspection — none
// of those are touched.
import { NextRequest, NextResponse } from "next/server";
import { db } from "@/lib/db";
import { getSession } from "@/lib/auth";
import { recordAudit } from "@/lib/audit";
import { HARDNESS_TYPES, defaultHardnessFormState, normalizeHardnessFormState } from "@/lib/hardness-form";

export async function GET(req: NextRequest) {
  const session = await getSession(req);
  if (!session) return NextResponse.json({ error: "Unauthorized" }, { status: 401 });

  const { searchParams } = new URL(req.url);
  const clientId = searchParams.get("clientId") ?? "";
  const status = searchParams.get("status") ?? "";
  const q = (searchParams.get("q") ?? "").trim();

  const where: Record<string, unknown> = { reportType: "HARDNESS" };
  if (clientId) where.clientId = clientId;
  if (status) where.status = status;
  if (q) where.reportNumber = { contains: q };

  const isAdmin = session.dashboardRole === "ADMIN";
  if (!isAdmin) where.inspectorId = session.id;

  const items = await db.hardnessInspection.findMany({
    where: where as never,
    include: {
      client: { select: { id: true, name: true } },
      plant: { select: { id: true, name: true, location: true } },
      inspector: { select: { id: true, name: true } },
      approvedBy: { select: { id: true, name: true } },
    },
    orderBy: { updatedAt: "desc" },
    take: 500,
  });

  return NextResponse.json({ items });
}

export async function POST(req: NextRequest) {
  const session = await getSession(req);
  if (!session) return NextResponse.json({ error: "Unauthorized" }, { status: 401 });

  const body = await req.json().catch(() => null);
  if (!body) return NextResponse.json({ error: "Invalid body" }, { status: 400 });

  const reportNumber = (body.reportNumber ?? "").toString().trim();
  const clientId = (body.clientId ?? "").toString().trim();
  const plantId = (body.plantId ?? "").toString().trim() || null;
  const location = (body.location ?? "").toString().trim();
  const inspectorName = (body.inspectorName ?? session.name).toString().trim();

  if (!reportNumber || !clientId || !location) {
    return NextResponse.json(
      { error: "reportNumber, clientId and location are required" },
      { status: 400 },
    );
  }
  if (!HARDNESS_TYPES.includes((body.reportType ?? "HARDNESS") as never)) {
    return NextResponse.json({ error: `Invalid HARDNESS report type` }, { status: 400 });
  }

  const client = await db.client.findUnique({ where: { id: clientId } });
  if (!client) return NextResponse.json({ error: "Client not found" }, { status: 400 });

  const dupe = await db.hardnessInspection.findUnique({
    where: { clientId_reportNumber: { clientId, reportNumber } },
  });
  if (dupe) {
    return NextResponse.json(
      { error: `Report number '${reportNumber}' already exists for this client` },
      { status: 409 },
    );
  }

  const created = await db.hardnessInspection.create({
    data: {
      reportNumber,
      reportType: "HARDNESS",
      clientId,
      plantId,
      location,
      inspectionDate: body.inspectionDate ? new Date(body.inspectionDate) : new Date(),
      inspectorId: session.id,
      inspectorName,
      status: "Draft",
      revisionNumber: 1,
      // Persist the form data the editor already collected on step 1
      // (item rows, instrument, …) at CREATION time. The form view reloads
      // the report right after the create call — storing defaults here would
      // wipe everything the user typed before the first save.
      formState: JSON.stringify(normalizeHardnessFormState(body.formState ?? defaultHardnessFormState())),
    },
  });

  await recordAudit({
    userId: session.id,
    userName: session.name,
    action: "CREATE",
    entity: "HardnessInspection",
    entityId: created.id,
    details: `Created HARDNESS report ${created.reportNumber}`,
  });

  return NextResponse.json(created, { status: 201 });
}
