"""Seed two UT (GOV) demo reports (Vessel UT / Piping UT) with the reference
sample values + the reference documents' own images, then generate their PDFs."""
import json, urllib.request, uuid, mimetypes, os, http.cookiejar

BASE = "http://localhost:3000"
cj = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))

def api(path, data=None, method=None, raw=False, headers=None):
    h = {"Content-Type": "application/json"}
    if headers: h.update(headers)
    req = urllib.request.Request(BASE + path,
        data=json.dumps(data).encode() if data is not None and not raw else data,
        headers=h, method=method or ("POST" if data is not None else "GET"))
    r = opener.open(req, timeout=120)
    body = r.read()
    return body if raw else json.loads(body)

api("/api/auth", {"email": "admin@inspections.demo", "password": "admin123"}, "POST")
TOKEN = next(c.value for c in cj if c.name == "ira_session_v2")
AUTH = {"Authorization": "Bearer " + TOKEN}

def upload(report_id, category, file_path, caption=None):
    boundary = uuid.uuid4().hex
    fn = os.path.basename(file_path)
    mime = mimetypes.guess_type(fn)[0] or "image/png"
    parts = []
    def field(name, value):
        parts.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"{name}\"\r\n\r\n{value}\r\n".encode())
    field("category", category)
    if caption: field("caption", caption)
    parts.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{fn}\"\r\nContent-Type: {mime}\r\n\r\n".encode())
    parts.append(open(file_path, "rb").read())
    parts.append(f"\r\n--{boundary}--\r\n".encode())
    body = b"".join(parts)
    req = urllib.request.Request(
        BASE + f"/api/ut-gov/{report_id}/photos", data=body, method="POST",
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}", **AUTH})
    r = opener.open(req, timeout=120)
    return json.loads(r.read())

def put_state(report_id, state):
    api(f"/api/ut-gov/{report_id}", {"formState": state}, "PUT", headers=AUTH)

# ── client / plant ──
clients = api("/api/clients", headers=AUTH)["items"] if "items" in json.dumps(api("/api/clients", headers=AUTH))[:200] else api("/api/clients", headers=AUTH)
def find_client(name):
    for c in clients:
        if c["name"].strip().lower() == name.lower(): return c
    return None
client = find_client("Think Gas Distribution Pvt Ltd")
if not client:
    client = api("/api/clients", {"name": "Think Gas Distribution Pvt Ltd", "contactName": "", "address": "Chennai"}, "POST", headers=AUTH)
    if "id" not in client: client = find_client("Think Gas Distribution Pvt Ltd")
plants = api(f"/api/plants?clientId={client['id']}", headers=AUTH)
if isinstance(plants, dict): plants = plants.get("items", plants)
plant = next((p for p in plants if "Kanchipuram" in (p.get("location") or p.get("name") or "")), None)
if not plant:
    plant = api("/api/plants", {"name": "Kanchipuram Plant", "location": "Kanchipuram", "clientId": client["id"]}, "POST", headers=AUTH)
    if "id" not in plant: plant = plants[0] if plants else None

REPORT_NO = "TUV/TG/TN/asset no./2026/01"

PARAMS = {
    "testingStandard": "ASME Section-V, 2023, Article 23, SE-797",
    "utProcedure": "ATL/NDT/PROC/UTG/05",
    "equipmentMake": "Olympus", "equipmentModel": "45 MG",
    "equipmentSerialNo": "211670801", "equipmentCalibrationDue": "10 Oct 2026",
    "lwFrequency": "5MHz", "lwSize": "6", "lwSerialNo": "S5A-004-0412",
    "lw2Frequency": "5MHz", "lw2Size": "7", "lw2SerialNo": "CSW-BA-0680",
    "typeOfCrystal": "Twin Crystal",
    "calibrationBlockDimension": "Step Wedge Block (5 to 25mm) / CS",
    "surfaceTemperature": "32", "method": "Manual", "couplant": "Grease",
    "surfacePreparation": "By Smooth Cleaning by Cotton Cloth",
    "surfaceFinish": "Smooth",
}
COVER = {"state": "Tamil Nadu", "location": "Kanchipuram", "nameOfAsset": "", "assetIdNo": "", "dateOfInspection": ""}
SIGNOFF = {"inspectedName": "", "inspectedDate": "20 December 2026", "reviewedName": "", "reviewedDate": "20 December 2026", "approvedName": "", "approvedDate": "20 December 2026"}
CERT = {"testedBy": {"name": "", "designation": "Engineer-TA", "date": ""}, "verifiedBy": {"name": "", "designation": "(Engineer In-Charge)", "date": ""}}

def obs(spot, desc, size, sched, nom, readings, sap=""):
    return {"spotNo": spot, "locationRef": "", "sapPointNo": sap, "pointDescription": desc,
            "sizeInch": size, "schedule": sched, "nominalThk": nom,
            "r12": readings[0], "r3": readings[1], "r6": readings[2], "r9": readings[3], "remarks": ""}

def rd(spot, desc, size, sched, nom, orig):
    return {"spotNo": spot, "locationRef": "", "sapPointNo": "", "pointDescription": desc,
            "sizeInch": size, "schedule": sched, "nominalThk": nom, "originalThk": orig,
            "y1": "", "y1Date": "", "y2": "", "y2Date": "", "y3": "", "y3Date": "", "y4": "", "y4Date": ""}

# ═══ VESSEL ═══
vessel_state = {
    "cover": {**COVER, "headerLabel": "BLOW DOWN VESSEL", "nameOfAsset": "Blow Down Vessel"},
    "coverSignOff": SIGNOFF,
    "technical": {
        "description": "Blow Down Vessel", "designCode": "ASME Sec.VIII", "fluidService": "LNG/CNG",
        "inspectionCode": "API 510", "designPressure": "5", "designTemperature": "",
        "operatingPressure": "3", "operatingTemperature": "", "moc": "Carbon Steel",
        "jointEfficiency": "1", "corrosionAllowance": "1", "monthYearCommissioned": "",
        "shellNominalThickness": "10", "dishEndNominalThickness": "10",
    },
    "nozzles": [
        {"nozzleNo": f"Nozzle-N{i+1}", "sizeInch": s, "schedule": "Sch.80", "nominalThickness": t, "remarks": ""}
        for i, (s, t) in enumerate([("3", "7.62"), ("4", "8.56"), ("2", "5.54"), ("1", "4.55"), ("0.5", "3.73")])
    ],
    "observedRows": [
        obs("1", "Dishend-Bottom-1", "", "", "12", ["", "", "", ""]),
        obs("2", "Dishend-Bottom-2", "", "", "12", ["", "", "", ""]),
        obs("3", "Shell-1", "", "", "10", ["", "", "", ""]),
        obs("4", "Shell-2", "", "", "10", ["", "", "", ""]),
        obs("5", "Shell-3", "", "", "10", ["", "", "", ""]),
        obs("6", "Dishend-Top", "", "", "12", ["", "", "", ""]),
        obs("7", "Dishend-Top", "", "", "12", ["", "", "", ""]),
        obs("", "Nozzle-1", "3", "Sch.80", "7.62", ["", "", "", ""]),
        obs("", "Nozzle-2", "4", "Sch.80", "8.56", ["", "", "", ""]),
        obs("", "Nozzle-3", "2", "Sch.80", "5.54", ["", "", "", ""]),
        obs("", "Nozzle-4", "1", "Sch.80", "4.55", ["", "", "", ""]),
        obs("", "Nozzle-5", "0.5", "Sch.80", "3.73", ["", "", "", ""]),
    ],
    "readingRows": [
        rd("1", "Dishend-Bottom-1", "", "", "12", ""), rd("2", "Dishend-Bottom-2", "", "", "12", ""),
        rd("3", "Shell-1", "", "", "10", ""), rd("4", "Shell-2", "", "", "10", ""),
        rd("5", "Shell-3", "", "", "10", ""), rd("6", "Dishend-Top", "", "", "12", ""),
        rd("7", "Dishend-Top", "", "", "12", ""),
        rd("", "Nozzle-1", "3", "Sch.80", "7.62", ""), rd("", "Nozzle-2", "4", "Sch.80", "8.56", ""),
        rd("", "Nozzle-3", "2", "Sch.80", "5.54", ""), rd("", "Nozzle-4", "1", "Sch.80", "4.55", ""),
        rd("", "Nozzle-5", "0.5", "Sch.80", "3.73", ""),
    ],
    "certification": CERT,
    "parameters": PARAMS,
}

# ═══ PIPING ═══
piping_state = {
    "cover": {**COVER, "headerLabel": "PNG/CNG PIPELINES"},
    "coverSignOff": SIGNOFF,
    "technical": {
        "description": "LNG Pipeline", "designCode": "ASME B31.3", "fluidService": "LNG/CNG",
        "inspectionCode": "API 570", "designPressure": "5", "designTemperature": "",
        "operatingPressure": "3", "operatingTemperature": "", "moc": "Carbon Steel",
        "jointEfficiency": "", "corrosionAllowance": "1", "monthYearCommissioned": "",
        "shellNominalThickness": "", "dishEndNominalThickness": "",
    },
    "pipes": [
        {"pipeSizeInch": "10", "pipeSchedule": "Sch.20", "nominalWallThickness": "6.35"},
        {"pipeSizeInch": "8", "pipeSchedule": "Sch.20", "nominalWallThickness": "6.35"},
        {"pipeSizeInch": "4", "pipeSchedule": "Sch.40", "nominalWallThickness": "6.02"},
        {"pipeSizeInch": "2", "pipeSchedule": "Sch.40", "nominalWallThickness": "3.91"},
    ],
    "observedRows": [
        obs("1", "Pipe", "10", "Sch.40", "9.27", ["9.30", "9.56", "9.25", "9.18"], sap="?"),
        obs("2", "Pipe", "10", "Sch.40", "9.27", ["9.40", "9.80", "9.50", "9.60"]),
        obs("3", "Pipe", "10", "Sch.40", "9.27", ["9.60", "9.55", "9.32", "9.48"]),
        obs("4", "Elbow", "10", "Sch.20", "9.27", ["9.60", "9.40", "9.55", "9.45"]),
        obs("5", "Elbow", "10", "Sch.20", "9.27", ["9.40", "9.45", "9.35", "9.05"]),
    ],
    "readingRows": [
        rd("1", "Pipe", "10", "Sch.40", "9.27", "9.27"), rd("2", "Pipe", "10", "Sch.40", "9.27", "9.27"),
        rd("3", "Pipe", "10", "Sch.40", "9.27", "9.27"), rd("4", "Elbow", "10", "Sch.20", "9.27", "9.27"),
        rd("5", "Elbow", "10", "Sch.20", "9.27", "9.27"),
    ],
    "certification": {**CERT, "testedBy": {"name": "", "designation": "Engineer-TUV", "date": ""}},
    "parameters": PARAMS,
}

P = "/tmp/ref-docx"
def create_or_update(variant, state, uploads, report_no=REPORT_NO):
    items = api("/api/ut-gov", headers=AUTH)
    if isinstance(items, dict): items = items.get("items", [])
    for old in [r for r in items if r["reportType"] == variant]:
        opener.open(urllib.request.Request(BASE + f"/api/ut-gov/{old['id']}",
            headers={**AUTH}, method="DELETE"), timeout=60).read()
    rep = api("/api/ut-gov", {
        "reportNumber": report_no, "reportType": variant,
        "clientId": client["id"], "plantId": plant["id"] if plant else None,
        "location": "Kanchipuram", "inspectionDate": "2026-12-20",
        "formState": state,
    }, "POST", headers=AUTH)
    rid = rep["id"]
    put_state(rid, state)
    for category, path in uploads:
        upload(rid, category, path)
    return rid

vessel_id = create_or_update("VESSEL_UT", vessel_state, [
    ("COVER", f"{P}/vessel/word/media/image1.png"),
    ("DRAWING", f"{P}/vessel/word/media/image2.png"),
    ("CERT_ASNT_L2", f"{P}/vessel/word/media/image6.png"),
    ("CERT_ASNT_L2", f"{P}/vessel/word/media/image7.png"),
    ("CERT_INSTRUMENT", f"{P}/vessel/word/media/image8.png"),
])
piping_id = create_or_update("PIPING_UT", piping_state, [
    ("COVER", f"{P}/piping/word/media/image1.jpeg"),
    ("DRAWING", f"{P}/piping/word/media/image2.png"),
    ("PHOTO", f"{P}/piping/word/media/image3.jpeg"),
    ("PHOTO", f"{P}/piping/word/media/image4.jpeg"),
    ("PHOTO", f"{P}/piping/word/media/image5.jpeg"),
    ("PHOTO", f"{P}/piping/word/media/image6.jpeg"),
    ("PHOTO", f"{P}/piping/word/media/image7.jpeg"),
    ("PHOTO", f"{P}/piping/word/media/image8.jpeg"),
    ("CERT_ASNT_L2", f"{P}/piping/word/media/image12.png"),
    ("CERT_ASNT_L2", f"{P}/piping/word/media/image13.png"),
    ("CERT_INSTRUMENT", f"{P}/piping/word/media/image14.png"),
], report_no="TUV/TG/TN/asset no./2026/02")

for name, rid in (("vessel", vessel_id), ("piping", piping_id)):
    pdf = opener.open(urllib.request.Request(BASE + f"/api/ut-gov/{rid}/pdf", headers=AUTH), timeout=300).read()
    out = f"/home/z/my-project/download/utgov-{name}.pdf"
    open(out, "wb").write(pdf)
    print(name, rid, f"{len(pdf)//1024}KB ->", out)
