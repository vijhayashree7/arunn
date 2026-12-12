"use client";

// ─── Metro report preview / review screen ───
// Renders the saved report in the official-document layout (same order
// and structure as the generated PDF) with the approval workflow
// actions (Submit / Approve / Return / Revise / PDF download).
import { useCallback, useEffect, useState } from "react";
import { FileCheck2, Loader2, Pencil, Send, Undo2 } from "lucide-react";
import { DownloadPdfButton } from "@/components/ui/download-pdf-button";
import { ReportDetailHeader } from "@/components/ui/report-detail-header";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Textarea } from "@/components/ui/textarea";
import { Badge } from "@/components/ui/badge";
import { useAppStore } from "@/lib/store";
import { apiFetch } from "@/lib/api-client";
import { PdfPagePreview, getReportPdfBlob } from "@/components/views/pdf-page-preview";
import { type MetroReportType, type MetroFormState, readUtCustomColumns, withMetroHeaderValues } from "@/lib/metro-form";
import { toast } from "sonner";
import type { MetroPhotoItem } from "@/components/views/metro-report-form-ui";

interface MetroReportRecord {
  id: string;
  reportNumber: string;
  reportType: string;
  updatedAt?: string;
  status: string;
  revisionNumber: number;
  inspectionDate: string;
  inspectorName: string;
  location?: string | null;
  formState: string | null;
  reviewComments?: string | null;
  approvedByName?: string | null;
  pdfPath?: string | null;
  client?: { id: string; name: string };
  plant?: { id: string; name: string; location?: string | null };
  photos?: MetroPhotoItem[];
  revisions?: Array<{
    id: string;
    revisionNumber: number;
    status: string;
    revisedByName?: string | null;
    revisionDate: string;
    changeDescription?: string | null;
    reviewComments?: string | null;
  }>;
}

type StateRec = Record<string, unknown>;

const S = (state: StateRec, key: string): string => {
  const v = state[key];
  return v === undefined || v === null ? "" : String(v);
};

function InfoRow({ items, cols = 3 }: { items: Array<[string, string]>; cols?: number }) {
  const gridCols = cols === 2 ? "md:grid-cols-2" : "md:grid-cols-3";
  return (
    <div className={`grid grid-cols-1 gap-px overflow-hidden rounded border bg-zinc-300 ${gridCols}`}>
      {items.map(([k, v]) => (
        <div key={k} className="flex bg-white">
          <div className="w-44 shrink-0 border-r bg-zinc-50 px-2 py-1.5 text-[13px] font-semibold text-zinc-700">{k}</div>
          <div className="min-w-0 flex-1 px-2 py-1.5 text-xs whitespace-pre-wrap">{v || "—"}</div>
        </div>
      ))}
    </div>
  );
}

export function MetroReportDetailView() {
  const { selectedMetroReportId, setView, openEditMetroReport, goToMyDashboard, refresh, user } = useAppStore();
  const [report, setReport] = useState<MetroReportRecord | null>(null);
  const [state, setState] = useState<StateRec>({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [actionBusy, setActionBusy] = useState(false);
  const [pdfBusy, setPdfBusy] = useState(false);
  const [returnComments, setReturnComments] = useState("");
  const [showReturnBox, setShowReturnBox] = useState(false);

  const load = useCallback(async () => {
    if (!selectedMetroReportId) return;
    setLoading(true);
    setError("");
    try {
      const r = await apiFetch<MetroReportRecord>(`/api/metro-inspections/${selectedMetroReportId}`);
      setReport(r);
      try {
        // The Report Header values (Client / Report Number / Location) are
        // authoritative — mirror them into the per-type fields so the
        // preview always matches the downloaded PDF.
        setState(withMetroHeaderValues(r.reportType, JSON.parse(r.formState ?? "{}") as StateRec, {
          reportNumber: r.reportNumber,
          location: r.location ?? "",
          clientName: r.client?.name ?? "",
        }) as StateRec);
      } catch {
        setState({});
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load report");
    } finally {
      setLoading(false);
    }
  }, [selectedMetroReportId]);

  useEffect(() => {
    void load();
  }, [load]);

  async function doAction(action: string, extra?: Record<string, unknown>) {
    if (!report) return;
    setActionBusy(true);
    setError("");
    try {
      await apiFetch(`/api/metro-inspections/${report.id}/actions`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action, ...extra }),
      });
      refresh();
      goToMyDashboard();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Action failed");
    } finally {
      setActionBusy(false);
      setShowReturnBox(false);
    }
  }

  if (loading) {
    return <div className="flex items-center justify-center p-16 text-sm text-muted-foreground"><Loader2 className="mr-2 h-4 w-4 animate-spin" /> Loading…</div>;
  }
  if (error && !report) {
    return <div className="p-8 text-sm text-red-600">{error}</div>;
  }
  if (!report) return null;

  const isAdmin = user?.dashboardRole === "ADMIN";
  const reportType = report.reportType as MetroReportType;
  const gallery = (report.photos ?? []).filter((p) => p.category === "INSPECTION");
  const cert = (report.photos ?? []).find((p) => p.category === "CERTIFICATE") ?? null;
  const canEdit = isAdmin || (["Draft", "Returned for Revision"].includes(report.status) && report.inspectorName !== undefined);
  const canSubmit = ["Draft", "Returned for Revision"].includes(report.status) && (isAdmin || report.inspectorName !== undefined);
  const canApprove = isAdmin && ["Submitted for Review", "Changes Pending Review"].includes(report.status);
  const canRevise = ["Approved"].includes(report.status) && (isAdmin || report.inspectorName !== undefined);

  // One shared report descriptor: the review preview and the Download PDF
  // button both go through getReportPdfBlob — one fetch / one cached
  // generation, invalidated by updatedAt / photos / status changes.
  const previewReport = {
    id: report.id,
    reportNumber: report.reportNumber,
    updatedAt: report.updatedAt,
    pdfUrl: `/api/metro-inspections/${report.id}/pdf`,
    sigExtra: `${report.status}|${report.revisionNumber}|${gallery.length}`,
    reportPhotos: gallery.map((p) => ({ id: p.id, sortOrder: p.sortOrder, caption: p.caption })),
  };

  async function downloadPdf() {
    if (!report || pdfBusy) return;
    setPdfBusy(true);
    try {
      // The shared accessor sends the Authorization Bearer fallback (the
      // raw <a> link used to 401 in that case) and reuses the review's
      // cached PDF when nothing changed. The blob is offered as an
      // attachment download automatically.
      const blob = await getReportPdfBlob(previewReport);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `${report.reportNumber.replace(/[^a-zA-Z0-9._-]+/g, "_")}.pdf`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      toast.success(`Downloaded ${a.download}`);
    } catch (e) {
      toast.error(`PDF download failed: ${(e as Error).message}`);
    } finally {
      setPdfBusy(false);
    }
  }

  return (
    <div className="space-y-6">
      {/* Shared report header — back link + actions row + type/status badges */}
      <ReportDetailHeader
        onBack={() => setView("pipeline-reports")}
        reportType={reportType}
        status={report.status}
        revisionNumber={report.revisionNumber}
        reportNumber={report.reportNumber}
      >
        <DownloadPdfButton onClick={() => void downloadPdf()} busy={pdfBusy} />
        {canEdit && ["Draft", "Returned for Revision", "Changes Pending Review"].includes(report.status) ? (
          <Button onClick={() => openEditMetroReport(report.id)}>
            <Pencil className="mr-2 h-4 w-4" /> Edit
          </Button>
        ) : null}
        {canSubmit ? (
          <Button disabled={actionBusy} onClick={() => void doAction("submit")}>
            {actionBusy ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <Send className="mr-2 h-4 w-4" />}
            Submit for Review
          </Button>
        ) : null}
        {canApprove ? (
          <Button disabled={actionBusy} onClick={() => void doAction("approve")}>
            <FileCheck2 className="mr-2 h-4 w-4" /> Approve
          </Button>
        ) : null}
        {canApprove ? (
          <Button variant="outline" className="border-red-300 text-red-600" onClick={() => setShowReturnBox((s) => !s)}>
            <Undo2 className="mr-2 h-4 w-4" /> Return
          </Button>
        ) : null}
        {canRevise ? (
          <Button variant="outline" disabled={actionBusy} onClick={() => void doAction("revise")}>
            <Pencil className="mr-2 h-4 w-4" /> Revise
          </Button>
        ) : null}
      </ReportDetailHeader>

      {error ? <div className="text-sm text-red-600">{error}</div> : null}
      {report.status === "Returned for Revision" && report.reviewComments ? (
        <div className="rounded-md border border-red-200 bg-red-50 p-3 text-sm text-red-700">
          <strong>Returned for revision:</strong> {report.reviewComments}
        </div>
      ) : null}
      {showReturnBox ? (
        <Card>
          <CardContent className="space-y-2 p-4">
            <Textarea
              rows={3}
              value={returnComments}
              placeholder="Review comments (mandatory, at least 10 characters)"
              onChange={(e) => setReturnComments(e.target.value)}
            />
            <Button
              size="sm"
              className="h-8 text-xs"
              disabled={actionBusy || returnComments.trim().length < 10}
              onClick={() => void doAction("return", { reviewComments: returnComments.trim() })}
            >
              Confirm return for revision
            </Button>
          </CardContent>
        </Card>
      ) : null}

      {/* ---------- PRINTABLE REPORT ---------- */}
      {/* The Review shows the ACTUAL downloaded PDF rendered page by page
          (pdf.js) inside A4 page frames — identical page breaks, headers,
          footers, margins, tables, photos and layout as the file the
          reviewer downloads, exactly like the Piping/Vessel/Tank review
          screens. The old continuous HTML mock preview (and its separate
          photo card) was removed so the review and the downloaded PDF can
          never drift apart. */}
      <PdfPagePreview report={previewReport} />

      {/* Revision history */}
      {(report.revisions ?? []).length ? (
        <Card>
          <CardContent className="p-5">
            <h3 className="mb-2 text-sm font-bold text-zinc-700">Revision History</h3>
            <div className="space-y-1 text-xs">
              {(report.revisions ?? []).map((r) => (
                <div key={r.id} className="flex flex-wrap items-center gap-2 rounded border px-2 py-1.5">
                  <span className="font-semibold">Rev {r.revisionNumber}</span>
                  <Badge variant="outline" className="text-[10px]">{r.status}</Badge>
                  <span className="text-zinc-500">{new Date(r.revisionDate).toLocaleString()}</span>
                  {r.revisedByName ? <span className="text-zinc-500">by {r.revisedByName}</span> : null}
                  {r.changeDescription ? <span className="text-zinc-600">{r.changeDescription}</span> : null}
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      ) : null}
    </div>
  );
}
