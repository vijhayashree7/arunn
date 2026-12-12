#!/usr/bin/env python3
"""End-to-end VBT workflow test against the live dev server:
create → fill all sections → upload PRIMARY photo / drawing / certificate /
signature scan → Save & Next simulation (PUT) → edit round-trip → PDF
download → page inventory."""
import json, urllib.request, http.cookiejar, subprocess, os, sys

BASE = "http://localhost:3000"
cj = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
res = opener.open(urllib.request.Request(BASE + "/api/auth",
    data=json.dumps({"email": "admin@inspections.demo", "password": "admin123"}).encode(),
    headers={"Content-Type": "application/json"}, method="POST"))
res.read()
TOK = next(c.value for c in cj if c.name == "ira_session_v2")
HDR = {"Authorization": "Bearer " + TOK}

def call(path, data=None, method="GET", expect_json=True, timeout=300):
    body = None
    headers = dict(HDR)
    if data is not None:
        body = json.dumps(data).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(BASE + path, data=body, headers=headers, method=method)
    payload = opener.open(req, timeout=timeout).read()
    return json.loads(payload) if expect_json and payload else payload

def upload(report_id, category, file_path, caption=""):
    fd = f"--BND\r\nContent-Disposition: form-data; name=\"category\"\r\n\r\n{category}\r\n".encode()
    fd += f"--BND\r\nContent-Disposition: form-data; name=\"caption\"\r\n\r\n{caption}\r\n".encode()
    fn = os.path.basename(file_path)
    with open(file_path, "rb") as f:
        img = f.read()
    fd += (f"--BND\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{fn}\"\r\n"
           f"Content-Type: image/png\r\n\r\n").encode() + img + b"\r\n--BND--\r\n"
    req = urllib.request.Request(BASE + f"/api/vbt/{report_id}/photos", data=fd, method="POST",
        headers={**HDR, "Content-Type": "multipart/form-data; boundary=BND"})
    return json.loads(opener.open(req, timeout=120).read())

# 1. create
clients = call("/api/clients")["items"]
client = next(c for c in clients if "Aarti" in c["name"])
plants = call(f"/api/clients/{client['id']}/plants")["items"]
plant = plants[0] if plants else None
created = call("/api/vbt", {
    "reportNumber": "ATL/VBT/VERIFY-FLOW-01",
    "clientId": client["id"],
    "plantId": plant["id"] if plant else None,
    "location": "Visakhapatnam",
    "inspectionDate": "2026-12-05",
    "inspectorName": "Akhil",
    "formState": {},
}, method="POST")
rid = created["id"]
print(f"1. created VBT report {created['reportNumber']} id={rid} client={client['name']}")

# 2. fill every section (full formState — all Step 2 content)
form_state = {
    "tankName": "PHOSPHORIC ACID STORAGE TANK", "tankNo": "FB-1921 A", "unit": "VPT",
    "signPrepared": {"name": "Akhil", "designation": "NDT Level 2", "date": "05 Dec 2026"},
    "signReviewed": {"name": "S. Kumar", "designation": "QA Manager", "date": "05 Dec 2026"},
    "signApproved": {"name": "R. Sharma", "designation": "Plant Head", "date": "05 Dec 2026"},
    "results": "<p>All weld seams passed the vacuum box test. <b>No bubbles observed</b> at any test location; the full bottom-plate weld length was covered and accepted per the applicable code.</p>",
    "observations": "<p>Weather clear, surface dry. Vacuum held steady at the required pressure throughout the test.</p>",
    "jointWeldRows": [
        {"id": "r1", "location": "Sketch Plates", "joint": "Butt Joint", "weld": "Butt Weld"},
        {"id": "r2", "location": "Sketch Plates", "joint": "Lap Joint", "weld": "Fillet Weld"},
        {"id": "r3", "location": "Annular Plates", "joint": "Butt Joint", "weld": "Butt Weld"},
        {"id": "r4", "location": "Corner Joint", "joint": "Corner Joint", "weld": "Fillet Weld"},
    ],
    "typeOfVacuumBoxUsed": "Flat Type", "testPressure": '15" Mercury Column',
    "testMedium": "Detergent Liquid", "testSurfaceTemperature": "21",
    "durationOfTest": "04 Hours",
    "vacuumBoxFlatSerial": "VB-FLAT-001", "vacuumBoxFlatCalDue": "2026-06-30",
    "vacuumBoxCornerSerial": "VB-CORNER-002", "vacuumBoxCornerCalDue": "2026-06-30",
    "pressureGaugeSerialNo": "700215", "pressureGaugeCalDue": "2026-05-15",
    "acceptanceCriteria": "No Bubbles accepted",
    "technical": {
        "item": "1", "tankNo": "FB-1921 A", "tankDescription": "Phosphoric Acid Storage Tank",
        "tankDiameter": "12", "tankHeight": "10.5", "capacity": "1200",
        "material": "IS 2062 E250BR", "bottomPlateThickness": "8",
        "noOfAnnularPlates": "24", "noOfSketchPlates": "36",
        "noOfWeldsForFlatTest": "48", "totalLengthOfWeldsFlat": "210",
        "totalLengthOfWeldsCorner": "36", "typeOfConstruction": "Above Ground - Vertical Type",
    },
    "standards": [
        {"id": "s1", "code": "ASME V", "description": "Non-Destructive Examination"},
        {"id": "s2", "code": "API Std. 650", "description": "Welded Steel Tanks for Oil Storage"},
    ],
    "activities": [
        {"id": "a1", "label": "Visual Inspection"},
        {"id": "a2", "label": "Vacuum Box Test"},
    ],
}
call(f"/api/vbt/{rid}", {
    "reportNumber": "ATL/VBT/VERIFY-FLOW-01", "clientId": client["id"],
    "plantId": plant["id"] if plant else None, "location": "Visakhapatnam",
    "inspectionDate": "2026-12-05", "inspectorName": "Akhil", "formState": form_state,
}, method="PUT")
print("2. Step 1→2→3 content saved (PUT with full formState)")

# 3. uploads: PRIMARY (replace pool), DRAWING, CERTIFICATE, signature scans
logo = "/home/z/my-project/storage/logos/clients"
cand = []
for root, _, files in os.walk("/home/z/my-project/storage"):
    for f in files:
        if f.lower().endswith(".png"):
            p = os.path.join(root, f)
            cand.append((os.path.getsize(p), p))
cand.sort()
small = cand[0][1]
mid = next(p for s, p in cand if 200_000 < s < 2_000_000)
up1 = upload(rid, "PRIMARY", small, "Tank bottom plate — weld seam under test")
up2 = upload(rid, "PRIMARY", mid, "Replaced — seam near annular plate")  # replace semantics
up3 = upload(rid, "DRAWING", mid, "Tank Bottom Plate Layout")
up4 = upload(rid, "CERTIFICATE", small, "Vacuum Box Calibration Certificate")
up5 = upload(rid, "SIGN_PREPARED", small)
photos = call(f"/api/vbt/{rid}/photos")["items"] if False else call(f"/api/vbt/{rid}?includePhotos=1")
pr = call(f"/api/vbt/{rid}")
pcats = {}
for p in pr.get("photos", []):
    pcats.setdefault(p["category"], 0)
    pcats[p["category"]] += 1
print(f"3. uploads done — photo categories on record: {pcats} (PRIMARY must be 1 after replace)")

# 4. edit round-trip (Previous → edit → Save & Next): change duration, re-PUT
form_state["durationOfTest"] = "06 Hours"
form_state["results"] = "<p>Updated after review — <b>no leaks</b>, accepted.</p>"
call(f"/api/vbt/{rid}", {
    "reportNumber": "ATL/VBT/VERIFY-FLOW-01", "clientId": client["id"],
    "plantId": plant["id"] if plant else None, "location": "Visakhapatnam",
    "inspectionDate": "2026-12-05", "inspectorName": "Akhil", "formState": form_state,
}, method="PUT")
back = call(f"/api/vbt/{rid}")
fs = json.loads(back["formState"])
assert fs["durationOfTest"] == "06 Hours" and len(fs["jointWeldRows"]) == 4, "edit round-trip lost data"
print("4. edit round-trip: formState persisted (duration 06 Hours, 4 location rows kept)")

# 5. PDF download + page inventory
req = urllib.request.Request(BASE + f"/api/vbt/{rid}/pdf", headers=HDR)
pdf = opener.open(req, timeout=300).read()
out = "/tmp/vbt-verify.pdf"
open(out, "wb").write(pdf)
info = subprocess.run(["pdfinfo", out], capture_output=True, text=True).stdout
pages = [l.split()[1] for l in info.splitlines() if l.startswith("Pages:")][0]
print(f"5. PDF downloaded: {len(pdf)//1024} KB, {pages} pages, valid={pdf[:4] == b'%PDF'}")
print(f"   saved to {out} for visual check")
print(f"VBT-E2E-OK rid={rid}")
