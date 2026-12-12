#!/usr/bin/env python3
"""E2E verification of the company-fixed Reviewed By (M.Dharmaraj).

Covers:
  1. ECT: save a draft formState carrying a WRONG reviewer → server must
     persist M.Dharmaraj / ASNT NDT-ECT-Level-3.
  2. ECT PDF: generate → text must contain the fixed reviewer, and the PDF
     must not contain the wrong reviewer that was sent.
  3. Pipeline: create a report with a wrong secondReviewedByName → stored
     row must carry the fixed reviewer.
  4. VBT / RFET / RLA: save wrong reviewer → forced.
  5. Historical data: the user's existing ECT report rows are unchanged.
Cleans up every test report it creates.
"""
import io
import json
import sqlite3
import subprocess
import sys
import urllib.request

BASE = "http://localhost:3000"
FIXED_NAME = "M.Dharmaraj"
FIXED_DESG = "ASNT NDT-ECT-Level-3"
WRONG_NAME = "WRONG-REVIEWER-XY"
WRONG_DESG = "WRONG-DESIGNATION-XY"

jar_cookies = {}
failures = []


def call(method, path, payload=None, raw=False):
    body = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(BASE + path, data=body, method=method)
    req.add_header("Content-Type", "application/json")
    if jar_cookies:
        req.add_header("Cookie", "; ".join(f"{k}={v}" for k, v in jar_cookies.items()))
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            set_cookie = r.headers.get_all("Set-Cookie") or []
            for c in set_cookie:
                kv = c.split(";", 1)[0]
                if "=" in kv:
                    k, v = kv.split("=", 1)
                    jar_cookies[k] = v
            data = r.read()
            return r.status, (data if raw else json.loads(data))
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def check(label, cond, extra=""):
    print(("PASS  " if cond else "FAIL  ") + label + (f"  [{extra}]" if extra and not cond else ""))
    if not cond:
        failures.append(label)


# ── login ──
code, me = call("POST", "/api/auth", {"email": "admin@inspections.demo", "password": "admin123"})
check("login", code == 200 and me.get("role") == "ADMIN", f"{code}")

# ── shared fixtures: first client / first plant of that client ──
code, clients = call("GET", "/api/clients")
check("clients list", code == 200 and clients, f"{code}")
CLIENT = (clients.get("items") if isinstance(clients, dict) else clients)[0]
CLIENT_ID = CLIENT["id"]
code, plants = call("GET", "/api/plants")
plants = plants.get("items") if isinstance(plants, dict) else plants
# Use the first plant (with its owning client) so pipeline's
# client↔plant consistency check passes.
PLANT = plants[0] if plants else None
PLANT_ID = PLANT["id"] if PLANT else None
CLIENT_ID = PLANT["clientId"] if PLANT else None
LOCATION = (PLANT.get("location") or "RB Verify Location") if PLANT else "RB Verify Location"

# ── snapshot existing user report (historical protection) ──
db = sqlite3.connect("db/custom.db")
before_ect = db.execute("select id, formState from EctInspection order by createdAt").fetchall()

# ── 1+2. ECT draft with a wrong reviewer ──
code, created = call("POST", "/api/ect", {
    "reportNumber": "RB-VERIFY-001", "inspectorName": "RB Verify",
    "clientId": CLIENT_ID, "location": LOCATION,
})
check("ECT create", code in (200, 201), f"{code}")
rid = created["id"]

wrong_state = {
    "equipmentName": "RB Verify Condenser",
    "signReviewed": {"name": WRONG_NAME, "designation": WRONG_DESG, "date": "2026-12-09"},
}
code, upd = call("PUT", f"/api/ect/{rid}", {"formState": wrong_state})
check("ECT update accepted", code == 200, f"{code}")
code, got = call("GET", f"/api/ect/{rid}")
st = json.loads(got["formState"])
check("ECT reviewer forced on save", st["signReviewed"]["name"] == FIXED_NAME
      and st["signReviewed"]["designation"] == FIXED_DESG,
      f"{st['signReviewed']}")

code, pdf = call("GET", f"/api/ect/{rid}/pdf", raw=True)
check("ECT PDF generated", code == 200 and pdf[:4] == b"%PDF", f"{code} {len(pdf)}")
txt = subprocess.run(["pdftotext", "-", "-"], input=pdf, capture_output=True).stdout.decode("utf8", "ignore")
check("ECT PDF shows M.Dharmaraj", FIXED_NAME in txt)
check("ECT PDF shows ASNT NDT-ECT-Level-3", FIXED_DESG in txt)
check("ECT PDF wrong reviewer NOT present", WRONG_NAME not in txt)

# ── 3. Pipeline create with wrong reviewer ──
code, created = call("POST", "/api/pipeline-inspections", {
    "reportNumber": "RB-VERIFY-002",
    "reportType": "PIPING",
    "clientId": CLIENT_ID,
    "plantId": PLANT_ID,
    "inspectorName": "RB Verify",
    "secondReviewedByName": WRONG_NAME,
    "secondReviewedByDesignation": WRONG_DESG,
})
check("Pipeline create accepted", code in (200, 201), f"{code} {created if code >= 400 else ''}")
if code in (200, 201):
    pid = created["id"]
    code, got = call("GET", f"/api/pipeline-inspections/{pid}")
    check("Pipeline reviewer forced", got.get("secondReviewedByName") == FIXED_NAME
          and got.get("secondReviewedByDesignation") == FIXED_DESG,
          f"{got.get('secondReviewedByName')} / {got.get('secondReviewedByDesignation')}")
    code, _ = call("DELETE", f"/api/pipeline-inspections/{pid}")
    check("Pipeline test report deleted", code in (200, 204), f"{code}")

# ── 4. VBT / RFET / RLA force ──
for module, path, state_key in (
    ("VBT", "vbt", "signReviewed"),
    ("RFET", "rfet", "signReviewed"),
):
    code, created = call("POST", f"/api/{module.lower() if module != 'VBT' else 'vbt'}", {
        "reportNumber": f"RB-VERIFY-{module}", "inspectorName": "RB Verify",
        "clientId": CLIENT_ID, "location": LOCATION,
    })
    create_ok = code in (200, 201)
    if not create_ok and module == "VBT":
        code, created = call("POST", "/api/vbt/vbt", {
            "reportNumber": "RB-VERIFY-VBT", "inspectorName": "RB Verify",
            "clientId": CLIENT_ID, "location": LOCATION,
        })
        create_ok = code in (200, 201)
    check(f"{module} create", create_ok, f"{code}")
    if create_ok:
        mid = created["id"]
        wrong = {"signReviewed": {"name": WRONG_NAME, "designation": WRONG_DESG, "date": "2026-12-09"}}
        if module == "VBT":
            wrong["tankName"] = "RB Verify Tank"
        else:
            wrong["equipmentName"] = "RB Verify Unit"
        code, _ = call("PUT", f"/api/{path}/{mid}", {"formState": wrong})
        code, got = call("GET", f"/api/{path}/{mid}")
        st = json.loads(got["formState"])
        check(f"{module} reviewer forced", st[state_key]["name"] == FIXED_NAME
              and st[state_key]["designation"] == FIXED_DESG, f"{st[state_key]}")
        code, _ = call("DELETE", f"/api/{path}/{mid}")
        check(f"{module} test report deleted", code in (200, 204), f"{code}")

# RLA create + update
code, created = call("POST", "/api/rla", {
    "reportNumber": "RB-VERIFY-RLA", "inspectorName": "RB Verify",
    "clientId": CLIENT_ID, "location": LOCATION,
})
rla_ok = code in (200, 201)
check("RLA create", rla_ok, f"{code}")
if rla_ok:
    mid = created["id"]
    wrong = {"reviewedBy": {"name": WRONG_NAME, "designation": WRONG_DESG, "date": "2026-12-09", "signaturePath": None}}
    code, _ = call("PUT", f"/api/rla/{mid}", {"formState": wrong})
    code, got = call("GET", f"/api/rla/{mid}")
    st = json.loads(got["formState"])
    check("RLA reviewer forced", st["reviewedBy"]["name"] == FIXED_NAME
          and st["reviewedBy"]["designation"] == FIXED_DESG, f"{st['reviewedBy']}")
    code, _ = call("DELETE", f"/api/rla/{mid}")
    check("RLA test report deleted", code in (200, 204), f"{code}")

# ── 5. historical ECT reports unchanged ──
db2 = sqlite3.connect("db/custom.db")
after_ect = db2.execute("select id, formState from EctInspection where reportNumber not like 'RB-VERIFY-%' order by createdAt").fetchall()
before_user = [r for r in before_ect]
same = len(after_ect) == len(before_user) and all(a[0] == b[0] and a[1] == b[1] for a, b in zip(after_ect, before_user))
check("Historical ECT reports unchanged", same, f"before {len(before_user)} after {len(after_ect)}")

# ── cleanup ECT test report + its photos dir ──
code, _ = call("DELETE", f"/api/ect/{rid}")
check("ECT test report deleted", code in (200, 204), f"{code}")

print()
if failures:
    print("RESULT: FAIL —", len(failures), "failures")
    for f in failures:
        print("  -", f)
    sys.exit(1)
print("RESULT: PASS — Reviewed By is fixed to M.Dharmaraj / ASNT NDT-ECT-Level-3 everywhere tested")
