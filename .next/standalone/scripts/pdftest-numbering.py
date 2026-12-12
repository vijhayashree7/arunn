#!/usr/bin/env python3
"""Heading-numbering verification across ALL report families.

Creates minimal sample reports for families with no data, fills one with
legit inspection content, generates every family's PDF, and scans EVERY
page for raw code fragments / dev-note text. Legit content only — no
development notes are ever inserted.
"""
import json, subprocess, urllib.request, os, sys

TOKEN = open("/tmp/metro-token.txt").read().strip()
BASE = "http://localhost:3000"
OUT = "/tmp/pdftest"
os.makedirs(OUT, exist_ok=True)

CLIENT = "cmvw1lelc0006q29l6khqrugw"   # Advanced Inspection Services
PLANT = "cmvw1leld0008q29londobokh"    # Mumbai Plant (belongs to client)

LEGIT_DESC = ("Visual and dye penetrant examination of the selected weld joints "
              "was carried out during the day shift under normal ambient conditions.")
LEGIT_RESULTS = ("All examined joints were free from relevant indications; two "
                 "surface porosity spots on joint W-4 were ground out and re-checked.")
LEGIT_CONCLUSION = ("The examined welds are accepted as per the applicable "
                    "acceptance standard.")

NEW_REPORTS = [
    ("NUM-TEST-PMPT", "PIPELINE_MPT"),
    ("NUM-TEST-PWS", "PIPELINE_WELD_SCAN"),
    ("NUM-TEST-VDPT", "VESSEL_DPT"),
    ("NUM-TEST-VMPT", "VESSEL_MPT"),
    ("NUM-TEST-VWS", "VESSEL_WELD_SCAN"),
    ("NUM-TEST-TDPT", "TANK_DPT"),
    ("NUM-TEST-TMPT", "TANK_MPT"),
    ("NUM-TEST-TWS", "TANK_WELD_SCAN"),
]

def api(method, path, data=None):
    req = urllib.request.Request(BASE + path,
        data=json.dumps(data).encode() if data is not None else None,
        headers={"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"},
        method=method)
    try:
        with urllib.request.urlopen(req) as r:
            body = r.read()
            return r.status, json.loads(body) if body else None
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:200]

# ── 1. create missing-family reports (idempotent) ──
ids = {}
for num, rtype in NEW_REPORTS:
    st, body = api("POST", "/api/pipeline-inspections",
                   {"reportNumber": num, "clientId": CLIENT, "plantId": PLANT,
                    "reportType": rtype, "testDate": "2026-11-20"})
    if st in (200, 201) and isinstance(body, dict):
        ids[rtype] = body["id"]
        print(f"created {rtype} -> {body['id']}")
    elif st == 409:
        # exists — look it up
        st2, lst = api("GET", "/api/pipeline-inspections")
        if st2 == 200 and isinstance(lst, dict):
            items = lst.get("items", [])
        else:
            items = lst if isinstance(lst, list) else []
        rid = next((i["id"] for i in items if i.get("reportNumber") == num), None)
        ids[rtype] = rid
        print(f"exists  {rtype} -> {rid}")
    else:
        print(f"FAILED  {rtype}: {st} {body}")
        sys.exit(1)

# ── 2. fill the new PIPELINE_MPT with legit content (numbered-subsection path) ──
mpt_id = ids["PIPELINE_MPT"]
st, cur = api("GET", f"/api/pipeline-inspections/{mpt_id}")
assert st == 200, cur
cur["inspectionDescription"] = LEGIT_DESC
cur["results"] = LEGIT_RESULTS
cur["conclusion"] = LEGIT_CONCLUSION
st, _ = api("PUT", f"/api/pipeline-inspections/{mpt_id}", cur)
print("fill PIPELINE_MPT:", st)

# also add legit content to the cleaned-up DPT report 123 so its
# Inspection Description / Results sections render again with real content
st, cur = api("GET", "/api/pipeline-inspections/cmwoixydo0001t3va5xgkjoif")
assert st == 200, cur
if not (cur.get("inspectionDescription") or "").strip():
    cur["inspectionDescription"] = LEGIT_DESC
if not ((cur.get("results") or "").strip() if isinstance(cur.get("results"), str) else True):
    cur["results"] = LEGIT_RESULTS
st, _ = api("PUT", "/api/pipeline-inspections/cmwoixydo0001t3va5xgkjoif", cur)
print("fill PIPELINE_DPT 123:", st)

# ── 3. existing reports to test ──
EXISTING = {
    "PIPELINE_DPT": "cmwoixydo0001t3va5xgkjoif",
    "PIPELINE_THICKNESS": "cmwncywd9001xshv4mvldlnmw",
    "TANK_UTM": "cmwnd1whc0025shv4zv4nl3sh",
    "VESSEL_UTM": "cmwn5rycy0007q9im577b7vpe",
}
METRO = {
    "METRO_MPT": "cmwnekevm0001shomgsrunvr8",
    "METRO_DPT": "cmwnekewt0005shomneuo55k4",
    "METRO_UT": "cmwnekexu0009shomi28i5n4o",
    "METRO_WPQT": "cmwnekeyu000dshomq2e3gmqg",
}

# ── 4. generate + scan every PDF, page by page ──
FORBIDDEN = ["Branch.sub(", "src/lib", "src/components", "The code changes",
             "TODO", "localhost:3000", "node_modules", "npm run", "tsc ",
             "eslint", "api-client", "makeTocBranch", "doc.text("]
results = []
all_pdfs = dict(ids)
all_pdfs.update({k: v for k, v in EXISTING.items()})
all_pdfs.update(METRO)

for rtype, rid in sorted(all_pdfs.items()):
    if not rid:
        print(f"SKIP {rtype}: no id")
        continue
    url = (f"{BASE}/api/metro-inspections/{rid}/pdf" if rtype.startswith("METRO")
           else f"{BASE}/api/pipeline-inspections/{rid}/pdf")
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {TOKEN}"})
    try:
        with urllib.request.urlopen(req) as r:
            pdf = r.read()
    except urllib.error.HTTPError as e:
        print(f"PDF FAILED {rtype}: {e.code} {e.read()[:150]}")
        results.append((rtype, "GEN-FAIL", []))
        continue
    path = f"{OUT}/{rtype}.pdf"
    open(path, "wb").write(pdf)
    npages = int(subprocess.run(["pdfinfo", path], capture_output=True, text=True)
                 .stdout.split("Pages:")[1].split()[0])
    hits = []
    for pg in range(1, npages + 1):
        txt = subprocess.run(["pdftotext", "-f", str(pg), "-l", str(pg), path, "-"],
                             capture_output=True, text=True).stdout
        for frag in FORBIDDEN:
            if frag.lower() in txt.lower():
                hits.append((pg, frag))
    verdict = "CLEAN" if not hits else f"HITS {hits}"
    print(f"{rtype}: {npages}p, {len(pdf)}B -> {verdict}")
    results.append((rtype, f"{npages}p", hits))

print("\n═══ summary ═══")
bad = [r for r in results if r[2]]
print("families tested:", len(results), "| with violations:", len(bad))
for rtype, pages, hits in bad:
    print("  ✗", rtype, pages, hits)
if not bad:
    print("  all families free of code fragments and dev notes ✓")
