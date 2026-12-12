// GET /api/admin-summary - dashboard summary cards for admins
//
// Counts cover EVERY report family (UT Pipeline / Vessel / Tank incl. Weld
// Scan + DPT + MPT report types, Metro, VBT, ECT, RFET):
//   totalReports
//   pendingApprovals   (status = "Submitted for Review")
//   changesPending     (status = "Changes Pending Review")
//   approvedReports    (status = "Approved")
//   returnedReports    (status = "Returned for Revision")
//   draftReports       (status = "Draft")
//   totalEmployees     (users with role EMPLOYEE / INSPECTOR, active)
//   totalAdmins        (users with role ADMIN / APPROVER, active)
//
// pendingApprovalsList: every submitted report awaiting review, ordered by
// the SUBMISSION timestamp (newest submission first, `submittedAt` recorded
// by the submit actions; falls back to updatedAt for rows submitted before
// the field existed). take = 50 so a busy review queue is not silently
// truncated — each row shows the employee, report type and submission time.

import { NextRequest, NextResponse } from "next/server";
import { db } from "@/lib/db";
import { getSession } from "@/lib/auth";
import { fetchSummaryRows, summarizeStatuses, summaryList } from "@/lib/report-summary";

export async function GET(req: NextRequest) {
  const session = await getSession(req);
  if (!session) {
    return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  }
  if (session.dashboardRole !== "ADMIN") {
    return NextResponse.json({ error: "Forbidden — administrator role required" }, { status: 403 });
  }

  const rows = await fetchSummaryRows({});
  const counts = summarizeStatuses(rows);

  // Newest SUBMISSIONS first — the admin reviews what came in most
  // recently, with the exact submission date/time attached to each row.
  const pending = summaryList(rows, ["Submitted for Review", "Changes Pending Review"], 50);
  const pendingApprovalsList = [...pending].sort((a, b) => {
    const ta = Date.parse(a.submittedAt ?? "") || Date.parse(a.updatedAt) || 0;
    const tb = Date.parse(b.submittedAt ?? "") || Date.parse(b.updatedAt) || 0;
    return tb - ta || a.id.localeCompare(b.id);
  });

  // Recent audit entries for context
  const recentActivity = await db.auditLog.findMany({
    orderBy: { createdAt: "desc" },
    take: 10,
    select: {
      id: true,
      userName: true,
      action: true,
      entity: true,
      details: true,
      createdAt: true,
    },
  });

  return NextResponse.json({
    counts: {
      totalReports: counts.total,
      pendingApprovals: counts["Submitted for Review"],
      changesPending: counts["Changes Pending Review"],
      approvedReports: counts.Approved,
      returnedReports: counts["Returned for Revision"],
      draftReports: counts.Draft,
      totalEmployees: await db.user.count({ where: { role: { in: ["EMPLOYEE", "INSPECTOR"] }, active: true } }),
      totalAdmins: await db.user.count({ where: { role: { in: ["ADMIN", "APPROVER"] }, active: true } }),
    },
    pendingApprovalsList,
    recentApproved: summaryList(rows, ["Approved"], 5),
    recentActivity,
  });
}
