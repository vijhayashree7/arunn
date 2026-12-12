#!/usr/bin/env python3
"""Functional verification of the ArunTech app running from branch
feature/new-application-updates (commit 17f07a0).

Exercises: login, every module's list API, the employee -> admin
submit/review workflow, and PDF generation — using clearly identified
test data (prefix UTFIX-) only; existing reports are only ever read.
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
    def call(method, path, data=None, raw=False):
        hdrs = {"Authorization": "Bearer " + tok}
        body = None
        if data is not None:
            body = json.dumps(data).encode(); hdrs["Content-Type"] = "application/json"
        req = urllib.request.Request(BASE + path, data=body, headers=hdrs, method=method)
        try:
            r = opener.open(req, timeout=180)
            if raw: return r.read()
            return json.loads(r.read())
        except urllib.error.HTTPError as e:
            detail = e.read().decode(errors="replace")[:250]
            raise AssertionError(f"{method} {path} -> HTTP {e.code}: {detail}") from e
    return call

failures = []
def check(label, cond, extra=""):
    print(("PASS  " if cond else "FAIL  ") + label + (f"  {extra}" if extra and not cond else ""))
    if not cond: failures.append(label)

admin_opener, admin_tok = login("admin@inspections.demo", "admin123")
admin = make_call(admin_opener, admin_tok)
print("logged in as admin ✓")

# ── 1. every module's list API ──
for name, path in [("Piping/Pipeline (UT/Vessel/Tank/DPT/MPT/Weld Scan)", "/api/pipeline-inspections"),
                   ("Metro", "/api/metro-inspections"), ("VBT", "/api/vbt"),
                   ("ECT", "/api/ect"), ("RFET", "/api/rfet"), ("RLA (API)", "/api/rla"),
                   ("Hardness", "/api/hardness")]:
    try:
        r = admin("GET", path + "?pageSize=100")
        n = len(r.get("items", []))
        print(f"PASS  {name}: {n} record(s)")
    except AssertionError as e:
        check(name, False, str(e))

# ── 2. dashboards ──
adm = admin("GET", "/api/admin-summary")
check("admin dashboard summary returns counts", "counts" in adm and "pendingApprovalsList" in adm)

# ── 3. employee workflow on the branch code ──
emp_email = f"branchcheck{int(time.time())}@inspections.demo"
admin("POST", "/api/users", {"name": "Branch Check E2E", "email": emp_email, "password": "e2epass123", "role": "EMPLOYEE"})
emp_opener, emp_tok = login(emp_email, "e2epass123")
emp = make_call(emp_opener, emp_tok)

clients = emp("GET", "/api/clients")["items"]
client = next((c for c in clients if c.get("plants")), None)
assert client, "no client with plants"
plant = client["plants"][0]
ts = int(time.time())

r1 = emp("POST", "/api/pipeline-inspections", {
    "reportNumber": f"UTFIX/{ts}/BR1", "clientId": client["id"], "plantId": plant["id"],
    "reportType": "PIPELINE_DPT", "inspectionDate": "2026-12-10",
})
emp("POST", f"/api/pipeline-inspections/{r1['id']}/dpt-observations",
    {"serialNo": 1, "sortOrder": 1, "result": "Accepted"})
emp("POST", f"/api/pipeline-inspections/{r1['id']}/submit", {})
rec = emp("GET", f"/api/pipeline-inspections/{r1['id']}")
check("employee create + submit works (status + submittedAt)",
      rec["status"] == "Submitted for Review" and bool(rec.get("submittedAt")))

adm = admin("GET", "/api/admin-summary")
check("submitted report visible in admin review queue",
      any(p["id"] == r1["id"] for p in adm["pendingApprovalsList"]))

admin("POST", f"/api/pipeline-inspections/{r1['id']}/approve", {})
rec = emp("GET", f"/api/pipeline-inspections/{r1['id']}")
check("admin approval synchronizes to the employee view", rec["status"] == "Approved")

# ── 4. hardness module end-to-end (the branch's newest module) ──
h1 = emp("POST", "/api/hardness", {
    "reportNumber": f"UTFIX/{ts}/H1", "clientId": client["id"],
    "location": "Branch Check Yard", "inspectionDate": "2026-12-10",
})
hrec = emp("GET", f"/api/hardness/{h1['id']}")
check("hardness report created and retrievable", hrec.get("reportNumber") == f"UTFIX/{ts}/H1")

# ── 5. PDF generation from ACTUAL saved data (existing reports: read-only) ──
pdf_ok = 0
for label, path in [("pipeline PDF (existing)", "/api/pipeline-inspections/" + admin("GET", "/api/pipeline-inspections?pageSize=1")["items"][0]["id"] + "/pdf"),
                    ("metro PDF (existing)", "/api/metro-inspections/" + admin("GET", "/api/metro-inspections?pageSize=1")["items"][0]["id"] + "/pdf"),
                    ("hardness PDF (new test report)", f"/api/hardness/{h1['id']}/pdf"),
                    ("vbt PDF (existing)", "/api/vbt/" + admin("GET", "/api/vbt?pageSize=1")["items"][0]["id"] + "/pdf")]:
    try:
        buf = admin("GET", path, raw=True)
        ok = buf[:4] == b"%PDF"
        pdf_ok += ok
        print(("PASS  " if ok else "FAIL  ") + label)
    except AssertionError as e:
        check(label, False, str(e))
check("PDF generation works for real saved reports", pdf_ok == 4, f"{pdf_ok}/4")

# ── cleanup test reports ──
for path in [f"/api/pipeline-inspections/{r1['id']}", f"/api/hardness/{h1['id']}"]:
    try: admin("DELETE", path)
    except Exception: pass

print("\nBRANCH FUNCTIONAL CHECK " + ("PASSED" if not failures else f"FAILED ({len(failures)})"))
sys.exit(0 if not failures else 1)
