#!/usr/bin/env python3
"""Removable-column feature test: Metro DPT + MPT examination results.

For each hidden-column variant: PUT formState, GET detail (data intact),
generate PDF, assert removed columns absent and remaining columns present
in every page's text. Then restore, verify all columns return, add-row
behaviour, and existing-report regression.
"""
import json, subprocess, urllib.request, urllib.error

TOKEN = open("/tmp/metro-token.txt").read().strip()
BASE = "http://localhost:3000"
CLIENT = "cmvw1lelc0006q29l6khqrugw"
PLANT = "cmvw1leld0008q29londobokh"

def api(method, path, data=None):
    req = urllib.request.Request(BASE + path,
        data=json.dumps(data).encode() if data is not None else None,
        headers={"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"},
        method=method)
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:200]

def pdf_text(rid):
    req = urllib.request.Request(f"{BASE}/api/metro-inspections/{rid}/pdf",
                                 headers={"Authorization": f"Bearer {TOKEN}"})
    open("/tmp/pdftest/rc.pdf", "wb").write(urllib.request.urlopen(req).read())
    return subprocess.run(["pdftotext", "/tmp/pdftest/rc.pdf", "-"],
                          capture_output=True, text=True).stdout

MPT_ROWS = [{"id": f"m{i}", "strutId": f"S-{i}", "partNo": f"P-{i}",
             "description": f"Desc-{chr(64+i)}", "type": "Butt Weld", "moc": "MS",
             "joint": f"J-{i}", "meter": f"Mt-{i}", "result": "Accepted",
             "remarks": f"RM-{i}"} for i in range(1, 4)]
DPT_ROWS = [{"id": f"d{i}", "walerLevel": f"WL-{i}", "strutId": f"DS-{i}",
             "qty": f"Q-{i}", "description": f"DDesc-{chr(64+i)}", "type": "Butt Weld",
             "moc": "MS", "result": "Accepted", "remarks": f"DRM-{i}"} for i in range(1, 4)]

def make_report(rtype, num, rows, extra=None):
    st, r = api("GET", "/api/metro-inspections")
    existing = next((x for x in r["items"] if x["reportNumber"] == num), None) if st == 200 else None
    if existing:
        rid = existing["id"]
    else:
        # pick a real client id from the Metro master list
        meta = api("GET", "/api/clients?scope=metro")[1]["items"]
        cid = meta[0]["id"]
        st, r = api("POST", "/api/metro-inspections", {
            "reportType": rtype, "reportNumber": num, "clientId": cid,
            "location": "Test Yard", "inspectorName": "Test Inspector",
            "inspectionDate": "2026-11-20"})
        assert st in (200, 201), r
        rid = r["id"]
    st, cur = api("GET", f"/api/metro-inspections/{rid}")
    state = json.loads(cur["formState"] or "{}")
    state["rows"] = rows
    state["hiddenResultColumns"] = []  # start every variant from the full table
    if extra: state.update(extra)
    cur["formState"] = state  # route expects an object
    st, _ = api("PUT", f"/api/metro-inspections/{rid}", cur)
    assert st == 200, st
    return rid

def set_hidden(rid, hidden):
    st, cur = api("GET", f"/api/metro-inspections/{rid}")
    state = json.loads(cur["formState"] or "{}")
    state["hiddenResultColumns"] = hidden
    cur["formState"] = state  # route expects an object
    st, _ = api("PUT", f"/api/metro-inspections/{rid}", cur)
    assert st == 200
    return state

def check(label, txt, absent, present):
    bad = [a for a in absent if a in txt]
    miss = [p for p in present if p not in txt]
    ok = not bad and not miss
    print(f"  {'✓' if ok else '✗'} {label}" + (f"  unexpected: {bad}" if bad else "") + (f"  missing: {miss}" if miss else ""))
    return ok

results = []

# ─── MPT variants ───
mpt_id = make_report("METRO_MPT", "ATL/MTR-MPT/2026/RC1", MPT_ROWS)
print(f"MPT report {mpt_id}")
results.append(check("no hidden (full table)", pdf_text(mpt_id), [],
    ["Strut Id", "Part No", "S-1", "P-1", "Desc-A", "RM-1", "J-1", "Mt-1"]))
results.append(check("hide Strut ID", pdf_text((set_hidden(mpt_id, ["strutId"]), mpt_id)[1]),
    ["Strut", "S-1"], ["Part No", "P-1", "Desc-A", "RM-1"]))
results.append(check("hide Part No.", pdf_text((set_hidden(mpt_id, ["partNo"]), mpt_id)[1]),
    ["Part No", "P-1"], ["Strut", "S-1", "Desc-A", "RM-1"]))
results.append(check("hide both", pdf_text((set_hidden(mpt_id, ["strutId", "partNo"]), mpt_id)[1]),
    ["Strut", "Part No", "S-1", "P-1"], ["Desc-A", "RM-1", "Mt-1"]))
# data must remain intact underneath
st, det = api("GET", f"/api/metro-inspections/{mpt_id}")
rows_json = json.dumps(json.loads(det["formState"])["rows"])
data_ok = "S-1" in rows_json and "P-1" in rows_json and "S-3" in rows_json
print(f"  {'✓' if data_ok else '✗'} row data preserved under hidden columns")
results.append(("data preserved", data_ok))
# restore
set_hidden(mpt_id, [])
results.append(check("restore brings all columns + data back", pdf_text(mpt_id), [],
    ["Strut", "Part No", "S-1", "P-1", "Desc-A", "RM-1"]))
# add row while columns hidden
set_hidden(mpt_id, ["strutId"])
st, cur = api("GET", f"/api/metro-inspections/{mpt_id}")
state = json.loads(cur["formState"])
state["rows"].append({"id": "m4", "strutId": "S-4", "partNo": "P-4", "description": "Desc-D",
                      "type": "Butt Weld", "moc": "MS", "joint": "J-4", "meter": "Mt-4",
                      "result": "Accepted", "remarks": "RM-4"})
cur["formState"] = state  # route expects an object
api("PUT", f"/api/metro-inspections/{mpt_id}", cur)
results.append(check("added row renders with columns hidden", pdf_text(mpt_id),
    ["S-4", "Strut"], ["P-4", "Desc-D", "RM-4"]))

# ─── DPT variants ───
dpt_id = make_report("METRO_DPT", "ATL/MTR-DPT/2026/RC1", DPT_ROWS)
print(f"DPT report {dpt_id}")
results.append(check("no hidden (full table)", pdf_text(dpt_id), [],
    ["Waler Level", "Strut ID", "Qty", "WL-1", "DS-1", "Q-1", "DDesc-A", "DRM-1"]))
results.append(check("hide Waler Level", pdf_text((set_hidden(dpt_id, ["walerLevel"]), dpt_id)[1]),
    ["Waler", "WL-1"], ["Strut ID", "Qty", "DS-1", "Q-1", "DDesc-A"]))
results.append(check("hide Strut ID", pdf_text((set_hidden(dpt_id, ["strutId"]), dpt_id)[1]),
    ["Strut", "DS-1"], ["Waler Level", "Qty", "WL-1", "Q-1"]))
results.append(check("hide Qty", pdf_text((set_hidden(dpt_id, ["qty"]), dpt_id)[1]),
    ["Qty", "Q-1"], ["Waler Level", "Strut ID", "WL-1", "DS-1", "DDesc-A"]))
results.append(check("hide all three", pdf_text((set_hidden(dpt_id, ["walerLevel", "strutId", "qty"]), dpt_id)[1]),
    ["Waler", "Strut", "Qty", "WL-1", "DS-1", "Q-1"], ["DDesc-A", "DRM-1"]))
set_hidden(dpt_id, [])
results.append(check("restore brings all columns + data back", pdf_text(dpt_id), [],
    ["Waler Level", "Strut ID", "Qty", "WL-1", "DS-1", "Q-1", "DDesc-A"]))

# ─── regression: existing report (no hiddenResultColumns) unchanged ───
st, lst = api("GET", "/api/metro-inspections")
old = next(r for r in lst["items"] if r["reportNumber"] == "ATL/MTR-MPT/2026/201")
txt = pdf_text(old["id"])
has_table = ("Strut" in txt and ("Part" in txt or "Description" in txt))
print(f"  {'✓' if has_table else '✗'} existing report 201 renders its results table normally")
results.append(("existing-201", has_table))

norm = [(r if isinstance(r, tuple) else ("<unnamed check>", r)) for r in results]
bad = [r for r in norm if not r[1]]
print(f"\n═══ {len(norm) - len(bad)}/{len(norm)} checks passed ═══")
for r in bad: print("  FAILED:", r[0])
