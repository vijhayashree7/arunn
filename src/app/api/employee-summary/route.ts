// GET /api/employee-summary - dashboard summary cards for employees
//
// Returns counts for the CURRENT user's reports ACROSS EVERY REPORT FAMILY
// (UT Pipeline / Vessel / Tank incl. Weld Scan + DPT + MPT report types,
// Metro, VBT, ECT, RFET):
//   myTotalReports
//   myDrafts         (status = "Draft")
//   mySubmitted      (status = "Submitted for Review")
//   myReturned       (status = "Returned for Revision")  ← needs attention
//   myApproved       (status = "Approved")
//   myChangesPending (status = "Changes Pending Review")
//
// Plus newest-first lists (each row carries a `module` discriminator so the
// dashboard opens the right editor and shows the right badges):
//   draftList     — continue editing
//   returnedList  — address admin comments
//   approvedList  — view / download
//   recentList    — ALL reports, latest first (no status filter)
//
// Rows come from the shared report-summary helper, so the dashboard and the
// Report History view stay synchronized with the actual database records —
// without creating duplicates or hiding older reports.

import { NextRequest, NextResponse } from "next/server";
import { getSession } from "@/lib/auth";
import { fetchSummaryRows, summarizeStatuses, summaryList } from "@/lib/report-summary";

export async function GET(req: NextRequest) {
  const session = await getSession(req);
  if (!session) {
    return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  }

  const rows = await fetchSummaryRows({ inspectorId: session.id });
  const counts = summarizeStatuses(rows);

  return NextResponse.json({
    counts: {
      myTotalReports: counts.total,
      myDrafts: counts.Draft,
      mySubmitted: counts["Submitted for Review"],
      myReturned: counts["Returned for Revision"],
      myApproved: counts.Approved,
      myChangesPending: counts["Changes Pending Review"],
    },
    draftList: summaryList(rows, ["Draft"], 10),
    returnedList: summaryList(rows, ["Returned for Revision"], 10),
    approvedList: summaryList(rows, ["Approved"], 10),
    recentList: summaryList(rows, ["*"], 12),
  });
}
