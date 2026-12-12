#!/usr/bin/env python3
"""Round 12 — Review screen: Metro renders the ACTUAL PDF page-by-page
(pdf.js A4 frames) exactly like Piping/Vessel/Tank; the HTML mock preview
and the separate photo card are removed; the download button shares the
review's single PDF fetch/cache."""
import re

PP = "src/components/views/pdf-page-preview.tsx"
s = open(PP).read()


def rep(text, old, new, count=1):
    n = text.count(old)
    assert n == count, f"expected {count}, found {n}: {old[:80]!r}"
    return text.replace(old, new)


s = rep(s, '''type MinimalReport = {
  id: string;
  reportNumber: string;
  updatedAt?: string;
  reportPhotos?: Array<{ id: string; sortOrder: number; caption?: string | null }>;
  certificates?: Array<{ id: string; sortOrder: number; caption?: string | null }>;
  linkedDrawings?: Array<{ id: string; drawingRevisionId?: string | null }>;
};''',
    '''type MinimalReport = {
  id: string;
  reportNumber: string;
  updatedAt?: string;
  reportPhotos?: Array<{ id: string; sortOrder: number; caption?: string | null }>;
  certificates?: Array<{ id: string; sortOrder: number; caption?: string | null }>;
  linkedDrawings?: Array<{ id: string; drawingRevisionId?: string | null }>;
  /** PDF endpoint override — Metro reports use their own /pdf route with the
   *  same page-frame review experience. Defaults to the pipeline route. */
  pdfUrl?: string;
  /** Extra cache-signature part for reports without a complete photo model. */
  sigExtra?: string;
};''')

s = rep(s, '''export function reportPdfSignature(report: MinimalReport): string {
  return [
    String(report.updatedAt ?? ""),''',
    '''export function reportPdfSignature(report: MinimalReport): string {
  return [
    String(report.updatedAt ?? ""),
    report.pdfUrl ?? "",
    report.sigExtra ?? "",''')

s = rep(s, '''  const res = await fetch(`/api/pipeline-inspections/${report.id}/pdf`, {''',
    '''  const res = await fetch(report.pdfUrl ?? `/api/pipeline-inspections/${report.id}/pdf`, {''')
open(PP, "w").write(s)
print("pdf-page-preview parameterized")

# ── Metro detail view ──
P = "src/components/views/metro-report-detail-view.tsx"
s = open(P).read()

s = rep(s, '''interface MetroReportRecord {
  id: string;
  reportNumber: string;
  reportType: string;''',
    '''interface MetroReportRecord {
  id: string;
  reportNumber: string;
  reportType: string;
  updatedAt?: string;''')

# imports: pdf preview + shared blob getter; drop the mock-preview-only helpers
s = rep(s, '''import {
  METRO_DPT_RESULT_COLS,
  METRO_MPT_RESULT_COLS,
  readHiddenResultCols,
  visibleResultCols as filterVisibleCols,
} from "@/lib/metro-result-columns";
import { type MetroReportType, type MetroFormState, readUtCustomColumns, withMetroHeaderValues } from "@/lib/metro-form";''',
    '''import { PdfPagePreview, getReportPdfBlob } from "@/components/views/pdf-page-preview";
import { type MetroReportType, type MetroFormState, readUtCustomColumns, withMetroHeaderValues } from "@/lib/metro-form";''')

# shared report object for the review preview AND the download button
s = rep(s, '''  async function downloadPdf() {
    if (!report || pdfBusy) return;
    setPdfBusy(true);
    try {
      // fetch() (not window.open / <a href>) so the Authorization Bearer
      // fallback is sent even when the browser blocks cookies on the
      // preview origin — the raw <a> link used to 401 in that case. The
      // blob is then offered as an attachment download automatically.
      const token = typeof window !== "undefined" ? window.localStorage.getItem("ira_session_token") : null;
      const res = await fetch(`/api/metro-inspections/${report.id}/pdf`, {
        credentials: "include",
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      if (!res.ok) {
        const body = await res.json().catch(() => ({}));
        throw new Error(body?.error ?? `Download failed (HTTP ${res.status})`);
      }
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);''',
    '''  // One shared report descriptor: the review preview and the Download PDF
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
      const url = URL.createObjectURL(blob);''')

# replace the HTML mock preview card + photographs card with the pdf.js preview
start = s.index("      {/* Official-document preview — mirrors the generated PDF */}")
end_marker = "      {/* Revision history */}"
end = s.index(end_marker)
s = s[:start] + '''      {/* ---------- PRINTABLE REPORT ---------- */}
      {/* The Review shows the ACTUAL downloaded PDF rendered page by page
          (pdf.js) inside A4 page frames — identical page breaks, headers,
          footers, margins, tables, photos and layout as the file the
          reviewer downloads, exactly like the Piping/Vessel/Tank review
          screens. The old continuous HTML mock preview (and its separate
          photo card) was removed so the review and the downloaded PDF can
          never drift apart. */}
      <PdfPagePreview report={previewReport} />

''' + s[end:]

# delete the type previews + shared preview primitives (only used by the mock)
start = s.index("// ─── Type previews ────────────────────────────────────────────────────")
s = s[:start].rstrip() + "\n"

open(P, "w").write(s)
print("detail view: pdf.js review preview wired")
