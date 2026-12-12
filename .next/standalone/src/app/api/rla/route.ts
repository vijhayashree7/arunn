// ─── RLA assessments: list + create ───
// Fifth main category (Remaining Life Assessment). Lives in its own table
// (RlaAssessment), fully independent from PipelineInspection (Piping /
// Vessel / Tank) and MetroInspection — those two are not touched.
import { NextRequest, NextResponse } from "next/server";
import { db } from "@/lib/db";
import { getSession } from "@/lib/auth";
import { recordAudit } from "@/lib/audit";
import { RLA_TYPES, defaultRlaFormState } from "@/lib/rla-form";

export async function GET(req: NextRequest) {
  const session = await getSession(req);
  if (!session) return NextResponse.json({ error: "Unauthorized" }, { status: 401 });

  const { searchParams } = new URL(req.url);
  const clientId = searchParams.get("clientId") ?? "";
  const status = searchParams.get("status") ?? "";
  const reportType = searchParams.get("reportType") ?? "";
  const q = (searchParams.get("q") ?? "").trim();

  const where: Record<string, unknown> = {};
  if (clientId) where.clientId = clientId;
  if (status) where.status = status;
  if (reportType) where.reportType = reportType;
  if (q) where.reportNumber = { contains: q };

  const isAdmin = session.dashboardRole === "ADMIN";
  if (!isAdmin) where.inspectorId = session.id;

  const items = await db.rlaAssessment.findMany({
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
  const reportType = (body.reportType ?? "RLA_FIRST_PAGE").toString().trim();
  const inspectorName = (body.inspectorName ?? session.name).toString().trim();
  const location = (body.location ?? "").toString().trim();

  if (!reportNumber || !clientId || !location) {
    return NextResponse.json(
      { error: "reportNumber, clientId and location are required" },
      { status: 400 },
    );
  }
  if (!RLA_TYPES.includes(reportType as never)) {
    return NextResponse.json({ error: `Invalid RLA report type '${reportType}'` }, { status: 400 });
  }

  const client = await db.client.findUnique({ where: { id: clientId } });
  if (!client) return NextResponse.json({ error: "Client not found" }, { status: 400 });

  const dupe = await db.rlaAssessment.findUnique({
    where: { clientId_reportNumber: { clientId, reportNumber } },
  });
  if (dupe) {
    return NextResponse.json(
      { error: `Report number '${reportNumber}' already exists for this client` },
      { status: 409 },
    );
  }

  const created = await db.rlaAssessment.create({
    data: {
      reportNumber,
      reportType,
      clientId,
      location,
      inspectionDate: body.inspectionDate ? new Date(body.inspectionDate) : new Date(),
      inspectorId: session.id,
      inspectorName,
      status: "Draft",
      revisionNumber: 1,
      formState: JSON.stringify(defaultRlaFormState(reportType as never)),
    },
  });

  await recordAudit({
    userId: session.id,
    userName: session.name,
    action: "CREATE",
    entity: "RlaAssessment",
    entityId: created.id,
    details: `Created RLA report ${created.reportNumber}`,
  });

  return NextResponse.json(created, { status: 201 });
}
