#!/usr/bin/env python3
"""Create verification test reports (VESSEL_UTM / TANK_UTM / PIPELINE_MPT)
with drawings, captions, photos and MPT rows; download their PDFs.

Creates data via the app's own API; records created IDs in /tmp/verify_ids.json
so a cleanup script can delete them afterwards.
"""
import json, http.cookiejar, urllib.request, os, struct, zlib, sqlite3, sys

BASE = "http://localhost:3000"
OUT = "/tmp/verify"
os.makedirs(OUT, exist_ok=True)

jar = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
op.open(urllib.request.Request(BASE + "/api/auth",
    data=json.dumps({"email": "admin@inspections.demo", "password": "admin123"}).encode(),
    headers={"Content-Type": "application/json"}, method="POST"))
TOK = next((c.value for c in jar if c.name == "ira_session_v2"), None)

def req(method, path, data=None, raw=False, ctype="application/json"):
    body = data if raw else (json.dumps(data).encode() if data is not None else None)
    r = urllib.request.Request(BASE + path, data=body, method=method,
        headers={"Authorization": f"Bearer {TOK}", "Content-Type": ctype})
    res = op.open(r, timeout=180)
    payload = res.read()
    return json.loads(payload) if not raw else payload

def make_png(path, w=1240, h=800, color=(70, 130, 180), label=b"DRAWING"):
    # simple deterministic PNG with a solid fill + border
    rows = b""
    for y in range(h):
        row = b"\x00"
        for x in range(w):
            border = x < 8 or x >= w - 8 or y < 8 or y >= h - 8
            c = (20, 20, 20) if border else color
            row += bytes(c)
        rows += row
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return path

png1 = make_png(f"{OUT}/drawing-a.png", color=(70, 130, 180))
png2 = make_png(f"{OUT}/drawing-b.png", w=800, h=1000, color=(180, 90, 60))

c = sqlite3.connect("/home/z/my-project/db/custom.db")
client = c.execute("SELECT id, name FROM Client LIMIT 1").fetchone()
plant = c.execute("SELECT id, name, clientId FROM Plant WHERE clientId=? LIMIT 1", (client[0],)).fetchone()
print("client:", client, "plant:", plant)

ids = {}
suffix = os.urandom(2).hex().upper()

# ─── 1. VESSEL_UTM report with 2 drawings + 1 inspection photo ───
r = req("POST", "/api/pipeline-inspections", {
    "reportNumber": f"VUTM-TEST-{suffix}",
    "clientId": client[0], "plantId": plant[0],
    "reportType": "VESSEL_UTM",
    "equipmentType": "VESSEL",
    "vesselOrientation": "HORIZONTAL",
    "inspectionDate": "2026-12-03T00:00:00.000Z",
    "inspectionDescription": "<p>UT thickness survey of vessel shell.</p>",
    "vutmDateOfExamination": "2026-12-03",
    "vutmTestingStandard": "ASME Section VIII Div. 1 / API 510",
    "vutmAcceptanceCriteria": "ASME Section VIII Div. 1, Appx. 12",
    "vutmUtProcedure": "ATUT-REV-3",
    "vutmEquipmentMake": "Olympus",
    "vutmEquipmentModel": "EPOCH 650",
    "vutmLwProbeRows": json.dumps([{"frequency": "5 Mhz", "probeSize": "10", "serialNo": "SN-001"}]),
    "vutmShellRows": json.dumps([
        {"moc": "Carbon Steel", "componentType": "Shell", "componentId": "", "size": "24", "schedule": "40",
         "c12": ["12.4", "12.2"], "c3": ["12.6"], "c6": ["12.1", "12.0"], "c9": ["12.3"]},
        {"moc": "Carbon Steel", "componentType": "Nozzle", "componentId": "N2", "size": "", "schedule": "",
         "c12": ["8.9"], "c3": ["9.0"], "c6": ["8.8"], "c9": ["9.1"]},
    ]),
})
ids["vutm"] = r["id"]
print("VUTM report:", r["id"], r.get("reportNumber"))

for png in (png1, png2):
    boundary = "----bond" + os.urandom(6).hex()
    body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{os.path.basename(png)}\"\r\n"
            f"Content-Type: image/png\r\n\r\n").encode() + open(png, "rb").read() + f"\r\n--{boundary}--\r\n".encode()
    resp = req("POST", f"/api/pipeline-inspections/{r['id']}/drawings", body, raw=True,
               ctype=f"multipart/form-data; boundary={boundary}")
    print("drawing upload:", json.loads(resp).get("linkId"))

# inspection photo
photo_png = make_png(f"{OUT}/photo.png", w=900, h=700, color=(60, 160, 90), label=b"PHOTO")
boundary = "----bond" + os.urandom(6).hex()
body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"site-photo.png\"\r\n"
        f"Content-Type: image/png\r\n\r\n").encode() + open(photo_png, "rb").read() + \
       (f"\r\n--{boundary}\r\nContent-Disposition: form-data; name=\"caption\"\r\n\r\nGauge reading at shell course\r\n"
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"category\"\r\n\r\nINSPECTION\r\n--{boundary}--\r\n").encode()
resp = req("POST", f"/api/pipeline-inspections/{r['id']}/photos", body, raw=True,
           ctype=f"multipart/form-data; boundary={boundary}")
print("photo upload:", resp[:80])

# ─── 2. TANK_UTM report: custom Component ID + 1 drawing w/ caption ───
r2 = req("POST", "/api/pipeline-inspections", {
    "reportNumber": f"TUTM-TEST-{suffix}",
    "clientId": client[0], "plantId": plant[0],
    "reportType": "TANK_UTM",
    "equipmentType": "TANK",
    "inspectionDate": "2026-12-03T00:00:00.000Z",
    "inspectionDescription": "<p>Tank shell course UT thickness survey.</p>",
    "tutmDateOfExamination": "2026-12-03",
    "tutmTestingStandard": "API 653",
    "tutmPlateRows": json.dumps([
        {"moc": "Carbon Steel", "componentType": "Course-1", "componentId": "P-7", "size": "30 m dia", "schedule": "",
         "c12": ["11.2", "11.0"], "c3": ["11.4"], "c6": ["10.9"], "c9": ["11.3"]},
        {"moc": "Carbon Steel", "componentType": "Nozzle", "componentId": "N1", "size": "", "schedule": "40",
         "c12": ["7.8"], "c3": ["7.9"], "c6": ["7.7"], "c9": ["8.0"]},
    ]),
})
ids["tutm"] = r2["id"]
print("TUTM report:", r2["id"])
resp = req("POST", f"/api/pipeline-inspections/{r2['id']}/drawings", open(png1, "rb").read(), raw=True,
           ctype="application/octet-stream") if False else None
# upload drawing via multipart
boundary = "----bond" + os.urandom(6).hex()
body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"tank-dwg.png\"\r\n"
        f"Content-Type: image/png\r\n\r\n").encode() + open(png1, "rb").read() + f"\r\n--{boundary}--\r\n".encode()
resp = req("POST", f"/api/pipeline-inspections/{r2['id']}/drawings", body, raw=True,
           ctype=f"multipart/form-data; boundary={boundary}")
link = json.loads(resp)
print("tank drawing link:", link.get("linkId"))
# set an explicit caption on the tank drawing
req("PATCH", f"/api/pipeline-inspections/{r2['id']}/drawings",
    {"linkId": link["linkId"], "caption": "Tank shell layout DWG-104"})
print("caption set")

# ─── 3. PIPELINE_MPT report with custom columns + rows ───
r3 = req("POST", "/api/pipeline-inspections", {
    "reportNumber": f"PMPT-TEST-{suffix}",
    "clientId": client[0], "plantId": plant[0],
    "reportType": "PIPELINE_MPT",
    "equipmentType": "PIPING",
    "inspectionDate": "2026-12-03T00:00:00.000Z",
    "inspectionDescription": "<p>MPT of pipeline welds.</p>",
    "mptDateOfExamination": "2026-12-03",
    "mptTestingStandard": "ASME Sec V Art 7",
    "mptCustomColumns": json.dumps([{"id": "colA", "name": "Coating", "unit": ""}, {"id": "colB", "name": "Yoke", "unit": "A"}]),
})
ids["pmpt"] = r3["id"]
print("PMPT report:", r3["id"])
# create two observations via the dpt-observations API
for i, (desc, result) in enumerate([("Weld joint W-1", "Accepted"), ("Weld joint W-2 with a very long description to exercise text wrapping inside the description cell", "Reject")]):
    obs = req("POST", f"/api/pipeline-inspections/{r3['id']}/dpt-observations", {
        "description": desc, "weldType": "Butt Weld", "noOfJoints": str(i + 2),
        "indicationSize": "2 mm", "result": result,
        "remarks": "No relevant indication" if result == "Accepted" else "Surface crack indication found",
        "customColumnValues": json.dumps({"colA": "3LPE", "colB": "5"}),
        "serialNo": i + 1,
    })
    print("obs:", obs.get("id"))

with open("/tmp/verify_ids.json", "w") as f:
    json.dump(ids, f)
print("IDS:", ids)
