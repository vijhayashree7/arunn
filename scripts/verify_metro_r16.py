#!/usr/bin/env python3
"""Round 16 verification — Metro PT(DPT)/MPT corrections:
1. DPT Conclusion/Remarks: new editable field round-trips (save → state →
   PDF strip); legacy DPT without a conclusion is untouched (no strip).
2. Reviewed By = selected client everywhere: server save-sync mirrors the
   client into approvedByHeading (DPT top-level / MPT signOff), and the PDF
   approvals Organization cell prints the client — including after a client
   change (no stale name). Existing reports are only read, never written."""
import json
import sqlite3
import http.cookiejar
import urllib.request

import fitz

BASE = "http://localhost:3000"
OUT = "download/preview/metro"
PAGE_H = 841.89
APPROVALS_BLOCK_H = 142
CONCL = "Can use for 3 years \u2013 ACCEPTED"

jar = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
op.open(urllib.request.Request(
    BASE + "/api/auth",
    data=json.dumps({"email": "admin@inspections.demo", "password": "admin123"}).encode(),
    headers={"Content-Type": "application/json"}, method="POST"))
TOKEN = next(c.value for c in jar if c.name == "ira_session_v2")
H = {"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"}

db = sqlite3.connect("db/custom.db")
clients = db.execute("SELECT id, name FROM Client ORDER BY name").fetchall()
assert len(clients) >= 2, "need at least two clients"
(CL_A_ID, CL_A), (CL_B_ID, CL_B) = clients[0], clients[1]
fails = []
test_ids = []

# idempotent start: remove leftovers from a previous run of this script
for num in ("ZRT16-DPT", "ZRT16-MPT"):
    row = db.execute(
        "SELECT id FROM MetroInspection WHERE reportNumber=?", (num,)).fetchone()
    if row:
        db.execute("DELETE FROM MetroPhoto WHERE metroInspectionId=?", (row[0],))
        db.execute("DELETE FROM MetroReportRevision WHERE metroInspectionId=?", (row[0],))
        db.execute("DELETE FROM MetroInspection WHERE id=?", (row[0],))
db.commit()


def api(method, path, payload=None):
    req = urllib.request.Request(
        BASE + path, method=method,
        data=json.dumps(payload).encode() if payload is not None else None,
        headers=H)
    return json.loads(op.open(req, timeout=300).read())


def pdf_of(rid, out):
    data = op.open(urllib.request.Request(
        f"{BASE}/api/metro-inspections/{rid}/pdf", headers=H), timeout=300).read()
    open(out, "wb").write(data)
    return fitz.open(stream=data, filetype="pdf")


def approvals_org_text(doc):
    """Text right of the 'Organization' label in the approvals footer
    (client-side column, x > 340) — the Reviewed By org cell."""
    for pg in doc:
        words = pg.get_text("words")
        org = [w for w in words if w[4] == "Organization"]
        if org:
            oy = (org[0][1] + org[0][3]) / 2
            row = [w for w in words
                   if abs((w[1] + w[3]) / 2 - oy) < 6 and w[0] > 340]
            return pg, " ".join(w[4] for w in sorted(row, key=lambda w: w[0]))
    return None, ""


# ── 1. Legacy DPT ("001") — read-only: no conclusion strip, PDF fine ────
doc = pdf_of(db.execute(
    "SELECT id FROM MetroInspection WHERE reportNumber='001' AND reportType='METRO_DPT'"
).fetchone()[0], f"{OUT}/r16-legacy-dpt-001.pdf")
legacy_text = "".join(p.get_text() for p in doc)
if CONCL in legacy_text:
    fails.append("legacy DPT: conclusion text unexpectedly present")
org_pg, org_txt = approvals_org_text(doc)
known = [name for _, name in clients]
if not any(n in org_txt for n in known):
    fails.append(f"legacy DPT: approvals org cell = '{org_txt}', expected a client name")
print(f"legacy DPT 001: pages={len(doc)} org='{org_txt}' conclusion-strip={'yes' if CONCL in legacy_text else 'no'}")
doc.close()

# ── 2. New DPT test report — conclusion round-trip + Reviewed By sync ───
r = api("POST", "/api/metro-inspections", {
    "reportNumber": "ZRT16-DPT", "clientId": CL_A_ID,
    "location": "Round16 Test Plant", "reportType": "METRO_DPT",
    "inspectorName": "Test Inspector", "inspectionDate": "2026-12-02",
})
test_ids.append(r["id"])
saved = api("PUT", f"/api/metro-inspections/{r['id']}", {
    "formState": {
        "conclusion": CONCL,
        "rows": [{"id": "r1", "walerLevel": "L1", "strutId": "S-01", "qty": "2",
                  "description": "Bracket weld", "type": "Fillet", "moc": "Carbon Steel",
                  "result": "Accepted", "remarks": ""}],
    },
})
st = json.loads(saved["formState"])
if st.get("conclusion") != CONCL:
    fails.append(f"DPT: conclusion not round-tripped (got '{st.get('conclusion')}')")
if st.get("approvedByHeading") != CL_A:
    fails.append(f"DPT: Reviewed By not synced to client (got '{st.get('approvedByHeading')}')")
doc = pdf_of(r["id"], f"{OUT}/r16-test-dpt.pdf")
p1 = doc[0].get_text().replace("\n", " ")
if CONCL not in p1:
    fails.append("DPT: conclusion strip missing on page 1 of the PDF")
org_pg, org_txt = approvals_org_text(doc)
if org_txt != CL_A:
    fails.append(f"DPT: Reviewed By org = '{org_txt}', expected '{CL_A}'")
# layout: the conclusion strip and table sit ABOVE the approvals heading,
# and the pinned approvals block fits inside the page
words = org_pg.get_text("words") if org_pg is not None else []
ap = [w for w in words if w[4] == "Approvals"]
if ap:
    ay = ap[0][1]
    for label in (CONCL, "S-01"):
        ww = [w for w in words if w[4] in label.split()]
        if ww and max(w[3] for w in ww) > ay - 2:
            fails.append(f"DPT: '{label}' intrudes into the approvals band")
    if (ay - 5) + APPROVALS_BLOCK_H > PAGE_H - 20:
        fails.append(f"DPT: approvals block bottom {(ay - 5) + APPROVALS_BLOCK_H:.1f} past the page bottom")
print(f"test DPT: pages={len(doc)} org='{org_txt}' conclusion-on-p1={CONCL in p1} approvalsY={ay:.1f}" if ap else "test DPT: approvals not found")
doc.close()

# ── 3. New MPT test report — signOff Reviewed By sync (field omitted) ───
r = api("POST", "/api/metro-inspections", {
    "reportNumber": "ZRT16-MPT", "clientId": CL_A_ID,
    "location": "Round16 Test Plant", "reportType": "METRO_MPT",
    "inspectorName": "Test Inspector", "inspectionDate": "2026-12-02",
})
test_ids.append(r["id"])
saved = api("PUT", f"/api/metro-inspections/{r['id']}", {
    "formState": {
        "signOff": {"inspectedName": "R. Kumar", "approvedName": "Client Rep",
                    "inspectedDate": "2026-12-02", "approvedDate": "2026-12-02"},
    },
})
st = json.loads(saved["formState"])
if st.get("signOff", {}).get("approvedByHeading") != CL_A:
    fails.append(f"MPT: signOff Reviewed By not synced (got '{st.get('signOff', {}).get('approvedByHeading')}')")
doc = pdf_of(r["id"], f"{OUT}/r16-test-mpt.pdf")
org_pg, org_txt = approvals_org_text(doc)
if org_txt != CL_A:
    fails.append(f"MPT: Reviewed By org = '{org_txt}', expected '{CL_A}'")
print(f"test MPT: pages={len(doc)} org='{org_txt}' signOffHeading='{st.get('signOff', {}).get('approvedByHeading')}'")
doc.close()

# ── 4. Client change on the TEST DPT → Reviewed By follows, no stale ────
db.execute("UPDATE MetroInspection SET clientId=? WHERE id=?", (CL_B_ID, test_ids[0]))
db.commit()
doc = pdf_of(test_ids[0], f"{OUT}/r16-test-dpt-clientb.pdf")
org_pg, org_txt = approvals_org_text(doc)
if org_txt != CL_B:
    fails.append(f"DPT after client change: Reviewed By org = '{org_txt}', expected '{CL_B}' (stale name)")
if CL_A in org_txt:
    fails.append("DPT after client change: stale old client name still present")
print(f"test DPT after client change: org='{org_txt}' (was '{CL_A}')")
doc.close()

# ── cleanup: remove ONLY the test reports created here ──────────────────
for tid in test_ids:
    db.execute("DELETE FROM MetroPhoto WHERE metroInspectionId=?", (tid,))
    db.execute("DELETE FROM MetroReportRevision WHERE metroInspectionId=?", (tid,))
    db.execute("DELETE FROM MetroInspection WHERE id=?", (tid,))
db.commit()
print(f"cleaned up {len(test_ids)} test reports")

if fails:
    print("FAILURES:")
    for f in fails:
        print("  ✗", f)
    raise SystemExit(1)
print("ROUND-16 METRO CHECKS PASSED")
