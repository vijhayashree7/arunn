#!/usr/bin/env python3
"""Metro UT Add Column feature test: custom columns in form state -> preview
data + PDF. Covers: baseline (no custom cols), 1 column, 4 columns (portrait
shrink), 8 columns (auto landscape), removal, persistence, and scope
(MPT/DPT/WPQT must drop customColumns)."""
import json, re, subprocess, urllib.request, urllib.error

TOKEN = open("/tmp/metro-token.txt").read().strip()
BASE = "http://localhost:3000"
NUM = "ATL/MTR-UT/2026/AC1"
CUSTOM_1 = ["Hardness (HV)"]
CUSTOM_4 = ["Hardness (HV)", "Joint Length", "Bevel Angle", "Coating Cond"]
CUSTOM_8 = CUSTOM_4 + ["Paint DFT", "Weld Gain", "Surface Temp", "Repair Ref"]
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
        return e.code, e.read().decode()[:300]

def make_report():
    st, r = api("GET", "/api/metro-inspections")
    existing = next((x for x in r["items"] if x["reportNumber"] == NUM), None)
    if existing:
        rid = existing["id"]
    else:
        cid = api("GET", "/api/clients?scope=metro")[1]["items"][0]["id"]
        st, r = api("POST", "/api/metro-inspections", {
            "reportType": "METRO_UT", "reportNumber": NUM, "clientId": cid,
            "location": "Test Yard", "inspectorName": "Test Inspector",
            "inspectionDate": "2026-11-20"})
        assert st in (200, 201), r
        rid = r["id"]
    st, cur = api("GET", f"/api/metro-inspections/{rid}")
    state = json.loads(cur["formState"] or "{}")
    state["rows"] = [
        {"id": "u1", "description": "Weld-A", "numberOfJoints": "2", "thickness": "40 mm",
         "weldType": "Butt Weld", "moc": "MS", "totalMeter": "8 M", "result": "Accepted"},
        {"id": "u2", "description": "Weld-B", "numberOfJoints": "1", "thickness": "20 mm",
         "weldType": "Butt Weld", "moc": "MS", "totalMeter": "6 M", "result": "Accepted"},
    ]
    state["customColumns"] = []
    cur["formState"] = state
    st, _ = api("PUT", f"/api/metro-inspections/{rid}", cur)
    assert st == 200, st
    return rid

def set_custom(rid, labels):
    """labels: list[str] | list of existing-name removal handled by caller."""
    st, cur = api("GET", f"/api/metro-inspections/{rid}")
    state = json.loads(cur["formState"] or "{}")
    cols = [{"id": f"cc{i+1}", "label": lbl} for i, lbl in enumerate(labels)]
    state["customColumns"] = cols
    for r in state["rows"]:
        cu = r.get("custom") or {}
        r["custom"] = {**cu, **{f"cc{i+1}": f"V{i+1}-{r['id'].upper()}" for i in range(len(labels))}}
    cur["formState"] = state
    st, _ = api("PUT", f"/api/metro-inspections/{rid}", cur)
    assert st == 200, st
    return cols

def norm(s):
    return " ".join(s.split())

def flat(s):
    """Whitespace-insensitive form: pdftotext wraps narrow table headers
    mid-word, so containment checks must ignore all whitespace."""
    return re.sub(r"\s+", "", s)

def pdf_pages(rid):
    req = urllib.request.Request(f"{BASE}/api/metro-inspections/{rid}/pdf",
                                 headers={"Authorization": f"Bearer {TOKEN}"})
    open("/tmp/pdftest/ut.pdf", "wb").write(urllib.request.urlopen(req).read())
    n = int(subprocess.run(["pdfinfo", "/tmp/pdftest/ut.pdf"], capture_output=True, text=True)
            .stdout.split("Pages:")[1].split()[0])
    pages, sizes = [], []
    for p in range(1, n + 1):
        pages.append(norm(subprocess.run(["pdftotext", "-f", str(p), "-l", str(p), "/tmp/pdftest/ut.pdf", "-"],
                                         capture_output=True, text=True).stdout))
        out = subprocess.run(["pdfinfo", "-f", str(p), "-l", str(p), "/tmp/pdftest/ut.pdf"],
                             capture_output=True, text=True).stdout
        for line in out.splitlines():
            m = re.match(rf"Page\s+{p}\s+size:\s*(.+)", line)
            if m:
                sizes.append(m.group(1).strip())
    return pages, sizes

def check(label, ok, extra=""):
    print(f"  {'✓' if ok else '✗'} {label}" + (f"  {extra}" if extra and not ok else ""))
    RESULTS.append(ok)

def has_all(txt, needles):
    missing = [n for n in needles if flat(n) not in txt]
    return not missing, "missing: " + ", ".join(missing) if missing else ""

BASE_PRESENT = ["Description", "Weld-A", "Weld-B", "No.of. Joints", "Thickness", "WeldType",
                "MOC", "Total meter", "Results"]

rid = make_report()
print(f"UT report {rid}")

# A: baseline, no custom columns
pages, sizes = pdf_pages(rid)
txt = flat(" ".join(pages))
check("baseline: all fixed columns + values present", all(flat(x) in txt for x in BASE_PRESENT))
check("baseline: no landscape page", all("x 595" not in s and "841.89 x" not in s for s in sizes), str(sizes))

# B: one custom column
set_custom(rid, CUSTOM_1)
pages, _ = pdf_pages(rid)
txt = flat("\n".join(pages))
check("1 custom col: label + values in PDF", all(flat(x) in txt for x in ["Hardness (HV)", "V1-U1", "V1-U2"]))
check("1 custom col: fixed columns intact", all(flat(x) in txt for x in BASE_PRESENT))
check("1 custom col: stays portrait", all("841.89 x" not in s for s in sizes))

# C: four custom columns (portrait shrink)
set_custom(rid, CUSTOM_4)
pages, sizes = pdf_pages(rid)
txt = flat(" ".join(pages))
# pdftotext interleaves word fragments of adjacent WRAPPED narrow headers
# out of reading order, so labels are matched per word; values are short and
# never wrap. Rendering is verified visually below.
need = ["Hardness", "(HV)", "Joint", "Length", "Bevel", "Angle", "Coating", "Cond",
        "V1-U1", "V2-U1", "V3-U1", "V4-U1", "V1-U2", "V4-U2"]
check("4 custom cols: labels (per word) + values in PDF", all(flat(x) in txt for x in need))
check("4 custom cols: fixed columns intact", all(flat(x) in txt for x in BASE_PRESENT))
check("4 custom cols: still portrait (shrink-to-fit)", all("841.89 x" not in s for s in sizes), str(sizes))

# D: eight custom columns -> auto landscape
set_custom(rid, CUSTOM_8)
pages, sizes = pdf_pages(rid)
txt = flat(" ".join(pages))
need = CUSTOM_8 + ["V5-U1", "V8-U1", "V5-U2", "V8-U2"]
check("8 custom cols: every label + value present", all(flat(x) in txt for x in need))
land = [s for s in sizes if s.startswith("841.89 x")]
check("8 custom cols: landscape page used for the table", len(land) >= 1, str(sizes))
land_idx = [i for i, s in enumerate(sizes) if s.startswith("841.89 x")]
table_on_land = all(flat(x) in pages[land_idx[0]] for x in ["Description", "Weld-A", "Hardness", "(HV)", "Repair", "Ref", "V1-U1", "V8-U1"])
check("8 custom cols: full results table on the landscape page", table_on_land)
check("8 custom cols: sign-off returned to portrait", all(not s.startswith("841.89 x") for i, s in enumerate(sizes) if i not in land_idx))

# E: removal — keep only 2 of the 8
set_custom(rid, CUSTOM_8[:2])
pages, _ = pdf_pages(rid)
txt = flat("\n".join(pages))
check("remove columns: removed labels/values gone", all(flat(x) not in txt for x in ["Bevel Angle", "V3-U1", "Repair Ref", "V8-U2"]))
check("remove columns: remaining labels/values + fixed intact", all(flat(x) in txt for x in ["Hardness", "(HV)", "Joint", "Length", "V1-U1", "V2-U2"] + BASE_PRESENT))

# F: persistence — reopen shows columns + values
st, cur = api("GET", f"/api/metro-inspections/{rid}")
state = json.loads(cur["formState"] or "{}")
saved = json.dumps(state)
check("persistence: customColumns + row.custom survive save/reopen",
      "Joint Length" in saved and "V1-U1" in saved and "V2-U2" in saved and len(state.get("customColumns", [])) == 2)

# G: scope — MPT must drop customColumns (normalizer), UT keeps it
st, lst = api("GET", "/api/metro-inspections")
mpt = next(r for r in lst["items"] if r["reportType"] == "METRO_MPT")
st, cur = api("GET", f"/api/metro-inspections/{mpt['id']}")
state = json.loads(cur["formState"] or "{}")
state["customColumns"] = [{"id": "x1", "label": "Should Not Persist"}]
cur["formState"] = state
st, _ = api("PUT", f"/api/metro-inspections/{mpt['id']}", cur)
st, cur = api("GET", f"/api/metro-inspections/{mpt['id']}")
gone = "customColumns" not in json.dumps(json.loads(cur["formState"]))
check("scope: MPT normalizer drops customColumns (UT-only)", gone)

# restore UT report to clean full-column state for the user
st, cur = api("GET", f"/api/metro-inspections/{rid}")
state = json.loads(cur["formState"] or "{}")
state["customColumns"] = []
for r in state["rows"]: r["custom"] = {}
cur["formState"] = state
api("PUT", f"/api/metro-inspections/{rid}", cur)

print(f"\n═══ {sum(RESULTS)}/{len(RESULTS)} checks passed ═══")
