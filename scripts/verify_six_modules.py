#!/usr/bin/env python3
"""Post-pull verification: login, exercise all six modules
(Piping/Tank/Vessel via pipeline API, Metro, RLA, VBT), check VBT data,
and download PDFs."""
import json, urllib.request, http.cookiejar, subprocess

BASE = "http://localhost:3000"
cj = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
res = opener.open(urllib.request.Request(BASE + "/api/auth",
    data=json.dumps({"email": "admin@inspections.demo", "password": "admin123"}).encode(),
    headers={"Content-Type": "application/json"}, method="POST"))
body = json.loads(res.read())
print(f"login: {body.get('user', {}).get('role', body.get('role', 'ok'))}")
TOK = next(c.value for c in cj if c.name == "ira_session_v2")

def call(path, expect_json=True, timeout=300):
    req = urllib.request.Request(BASE + path, headers={"Authorization": "Bearer " + TOK})
    payload = opener.open(req, timeout=timeout).read()
    return json.loads(payload) if expect_json and payload else payload

# ── 1. Piping (Pipeline) module ──
pipe = call("/api/pipeline-inspections")["items"]
fam = {}
for r in pipe:
    fam.setdefault(r.get("reportType", "?"), 0)
    fam[r.get("reportType", "?")] += 1
vessel = sum(v for k, v in fam.items() if k.startswith("VESSEL"))
tank = sum(v for k, v in fam.items() if k.startswith("TANK"))
piping = sum(v for k, v in fam.items() if k.startswith("PIPELINE"))
print(f"1. Piping module: {piping} reports (types: {', '.join(sorted(k for k in fam if k.startswith('PIPELINE')))})")
print(f"   Vessel module: {vessel} reports ({', '.join(sorted(k for k in fam if k.startswith('VESSEL')))})")
print(f"   Tank module:   {tank} reports ({', '.join(sorted(k for k in fam if k.startswith('TANK')))})")

# ── 2. Metro module ──
metro = call("/api/metro-inspections")["items"]
print(f"2. Metro module: {len(metro)} reports")

# ── 3. RLA module ──
rla = call("/api/rla")["items"]
print(f"3. RLA module: {len(rla)} assessments")

# ── 4. VBT module (new) ──
vbt = call("/api/vbt")["items"]
print(f"4. VBT module (new): {len(vbt)} inspections")
if vbt:
    v0 = vbt[0]
    print(f"   latest: {v0.get('reportNumber')} status={v0.get('status')} "
          f"client={v0.get('clientName') or v0.get('client', {}).get('name') if isinstance(v0.get('client'), dict) else v0.get('client')}")

# ── 5. PDF downloads ──
pid = next((r["id"] for r in pipe if r.get("status") == "Approved"), pipe[0]["id"])
pdf = call(f"/api/pipeline-inspections/{pid}/pdf", expect_json=False)
info = subprocess.run(["pdfinfo", "-"], input=pdf, capture_output=True).stdout.decode()
pages = [l.split()[1] for l in info.splitlines() if l.startswith("Pages:")][0]
print(f"5. Pipeline PDF: {len(pdf)//1024} KB, {pages} pages")
pdfm = call(f"/api/metro-inspections/{metro[0]['id']}/pdf", expect_json=False)
print(f"   Metro PDF: {len(pdfm)//1024} KB")
pdfr = call(f"/api/rla/{rla[0]['id']}/pdf", expect_json=False)
print(f"   RLA PDF: {len(pdfr)//1024} KB")
try:
    pdfv = call(f"/api/vbt/{vbt[0]['id']}/pdf", expect_json=False)
    ok = pdfv[:4] == b"%PDF"
    print(f"   VBT PDF: {len(pdfv)//1024} KB, valid={ok}")
except Exception as e:
    print(f"   VBT PDF: FAILED — {e}")

# ── 6. VBT report create/edit path (read form state) ──
fs = call(f"/api/vbt/{vbt[0]['id']}")
print(f"6. VBT detail/form state: keys={sorted(fs.keys())[:8]}")
print("ALL MODULE CHECKS DONE")
