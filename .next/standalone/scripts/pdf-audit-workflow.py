#!/usr/bin/env python3
"""PDF audit — approval workflow: draft → submit → approve, then verify the
persisted PDF is served from disk and the revisions endpoint works."""
import json, subprocess, time, urllib.request, urllib.error

BASE = "http://localhost:3000"
ADMIN = "cmvoyxxdn0000sx4ao65tzrsp"
picks = json.load(open("/tmp/pdf-audit-picks.json"))
p = picks["PIPELINE_MPT"]  # Draft, owned by an employee
EMP = p["inspectorId"]
RID = p["id"]
ok_all = [True]

def api(method, path, data, token):
    req = urllib.request.Request(BASE + path,
        data=json.dumps(data).encode() if data is not None else None,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        method=method)
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.status, json.loads(r.read() or b"null"), time.time() - t0
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:300], time.time() - t0

def check(label, ok, extra=""):
    print(f"  {'✓' if ok else '✗'} {label}" + (f" [{extra}]" if extra and not ok else ""))
    ok_all[0] = ok_all[0] and ok

# 1. submit as the owning employee
st, r, _ = api("POST", f"/api/pipeline-inspections/{RID}/submit", {"submissionNotes": "audit wf"}, EMP)
check("submit (employee)", st in (200, 201), f"{st} {r}")
# 2. approve as admin (persisted PDF is generated at approval time)
st, r, dt = api("POST", f"/api/pipeline-inspections/{RID}/approve", {"approvalNotes": "audit wf approve"}, ADMIN)
check("approve (admin)", st in (200, 201), f"{st} {r}")
pdf_path = (r or {}).get("pdfPath") if isinstance(r, dict) else None
check("pdfPath persisted at approval", bool(pdf_path), str(pdf_path))

# 3. download current PDF as admin → must be the persisted bytes (fast)
req = urllib.request.Request(f"{BASE}/api/pipeline-inspections/{RID}/pdf?orientation=landscape",
                             headers={"Authorization": f"Bearer {ADMIN}"})
t0 = time.time()
body = urllib.request.urlopen(req, timeout=120).read()
dt = time.time() - t0
check("current PDF download 200", True)
check("current PDF served fast (persisted)", dt < 0.6, f"{dt:.2f}s")
st2, r2, _ = api("GET", f"/api/pipeline-inspections/{RID}", None, ADMIN)
rev = (r2 or {}).get("currentApprovedRevisionId") if isinstance(r2, dict) else None

# 4. revisions endpoint — download the approved revision PDF (what the new
#    Revision History button calls)
revid = None
import sqlite3
con = sqlite3.connect("file:/home/z/my-project/db/custom.db?mode=ro", uri=True)
row = con.execute("SELECT id, revisionNumber, status, pdfPath FROM ReportRevision WHERE pipelineInspectionId=? ORDER BY revisionNumber DESC LIMIT 1", (RID,)).fetchone()
con.close()
if row:
    revid, revno, rstatus, rpdf = row
    check("ReportRevision row created (Approved)", rstatus == "Approved", rstatus)
    req2 = urllib.request.Request(f"{BASE}/api/pipeline-inspections/{RID}/revisions/{revid}/pdf",
                                  headers={"Authorization": f"Bearer {ADMIN}"})
    try:
        b2 = urllib.request.urlopen(req2, timeout=120).read()
        open("/tmp/pdf-audit/revision-mpt.pdf", "wb").write(b2)
        info = subprocess.run(["pdfinfo", "/tmp/pdf-audit/revision-mpt.pdf"], capture_output=True, text=True).stdout
        pages = [l.split(":")[1].strip() for l in info.splitlines() if l.startswith("Pages")]
        check("revision PDF downloads + valid", bool(pages), f"{len(b2)}B pages={pages}")
    except urllib.error.HTTPError as e:
        check("revision PDF downloads + valid", False, f"{e.code} {e.read()[:200]}")
else:
    check("ReportRevision row created (Approved)", False, "no rows")

# 5. cleanup? NO — keep the approved report (workflow data must persist).
print(f"\n═══ workflow {'PASS' if ok_all[0] else 'FAIL'} ═══")
