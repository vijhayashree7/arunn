#!/usr/bin/env python3
"""Verify the new free-text Location field across all four Metro types:
create (typed location, no plantId) -> round-trip -> PUT update -> PDF
download; plus legacy-report fallback (plantId-only rows keep showing the
plant name as Location)."""
import json
import subprocess
import urllib.error
import urllib.request

TOKEN = open("/tmp/metro-token.txt").read().strip()
BASE = "http://localhost:3000"
LONG_LOC = "Korattur Fabrication Yard — Inter Yard Section between Chennai Central and St. Thomas Mount, Plot 14/3, Gate 3 (temporary welding yard for Metro Phase 2 pre-assembly works)"


def req(url, data=None, method=None):
    r = urllib.request.Request(
        url,
        data=json.dumps(data).encode() if data is not None else None,
        headers={"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"},
        method=method or ("POST" if data is not None else "GET"),
    )
    with urllib.request.urlopen(r) as resp:
        return json.load(resp)


def download(url, out):
    subprocess.run(
        ["curl", "-s", "-H", f"Authorization: Bearer {TOKEN}", url, "-o", out],
        check=True,
    )


clients = req(f"{BASE}/api/clients")["items"]
cid = clients[0]["id"]
print(f"client: {clients[0]['name']} ({cid})")

TYPES = ["METRO_MPT", "METRO_DPT", "METRO_UT", "METRO_WPQT"]
made = {}
for i, t in enumerate(TYPES):
    num = f"ATL/MTR-{t.split('_')[1]}/2026/10{i+1}"
    try:
        created = req(f"{BASE}/api/metro-inspections", {
            "reportNumber": num, "clientId": cid, "reportType": t,
            "location": LONG_LOC, "inspectorName": "Abdul Rasak N",
            "inspectionDate": "2026-11-19",
        })
    except urllib.error.HTTPError as e:
        print(f"CREATE FAILED {t}: {e.read().decode()[:200]}")
        continue
    ok_create = created["location"] == LONG_LOC and created["plantId"] is None
    back = req(f"{BASE}/api/metro-inspections/{created['id']}")
    ok_rt = back["location"] == LONG_LOC
    # Edit flow: change the location via PUT
    new_loc = LONG_LOC + " — UPDATED"
    req(f"{BASE}/api/metro-inspections/{created['id']}", {"location": new_loc}, "PUT")
    back2 = req(f"{BASE}/api/metro-inspections/{created['id']}")
    ok_put = back2["location"] == new_loc
    made[t] = (created["id"], new_loc)
    print(f"{t}: create={ok_create} roundtrip={ok_rt} put_update={ok_put}")

# PDFs for the new reports
for t, (rid, loc) in made.items():
    out = f"/tmp/metro-loc-{t}.pdf"
    download(f"{BASE}/api/metro-inspections/{rid}/pdf", out)
    txt = subprocess.run(["pdftotext", out, "-"], capture_output=True, text=True).stdout
    label_ok = "Location" in txt
    value_ok = loc.split(" — UPDATED")[0][:60] in txt.replace("\n", " ")
    print(f"pdf {t}: {len(open(out,'rb').read())}B label={label_ok} value={value_ok}")

# Legacy report: plantId set, no location -> PDF must fall back to plant name
legacy = "cmwnekevm0001shomgsrunvr8"  # ATL/MTR-MPT/2026/001
out = "/tmp/metro-loc-legacy.pdf"
download(f"{BASE}/api/metro-inspections/{legacy}/pdf", out)
txt = subprocess.run(["pdftotext", out, "-"], capture_output=True, text=True).stdout
print("legacy MPT pdf: plant-name fallback =", "KANCHIPURAM FABRICATION YARD" in txt.replace("\n", " "))

# List view payload: location present, plant nullable-safe
items = req(f"{BASE}/api/metro-inspections?clientId={cid}")["items"]
new_row = next(x for x in items if x["reportNumber"].endswith("/101"))
print("list row:", json.dumps({"location": new_row["location"][:40], "plant": new_row["plant"]}))
