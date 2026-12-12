#!/usr/bin/env python3
"""E2E test for the UT UI fixes / drawing captions / history + dashboard sync.

Covers the checklist:
  6-8   Report History completeness + newest-first ordering (no 100-row cap)
  4     Dashboard covers every module + latest first + counts match DB
  5     Submitted for Review status + submission date/time on the right report
  6     Employee → Admin submit/review sync (same report ID, persisted,
        survives refresh; approve / return both synchronize back)
"""
import json, subprocess, urllib.request, http.cookiejar, os, sys, time

BASE = "http://localhost:3000"

def login(email, password):
    cj = http.cookiejar.CookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
    res = opener.open(urllib.request.Request(BASE + "/api/auth",
        data=json.dumps({"email": email, "password": password}).encode(),
        headers={"Content-Type": "application/json"}, method="POST"))
    res.read()
    tok = next(c.value for c in cj if c.name == "ira_session_v2")
    return opener, tok

def make_call(opener, tok):
    def call(method, path, data=None):
        hdrs = {"Authorization": "Bearer " + tok}
        body = None
        if data is not None:
            body = json.dumps(data).encode(); hdrs["Content-Type"] = "application/json"
        req = urllib.request.Request(BASE + path, data=body, headers=hdrs, method=method)
        try:
            return json.loads(opener.open(req, timeout=120).read())
        except urllib.error.HTTPError as e:
            detail = e.read().decode(errors="replace")[:300]
            raise AssertionError(f"{method} {path} -> HTTP {e.code}: {detail}") from e
    return call

failures = []
def check(label, cond, extra=""):
    print(("PASS  " if cond else "FAIL  ") + label + (f"  {extra}" if extra and not cond else ""))
    if not cond: failures.append(label)

admin_opener, admin_tok = login("admin@inspections.demo", "admin123")
admin = make_call(admin_opener, admin_tok)

# ── fresh employee account ──
emp_email = f"utfix{int(time.time())}@inspections.demo"
admin("POST", "/api/users", {"name": "UT Fixes E2E", "email": emp_email, "password": "e2epass123", "role": "EMPLOYEE"})
emp_opener, emp_tok = login(emp_email, "e2epass123")
emp = make_call(emp_opener, emp_tok)

# ── 1. Report History completeness: pagination loop returns ALL rows ──
total_db = 0
all_rows = []
for page in range(1, 50):
    r = admin("GET", f"/api/pipeline-inspections?pageSize=100&page={page}")
    all_rows.extend(r["items"])
    if len(r["items"]) < 100: break
check("history fetch returns more than the old 100-row cap", len(all_rows) > 100, f"got {len(all_rows)}")
# no duplicates across pages
ids = [r["id"] for r in all_rows]
check("no duplicate report rows across pages", len(ids) == len(set(ids)))

# ── create two pipeline reports + one metro report as the employee ──
clients = emp("GET", "/api/clients")["items"]
client = next((c for c in clients if c.get("plants")), None)
assert client, "no client with plants available"
plant = client["plants"][0]
ts = int(time.time())
r1 = emp("POST", "/api/pipeline-inspections", {
    "reportNumber": f"UTFIX/{ts}/R1", "clientId": client["id"], "plantId": plant["id"],
    "reportType": "PIPELINE_DPT", "inspectionDate": "2026-12-09",
})
r2 = emp("POST", "/api/pipeline-inspections", {
    "reportNumber": f"UTFIX/{ts}/R2", "clientId": client["id"], "plantId": plant["id"],
    "reportType": "PIPELINE_DPT", "inspectionDate": "2026-12-09",
})
m1 = emp("POST", "/api/metro-inspections", {
    "reportNumber": f"UTFIX/{ts}/M1", "clientId": client["id"],
    "reportType": "METRO_DPT", "inspectionDate": "2026-12-09",
    "location": "E2E Test Yard",
})

# The submit guard requires at least one DPT observation row per report —
# add the minimal row first (the real editor does this through Step 2).
def add_dpt(rid):
    return emp("POST", f"/api/pipeline-inspections/{rid}/dpt-observations",
               {"serialNo": 1, "sortOrder": 1, "result": "Accepted"})
add_dpt(r1["id"])
add_dpt(r2["id"])

# ── 2. Employee submits report 1 → status + submittedAt ──
sub = emp("POST", f"/api/pipeline-inspections/{r1['id']}/submit", {})
rec = emp("GET", f"/api/pipeline-inspections/{r1['id']}")
ok_status = rec["status"] == "Submitted for Review" and bool(rec.get("submittedAt"))
check("submit sets 'Submitted for Review' + submittedAt", ok_status, f"status={rec['status']} submittedAt={rec.get('submittedAt')}")

# metro submit path too
msub = emp("POST", f"/api/metro-inspections/{m1['id']}/actions", {"action": "submit"})
mrec = emp("GET", f"/api/metro-inspections/{m1['id']}")
check("metro submit also records submittedAt", mrec["status"] == "Submitted for Review" and bool(mrec.get("submittedAt")))

# ── 3. Admin dashboard: pending queue shows it, newest submission first ──
adm = admin("GET", "/api/admin-summary")
pending = adm["pendingApprovalsList"]
entry = next((p for p in pending if p["id"] == r1["id"]), None)
check("submitted report appears in the admin review queue", entry is not None)
check("queue entry shows employee + submission time",
      entry is not None and entry["inspector"]["name"] == "UT Fixes E2E" and bool(entry.get("submittedAt")))
check("admin queue covers other modules too (metro row present)",
      any(p["id"] == m1["id"] for p in pending))
# ordering: newest submission first
times = [p.get("submittedAt") or p.get("updatedAt") for p in pending]
check("admin queue sorted newest submission first", times == sorted(times, reverse=True))
check("admin counts cover every module", adm["counts"]["totalReports"] >= len(all_rows) + 3, f"total={adm['counts']['totalReports']}")

# ── 4. Employee dashboard: counts + recentList newest first ──
esum = emp("GET", "/api/employee-summary")
check("employee 'Submitted' count reflects the submission", esum["counts"]["mySubmitted"] >= 2, f"got {esum['counts']['mySubmitted']}")
recent_ids = [r["id"] for r in esum["recentList"]]
check("employee recent list is newest first (today's report on top)",
      recent_ids and recent_ids[0] in (r1["id"], r2["id"], m1["id"]), f"top={recent_ids[0] if recent_ids else None}")
check("employee recent list includes the metro report", m1["id"] in recent_ids)
check("employee dashboard counts match history rows",
      esum["counts"]["myTotalReports"] == 3, f"got {esum['counts']['myTotalReports']}")

# ── 5. Admin approves → status syncs to the employee side ──
admin("POST", f"/api/pipeline-inspections/{r1['id']}/approve", {})
rec = emp("GET", f"/api/pipeline-inspections/{r1['id']}")
check("approved status visible to the employee", rec["status"] == "Approved")
esum = emp("GET", "/api/employee-summary")
check("employee approved count updated", esum["counts"]["myApproved"] >= 1)
adm = admin("GET", "/api/admin-summary")
check("approved report left the admin review queue", all(p["id"] != r1["id"] for p in adm["pendingApprovalsList"]))

# ── 6. Return-for-revision flow syncs with comments ──
emp("POST", f"/api/pipeline-inspections/{r2['id']}/submit", {})
admin("POST", f"/api/pipeline-inspections/{r2['id']}/return", {"reviewComments": "Please verify the DPT joint numbers before resubmission."})
rec = emp("GET", f"/api/pipeline-inspections/{r2['id']}")
check("returned status visible to the employee", rec["status"] == "Returned for Revision")
esum = emp("GET", "/api/employee-summary")
ret = next((x for x in esum["returnedList"] if x["id"] == r2["id"]), None)
check("returned list carries admin comments + timestamps",
      ret is not None and ret.get("reviewComments") and bool(ret.get("submittedAt")))

# ── 7. Refresh persistence: everything re-read from the DB ──
rec = emp("GET", f"/api/pipeline-inspections/{r1['id']}")
check("statuses persist after re-fetch (refresh)", rec["status"] == "Approved" and bool(rec.get("submittedAt")))

# ── cleanup: remove the test reports (draft-only deletion where allowed) ──
for path in [f"/api/pipeline-inspections/{r1['id']}", f"/api/pipeline-inspections/{r2['id']}",
             f"/api/metro-inspections/{m1['id']}"]:
    try: admin("DELETE", path)
    except Exception: pass

print("\nUT FIXES E2E " + ("PASSED" if not failures else f"FAILED ({len(failures)})"))
sys.exit(0 if not failures else 1)
