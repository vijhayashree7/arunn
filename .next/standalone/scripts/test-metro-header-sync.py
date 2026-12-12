#!/usr/bin/env python3
"""Metro Report Header synchronization test — all four Metro types.

For each type: create a report, save formState with STALE Client/Report-No/
Location values via PUT (with an updated header location), then verify:
  1. persisted formState fields == header values (route-side sync),
  2. PDF shows the header client name / report number / CURRENT location,
     and none of the stale values,
  3. changing ONLY the header location (no formState re-save) still shows
     the new location in the PDF (render-time injection),
  4. unrelated fields (e.g. MPT clientLine2) are untouched.
"""
import json, subprocess, urllib.request, urllib.error

TOKEN = open("/tmp/metro-token.txt").read().strip()
BASE = "http://localhost:3000"
RESULTS = []

def api(method, path, data=None):
    req = urllib.request.Request(BASE + path,
        data=json.dumps(data).encode() if data is not None else None,
        headers={"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"},
        method=method)
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:400]

def flat(x):
    """pdftotext wraps narrow cells mid-value; containment checks must
    ignore all whitespace."""
    return "".join(x.split())

def check(label, ok, extra=""):
    print(f"  {'✓' if ok else '✗'} {label}" + (f"  [{extra}]" if extra and not ok else ""))
    RESULTS.append(ok)

clients = api("GET", "/api/clients?scope=metro")[1]["items"]
CASES = [
    # type, stale overrides, PDF text assertions for the type
    ("METRO_MPT",  {"reportNo": "R/OLD-MPT", "clientLine1": "Old Client MPT"},
     {"clientLine2": "Kanchipuram Yard Line"}),
    ("METRO_DPT",  {"reportNo": "R/OLD-DPT", "clientLine1": "Old Client DPT", "location": "Old Location DPT"}, []),
    ("METRO_UT",   {"testReportNo": "R/OLD-UT", "client": "Old Client UT", "jobLocation": "Old Location UT"}, []),
    ("METRO_WPQT", {"reportNo": "R/OLD-WPQT", "company": "Old Client WPQT", "location": "Old Location WPQT"}, []),
]
# which formState keys each type must hold the header values in
SYNC_KEYS = {
    "METRO_MPT":  {"reportNo": "rn", "clientLine1": "client"},
    "METRO_DPT":  {"reportNo": "rn", "location": "loc", "clientLine1": "client"},
    "METRO_UT":   {"testReportNo": "rn", "jobLocation": "loc", "client": "client"},
    "METRO_WPQT": {"reportNo": "rn", "location": "loc", "company": "client"},
}

for idx, (rtype, stale, untouched) in enumerate(CASES):
    label = rtype.replace("METRO_", "")
    client = clients[idx % len(clients)]
    cname = client["name"]
    num = f"ATL/MTR-{label}/2026/SYNC"
    loc1, loc2 = "Sync Yard One", "Sync Yard Two"

    # create
    st, r = api("POST", "/api/metro-inspections", {
        "reportType": rtype, "reportNumber": num, "clientId": client["id"],
        "location": loc1, "inspectorName": "Sync Tester", "inspectionDate": "2026-11-20"})
    assert st in (200, 201), (st, r)
    rid = r["id"]

    # 1. PUT stale formState + (same) header → route must sync on save
    st, cur = api("GET", f"/api/metro-inspections/{rid}")
    fstate = json.loads(cur["formState"] or "{}")
    fstate.update(stale)
    fstate.update(untouched)  # fields that must survive the sync untouched
    st, _ = api("PUT", f"/api/metro-inspections/{rid}",
                {"reportNumber": num, "location": loc1, "formState": fstate})
    assert st == 200, (st, r)
    st, cur = api("GET", f"/api/metro-inspections/{rid}")
    saved = json.loads(cur["formState"] or "{}")
    for key, src in SYNC_KEYS[rtype].items():
        want = num if src == "rn" else (loc1 if src == "loc" else cname)
        check(f"{label}: saved formState {key} == header {src}", saved.get(key) == want,
              f"got {saved.get(key)!r} want {want!r}")

    # 2. PDF with header location changed WITHOUT re-saving formState
    st, _ = api("PUT", f"/api/metro-inspections/{rid}", {"location": loc2})
    assert st == 200
    req = urllib.request.Request(f"{BASE}/api/metro-inspections/{rid}/pdf",
                                 headers={"Authorization": f"Bearer {TOKEN}"})
    open("/tmp/pdftest/sync.pdf", "wb").write(urllib.request.urlopen(req).read())
    txt = subprocess.run(["pdftotext", "/tmp/pdftest/sync.pdf", "-"],
                         capture_output=True, text=True).stdout
    pdf = flat(txt)
    check(f"{label}: PDF shows report number", flat(num) in pdf)
    check(f"{label}: PDF shows header client name", flat(cname) in pdf)
    check(f"{label}: PDF shows CURRENT header location", flat(loc2) in pdf, loc2)
    check(f"{label}: PDF shows no stale values",
          all(flat(x) not in pdf for x in stale.values()), str(stale.values()))
    check(f"{label}: PDF shows no old location", flat(loc1) not in pdf)

    # 3. untouched related fields survive (MPT clientLine2 = yard/location line)
    for key in untouched:
        check(f"{label}: unrelated field {key} preserved",
              saved.get(key) == untouched[key])

    # 4. cleanup
    api("DELETE", f"/api/metro-inspections/{rid}")

print(f"\n═══ {sum(RESULTS)}/{len(RESULTS)} checks passed ═══")
