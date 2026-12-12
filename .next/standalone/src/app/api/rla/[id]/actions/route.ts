// ─── RLA assessment status transitions ───
// Same workflow as the other report families: submit (owner), approve
// (admin, PDF frozen), return (admin with mandatory comments), revise
// (owner re-opens an Approved report). RLA keeps its revision history in
// the audit log for now — a dedicated revision-snapshot table is part of
// the future RLA sections, not the first page.
import { NextRequest, NextResponse } from "next/server";
import { db } from "@/lib/db";
import { getSession } from "@/lib/auth";
import { recordAudit } from "@/lib/audit";
import { generateRlaFirstPagePdf } from "@/lib/pdf/rla-report";
import { Writable } from "stream";
import { writeFileSync, mkdirSync } from "fs";
import { join, dirname } from "path";
import { WORKSPACE_ROOT } from "@/lib/workspace-root";

const PDF_STORAGE_DIR = `${WORKSPACE_ROOT}/storage/pdfs`;

class BufferWritable extends Writable {
  chunks: Buffer[] = [];
  _write(chunk: Buffer, _enc: BufferEncoding, cb: (err?: Error | null) => void) {
    this.chunks.push(chunk);
    cb();
  }
  toBuffer(): Buffer {
    return Buffer.concat(this.chunks);
  }
}

async function generateAndPersistPdf(report: {
  id: string;
  reportNumber: string;
}): Promise<{ path: string; size: number }> {
  mkdirSync(PDF_STORAGE_DIR, { recursive: true });
  const writable = new BufferWritable();
  await new Promise<void>((resolve, reject) => {
    writable.on("finish", () => resolve());
    writable.on("error", reject);
    void generateRlaFirstPagePdf(writable, report.id);
  });
  const buffer = writable.toBuffer();
  const safeName = report.reportNumber.replace(/[^a-zA-Z0-9._-]+/g, "_");
  const filePath = join(PDF_STORAGE_DIR, `rla_RLA_FIRST_PAGE_${safeName}_${Date.now()}.pdf`);
  mkdirSync(dirname(filePath), { recursive: true });
  writeFileSync(filePath, buffer);
  return { path: filePath, size: buffer.length };
}

export async function POST(req: NextRequest, ctx: { params: Promise<{ id: string }> }) {
  const body = await req.json().catch(() => ({}));
  const action = (body?.action ?? "").toString().trim();
  if (!["submit", "approve", "return", "revise"].includes(action)) {
    return NextResponse.json({ error: "action must be one of submit | approve | return | revise" }, { status: 400 });
  }
  return transition(req, ctx, action);
}

async function transition(req: NextRequest, ctx: { params: Promise<{ id: string }> }, action: string) {
  const session = await getSession(req);
  if (!session) return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  const { id } = await ctx.params;
  const existing = await db.rlaAssessment.findUnique({ where: { id } });
  if (!existing) return NextResponse.json({ error: "Not found" }, { status: 404 });
  const isAdmin = session.dashboardRole === "ADMIN";
  const body = await req.json().catch(() => ({}));

  if (action === "submit") {
    if (!isAdmin && existing.inspectorId !== session.id) {
      return NextResponse.json({ error: "Forbidden — you can only submit your own reports" }, { status: 403 });
    }
    if (!["Draft", "Returned for Revision"].includes(existing.status)) {
      return NextResponse.json(
        { error: `Cannot submit a report in "${existing.status}" state.` },
        { status: 400 },
      );
    }
    const updated = await db.rlaAssessment.update({
      where: { id },
      data: { status: "Submitted for Review", submittedAt: new Date() },
    });
    await recordAudit({
      userId: session.id, userName: session.name,
      action: "SUBMIT", entity: "RlaAssessment", entityId: id,
      details: `Submitted RLA report ${existing.reportNumber} for admin review`,
    });
    return NextResponse.json(updated);
  }

  if (action === "approve") {
    if (!isAdmin) {
      return NextResponse.json({ error: "Forbidden — administrator role required to approve reports" }, { status: 403 });
    }
    if (!["Submitted for Review", "Changes Pending Review"].includes(existing.status)) {
      return NextResponse.json(
        { error: `Cannot approve a report in "${existing.status}" state.` },
        { status: 400 },
      );
    }
    const pdf = await generateAndPersistPdf(existing);
    const updated = await db.rlaAssessment.update({
      where: { id },
      data: {
        status: "Approved",
        approvedById: session.id,
        approvedAt: new Date(),
        approvedByName: session.name,
        approvalNotes: (body.approvalNotes ?? "").toString().trim() || null,
        pdfPath: pdf.path,
      },
    });
    await recordAudit({
      userId: session.id, userName: session.name,
      action: "APPROVE", entity: "RlaAssessment", entityId: id,
      details: `Approved RLA report ${existing.reportNumber} (PDF ${Math.round(pdf.size / 1024)} KB)`,
    });
    return NextResponse.json(updated);
  }

  if (action === "return") {
    if (!isAdmin) {
      return NextResponse.json({ error: "Forbidden — administrator role required to return reports" }, { status: 403 });
    }
    if (!["Submitted for Review", "Changes Pending Review"].includes(existing.status)) {
      return NextResponse.json(
        { error: `Cannot return a report in "${existing.status}" state.` },
        { status: 400 },
      );
    }
    const reviewComments = (body.reviewComments ?? "").toString().trim();
    if (reviewComments.length < 10) {
      return NextResponse.json(
        { error: "Review comments are mandatory when returning a report for revision. Please provide at least 10 characters of feedback." },
        { status: 400 },
      );
    }
    const updated = await db.rlaAssessment.update({
      where: { id },
      data: {
        status: "Returned for Revision",
        returnedById: session.id,
        returnedAt: new Date(),
        reviewComments,
      },
    });
    await recordAudit({
      userId: session.id, userName: session.name,
      action: "RETURN", entity: "RlaAssessment", entityId: id,
      details: `Returned RLA report ${existing.reportNumber} for revision: ${reviewComments.slice(0, 140)}`,
    });
    return NextResponse.json(updated);
  }

  // revise — owner re-opens an Approved report for changes
  if (!isAdmin && existing.inspectorId !== session.id) {
    return NextResponse.json({ error: "Forbidden — you can only revise your own reports" }, { status: 403 });
  }
  if (existing.status !== "Approved") {
    return NextResponse.json(
      { error: `Cannot revise a report in "${existing.status}" state. Only Approved reports can be revised.` },
      { status: 400 },
    );
  }
  const updated = await db.rlaAssessment.update({
    where: { id },
    data: {
      status: "Changes Pending Review",
      revisionNumber: existing.revisionNumber + 1,
    },
  });
  await recordAudit({
    userId: session.id, userName: session.name,
    action: "REVISE", entity: "RlaAssessment", entityId: id,
    details: `Started revision ${updated.revisionNumber} of RLA report ${existing.reportNumber}`,
  });
  return NextResponse.json(updated);
}
