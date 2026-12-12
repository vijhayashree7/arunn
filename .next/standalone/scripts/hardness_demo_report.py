#!/usr/bin/env python3
"""Build a clearly-marked UTFIX hardness demo report with instrument data,
readings, personnel, 8 method photos and 3 calibration certificates, then
export the PDF to download/ for layout verification."""
import json, urllib.request, urllib.error, http.cookiejar, io, sys

BASE = "http://localhost:3000"
cj = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
r = opener.open(urllib.request.Request(BASE + "/api/auth",
    data=json.dumps({"email": "admin@inspections.demo", "password": "admin123"}).encode(),
    headers={"Content-Type": "application/json"}, method="POST")); r.read()
tok = next(c.value for c in cj if c.name == "ira_session_v2")
H = {"Authorization": "Bearer " + tok}

def call(method, path, data=None, raw=False):
    body = None; hdrs = dict(H)
    if data is not None:
        if isinstance(data, dict): body = json.dumps(data).encode(); hdrs["Content-Type"] = "application/json"
        else: body = data
    req = urllib.request.Request(BASE + path, data=body, headers=hdrs, method=method)
    try:
        r = opener.open(req, timeout=180)
        return r.read() if raw else json.loads(r.read())
    except urllib.error.HTTPError as e:
        print("ERR", method, path, e.code, e.read().decode(errors="replace")[:300]); sys.exit(1)

# ── requirement-4 evidence: metro clients vs standard clients ──
clients = call("GET", "/api/clients")["items"]
metro = [c["name"] for c in clients if c.get("metro")]
standard = [c["name"] for c in clients if not c.get("metro")]
print(f"clients total={len(clients)}  metro={len(metro)}  standard={len(standard)}")
print("metro clients (must NOT appear in hardness):", metro[:8])
client = next(c for c in clients if not c.get("metro") and c.get("plants"))
plant = client["plants"][0]
print("demo report client:", client["name"], "/", plant["name"])

# ── create the report ──
rep = call("POST", "/api/hardness", {
    "reportNumber": "UTFIX/DEMO-HARDNESS-1", "clientId": client["id"],
    "plantId": plant["id"], "location": plant.get("location") or "Demo Yard",
    "inspectionDate": "2026-12-10", "inspectorName": "Demo Inspector (UTFIX)",
})
rid = rep["id"]
form = {
    "items": [
        {"id": "it1", "itemTagNo": "UTFIX-VESSEL-01", "itemDescription": "Pressure vessel shell — demo", "itemMoc": "SA 516 Gr.70"},
        {"id": "it2", "itemTagNo": "UTFIX-PIPE-02", "itemDescription": "CS pipe line 6\" — demo", "itemMoc": "A 106 Gr.B"},
    ],
    "instrument": {"makeModel": "TH-170 Portable Hardness Tester (Wilson)", "slNo": "TH170-2026-4481", "type": "Leeb (Rebound)", "typeCustom": ""},
    "summary": {"moc": "SA 516 Gr.70 / A 106 Gr.B", "acceptanceCriteria": "Min. hardness per ASME", "acceptanceValue": "140"},
    "resultGroups": [
        {"id": "g1", "slNo": "1", "description": "Shell circumferential", "jointNo": "J-01", "readings": [
            {"id": "r1", "values": {"pm1": "152", "haz1": "148", "weld": "161", "haz2": "150", "pm2": "154"}, "result": "Accepted"},
            {"id": "r2", "values": {"pm1": "150", "haz1": "151", "weld": "158", "haz2": "149", "pm2": "153"}, "result": "Accepted"},
        ]},
        {"id": "g2", "slNo": "2", "description": "Pipe weld circumferential", "jointNo": "J-02", "readings": [
            {"id": "r3", "values": {"pm1": "143", "haz1": "146", "weld": "155", "haz2": "147", "pm2": "144"}, "result": "Accepted"},
        ]},
    ],
    "purpose": "The purpose of this demonstration report is to verify the corrected Instrument Used table, the intelligent photograph placement across pages and the calibration certificate layout. All values are UTFIX demo data.",
    "calibration": {"calibrationStandard": "ASTM E10 / ISO 6508", "calibration": "Calibrated reference block 2026-03", "acceptanceCriteria": "Within ±1.0 HRC of certified value"},
    "personnel": [
        {"id": "p1", "name": "Demo Inspector", "position": "NDT Level II", "qualification": "ASNT SNT-TC-1A"},
        {"id": "p2", "name": "Second Examiner", "position": "NDT Level II", "qualification": "ASNT SNT-TC-1A"},
    ],
}
call("PUT", f"/api/hardness/{rid}", {"formState": form})

# ── photos: 8 method + 3 certificates ──
def upload(path, category, caption):
    boundary = "----utfixboundary1234"
    with open(path, "rb") as f: filebytes = f.read()
    body = io.BytesIO()
    def part(name, value):
        body.write(f"--{boundary}\r\nContent-Disposition: form-data; name=\"{name}\"\r\n\r\n{value}\r\n".encode())
    part("category", category); part("caption", caption)
    body.write(f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{path.split('/')[-1]}\"\r\nContent-Type: image/jpeg\r\n\r\n".encode())
    body.write(filebytes); body.write(f"\r\n--{boundary}--\r\n".encode())
    req = urllib.request.Request(BASE + f"/api/hardness/{rid}/photos", data=body.getvalue(),
        headers={**H, "Content-Type": f"multipart/form-data; boundary={boundary}"}, method="POST")
    opener.open(req, timeout=120).read()

for i in range(1, 9):
    upload(f"/tmp/hardness-assets/method_{i}.jpg", "METHOD", f"Demo method view {i}")
for i in range(1, 4):
    upload(f"/tmp/hardness-assets/cert_{i}.jpg", "CERTIFICATE", f"Tester calibration certificate {i}")
print("photos uploaded")

# ── PDF to download/ ──
pdf = call("GET", f"/api/hardness/{rid}/pdf", raw=True)
open("/home/z/my-project/download/UTFIX-DEMO-HARDNESS-1.pdf", "wb").write(pdf)
print(f"PDF generated: {len(pdf)} bytes  pages:")
import subprocess; subprocess.run(["pdfinfo", "/home/z/my-project/download/UTFIX-DEMO-HARDNESS-1.pdf"], capture_output=True, text=True)
print("report id:", rid)
