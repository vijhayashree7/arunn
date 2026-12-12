// ─── RFET (Remote Field Electromagnetic Testing): list + create ───
// Eighth module entry — FRONT PAGE + NAVIGATION ONLY for now (the RFET
// technical specification is pending the client's reference document).
// Lives in its own table (RfetInspection), fully independent from
// PipelineInspection, MetroInspection, VbtInspection and
// RfetInspection — none of those are touched, and nothing ECT-specific is
// copied here.
import { NextRequest, NextResponse } from "next/server";
import { db } from "@/lib/db";
import { getSession } from "@/lib/auth";
import { recordAudit } from "@/lib/audit";
import { RFET_TYPES, defaultRfetFormState } from "@/lib/rfet-form";

export async function GET(req: NextRequest) {
  const session = await getSession(req);
  if (!session) return NextResponse.json({ error: "Unauthorized" }, { status: 401 });

  const { searchParams } = new URL(req.url);
  const clientId = searchParams.get("clientId") ?? "";
  const status = searchParams.get("status") ?? "";
  const q = (searchParams.get("q") ?? "").trim();

  const where: Record<string, unknown> = { reportType: "RFET" };
  if (clientId) where.clientId = clientId;
  if (status) where.status = status;
  if (q) where.reportNumber = { contains: q };

  const isAdmin = session.dashboardRole === "ADMIN";
  if (!isAdmin) where.inspectorId = session.id;

  const items = await db.rfetInspection.findMany({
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
  if (!RFET_TYPES.includes((body.reportType ?? "RFET") as never)) {
    return NextResponse.json({ error: `Invalid RFET report type` }, { status: 400 });
  }

  const client = await db.client.findUnique({ where: { id: clientId } });
  if (!client) return NextResponse.json({ error: "Client not found" }, { status: 400 });

  const dupe = await db.rfetInspection.findUnique({
    where: { clientId_reportNumber: { clientId, reportNumber } },
  });
  if (dupe) {
    return NextResponse.json(
      { error: `Report number '${reportNumber}' already exists for this client` },
      { status: 409 },
    );
  }

  const created = await db.rfetInspection.create({
    data: {
      reportNumber,
      reportType: "RFET",
      clientId,
      plantId,
      location,
      inspectionDate: body.inspectionDate ? new Date(body.inspectionDate) : new Date(),
      inspectorId: session.id,
      inspectorName,
      status: "Draft",
      revisionNumber: 1,
      formState: JSON.stringify(defaultRfetFormState()),
    },
  });

  await recordAudit({
    userId: session.id,
    userName: session.name,
    action: "CREATE",
    entity: "RfetInspection",
    entityId: created.id,
    details: `Created RFET report ${created.reportNumber}`,
  });

  return NextResponse.json(created, { status: 201 });
}
