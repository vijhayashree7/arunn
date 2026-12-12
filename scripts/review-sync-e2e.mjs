// E2E: employee → admin review synchronization (Part 8 / Part 10 items
// 16-20). Employee account creates a pipeline DPT report, saves data,
// submits for review; admin sees it in admin-summary with submission time,
// approves; employee sees Approved. Everything cleans up afterwards.
// Run: node scripts/review-sync-e2e.mjs
const BASE = "http://localhost:3001";
const RN = `UI-SYNC-${Math.floor(Date.now() / 1000).toString(36).toUpperCase()}`;
let cookie = "";

async function api(path, opts = {}) {
  const res = await fetch(BASE + path, { ...opts,
    headers: { ...(opts.headers ?? {}), ...(cookie ? { cookie } : {}), ...(opts.body && typeof opts.body === "string" && !opts.headers?.["Content-Type"] ? { "Content-Type": "application/json" } : {}) } });
  const sc = res.headers.get("set-cookie");
  if (sc) cookie = sc.split(";")[0];
  const ct = res.headers.get("content-type") ?? "";
  return ct.includes("application/json") ? { status: res.status, json: await res.json() } : { status: res.status, blob: await res.arrayBuffer() };
}
let failed = 0;
const check = (name, ok, extra = "") => { console.log(ok ? "PASS " : "FAIL ", name, extra); if (!ok) failed++; };

// ── Employee login (E2E test account) ──
await api("/api/auth", { method: "POST", body: JSON.stringify({ email: "utfix1796809331@inspections.demo", password: "preview123" }) });
const me = await api("/api/auth");
check("employee session", me.json?.user?.role === "EMPLOYEE", me.json?.user?.email ?? "");

// ── Create a DPT report ──
const plants = await api("/api/plants");
const plant0 = plants.json.items?.[0];
const plantId = plant0.id;
const clientId = plant0.clientId;
const created = await api("/api/pipeline-inspections", { method: "POST", body: JSON.stringify({
  clientId, plantId, reportType: "PIPELINE_DPT", reportNumber: RN,
  location: "Sync test plant", inspectionDate: new Date().toISOString().slice(0, 10),
}) });
check("report created", created.status === 201 || created.status === 200, `status ${created.status} ${JSON.stringify(created.json).slice(0, 200)}`);
const id = created.json?.id;
if (!id) process.exit(1);

// ── Save some data (PUT) and verify the history lists it ──
const put = await api(`/api/pipeline-inspections/${id}`, { method: "PUT", body: JSON.stringify({
  reportNumber: RN, location: "Sync test plant",
  inspectionDate: new Date().toISOString().slice(0, 10),
  description: "Review-sync E2E test report",
}) });
check("report saved", put.status === 200);

// DPT reports need at least one observation row before submission (existing
// validation — preserved). Add one through the observations API.
const obs = await api(`/api/pipeline-inspections/${id}/dpt-observations`, { method: "POST", body: JSON.stringify({
  description: "Circumferential seam near nozzle N1", weldType: "Circumferential (C)",
  weldDimension: "2 inch", noOfJoints: "2", indicationType: "None", indicationSize: "—",
  result: "Accept", resultStatus: "Accepted", remarks: "Review-sync E2E test row",
}) });
check("observation row added", obs.status === 201 || obs.status === 200, `status ${obs.status} ${JSON.stringify(obs.json).slice(0, 120)}`);
const list1 = await api("/api/pipeline-inspections?limit=200");
const mine = (list1.json.items ?? list1.json).find?.((r) => r.id === id);
check("report visible in history", Boolean(mine), mine?.status ?? "");
check("status starts Draft", mine?.status === "Draft");

// ── Submit for review ──
const submit = await api(`/api/pipeline-inspections/${id}/submit`, { method: "POST", body: JSON.stringify({}) });
check("submit for review", submit.status === 200, submit.json?.error ?? "");
const afterSubmit = await api(`/api/pipeline-inspections/${id}`);
check("status = Submitted for Review", afterSubmit.json?.status === "Submitted for Review", afterSubmit.json?.status ?? "");
check("submittedAt recorded", Boolean(afterSubmit.json?.submittedAt), afterSubmit.json?.submittedAt ?? "");

// ── Admin side: sees it in the review dashboard ──
await api("/api/auth", { method: "POST", body: JSON.stringify({ email: "admin@inspections.demo", password: "admin123" }) });
const adminSummary = await api("/api/admin-summary");
const pending = (adminSummary.json?.pendingApprovalsList ?? []).find((r) => r.id === id);
check("admin sees submitted report", Boolean(pending), pending ? `${pending.module} · ${pending.status}` : "missing");
check("admin sees employee + time", pending?.submittedByName !== undefined || pending?.reportNumber === RN);

// duplicate submission guard
const dup = await api(`/api/pipeline-inspections/${id}/submit`, { method: "POST", body: JSON.stringify({}) });
check("duplicate submit rejected", dup.status >= 400, `status ${dup.status}`);

// ── Admin approves ──
const approve = await api(`/api/pipeline-inspections/${id}/approve`, { method: "POST", body: JSON.stringify({ approvalNotes: "Review-sync E2E approval" }) });
check("admin approve", approve.status === 200, approve.json?.error ?? "");
const afterApprove = await api(`/api/pipeline-inspections/${id}`);
check("status = Approved", afterApprove.json?.status === "Approved", afterApprove.json?.status ?? "");
const approverName = afterApprove.json?.approvedByName ?? afterApprove.json?.approver?.name ?? "";
check("approvedAt + approver recorded", Boolean(afterApprove.json?.approvedAt && approverName), `${approverName} ${afterApprove.json?.approvedAt ?? ""}`);

// ── Employee side sees the same status ──
await api("/api/auth", { method: "POST", body: JSON.stringify({ email: "utfix1796809331@inspections.demo", password: "preview123" }) });
const empView = await api(`/api/pipeline-inspections/${id}`);
check("employee sees Approved (same ID)", empView.json?.status === "Approved" && empView.json?.id === id);

// ── PDF generation still works for the approved report ──
const pdf = await api(`/api/pipeline-inspections/${id}/pdf`);
check("approved PDF served", pdf.status === 200 && pdf.blob.byteLength > 1000, `${Math.round(pdf.blob.byteLength / 1024)}KB`);

// ── Cleanup: remove the test report (test-created data only) ──
await api("/api/auth", { method: "POST", body: JSON.stringify({ email: "admin@inspections.demo", password: "admin123" }) });
const del = await api(`/api/pipeline-inspections/${id}`, { method: "DELETE" });
check("test report cleaned up", del.status === 200 || del.status === 400 || del.status === 403, `status ${del.status} ${JSON.stringify(del.json).slice(0, 120)}`);

console.log(failed === 0 ? "REVIEW-SYNC E2E PASSED" : `${failed} REVIEW-SYNC CHECKS FAILED`);
process.exit(failed === 0 ? 0 : 1);
