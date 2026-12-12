# r24-verify.py — create fresh Metro UT + WPQT reports with real test data
# through the app API, save them, and generate their PDFs.
import sqlite3, http.cookiejar, urllib.request, urllib.error, json, re, sys

BASE = "http://localhost:3000"
jar = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
op.open(urllib.request.Request(f"{BASE}/api/auth", data=json.dumps(
    {"email": "admin@inspections.demo", "password": "admin123"}).encode(),
    headers={"Content-Type": "application/json"}, method="POST"))
TOK = next(c.value for c in jar if c.name == "ira_session_v2")

def call(method, path, body=None):
    req = urllib.request.Request(f"{BASE}{path}", method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Authorization": f"Bearer {TOK}", "Content-Type": "application/json"})
    try:
        return json.loads(op.open(req, timeout=600).read().decode())
    except urllib.error.HTTPError as e:
        print(f"  !! {method} {path} -> {e.code}: {e.read().decode()[:200]}")
        raise

db = sqlite3.connect("db/custom.db")
client_id = db.execute(
    "SELECT clientId FROM MetroInspection WHERE reportNumber='67'").fetchone()[0]
db.close()
print("client:", client_id)

uid = str(int(__import__("time").time()))[-6:]

# ── Metro UT filled: custom acceptance standard, typed equipment, typed
#    probes, thickness with a typed unit (stripping test), plain values.
ut_filled = {
    "subContract": "Verify Systems", "project": "Verify Project",
    "testDate": "2026-12-01", "material": "Carbon Steel",
    "jobDescription": "Verification weld joints",
    "couplant": "Oil", "couplantOther": "",
    "utProcedureNo": "ATL/UT-PROC/2026/09",
    "acceptanceStandard": "ASME Sec VIII Div 1 Custom Std",
    "ufd": {"equipmentType": "Phased Array Unit", "machineMake": "Olympus",
            "model": "OmniScan X3", "machineSrNo": "PA-77", "calibrationDueDate": "2027-01-15"},
    "probes": [{"id": "p1", "probeType": "Longitudinal wave", "probeAngle": "0°",
                "frequency": "5 Mhz", "size": "10x10 mm", "probeNo": "P-12",
                "range": "100", "referenceDb": "62", "scanningDb": "58"}],
    "scanning": {"calibrationBlock": "DAC Block", "extentOfExamination": "100%",
                 "referenceLevel": "80% DAC", "surfaceCondition": "Ground",
                 "flawSizingTechnique": "6 dB drop", "flawSizingOther": ""},
    "note": "Verification run note.",
    "inspectedName": "Verifier One", "inspectedDate": "2026-12-01",
    "rows": [
        {"id": "r1", "description": "Long seam weld", "numberOfJoints": "4",
         "thickness": "12.5 mm", "weldType": "Butt Weld", "moc": "CS",
         "totalMeter": "8", "result": "Accepted"},
        {"id": "r2", "description": "Circ seam weld", "numberOfJoints": "2",
         "thickness": "9, 11 mm", "weldType": "Fillet Weld", "moc": "SS",
         "totalMeter": "3.5 m", "result": "Accepted"},
    ],
    "customColumns": [],
}

# ── Metro UT untouched defaults: everything must print blank.
ut_blank = {
    "subContract": "", "project": "", "testDate": "", "material": "Carbon Steel",
    "jobDescription": "", "couplant": "Oil", "utProcedureNo": "",
    "acceptanceStandard": "",
    "ufd": {"equipmentType": "", "machineMake": "", "model": "", "machineSrNo": "",
            "calibrationDueDate": ""},
    "probes": [{"id": "p1", "probeType": "", "probeAngle": "", "frequency": "",
                "size": "", "probeNo": "", "range": "", "referenceDb": "", "scanningDb": ""}],
    "scanning": {"calibrationBlock": "", "extentOfExamination": "", "referenceLevel": "",
                 "surfaceCondition": "", "flawSizingTechnique": "", "flawSizingOther": ""},
    "note": "", "inspectedName": "", "inspectedDate": "",
    "rows": [{"id": "r1", "description": "", "numberOfJoints": "", "thickness": "",
              "weldType": "", "moc": "", "totalMeter": "", "result": "Accepted"}],
    "customColumns": [],
}

# ── Metro WPQT: typed reference, separate date/place, separate NDT fields,
#    custom joint type, typed code/standard, typed validity.
wpqt_filled = {
    "subContractorRef": "SC-Verify-01", "company": "", "date": "2026-12-01",
    "projectTitle": "Verify Welder Qualification", "location": "",
    "weldingProcedureSpecification": "WPS-VER-01",
    "referenceNo": "WPS-118",
    "welderName": "Welder Verify", "identification": "ID-V1",
    "testDate": "2026-12-01", "testPlace": "Chennai Fabrication Yard",
    "employer": "Verify Employer",
    "codeTestingStandard": "ASME Sec IX Custom",
    "certPhotoId": "",
    "weldDetails": [
        {"id": "w1", "description": "Welding Process", "details": "GTAW", "range": "GTAW"},
        {"id": "w2", "description": "Rod or Plate", "details": "Plate", "range": "Plate"},
        {"id": "w3", "description": "Joint Type", "details": "Lap Joint Custom", "range": ""},
        {"id": "w4", "description": "Parent Material Specification / Group", "details": "CS Gr1", "range": ""},
        {"id": "w5", "description": "Filler Metal Specification / Group", "details": "ER70S-6", "range": ""},
        {"id": "w6", "description": "Test piece Thickness", "details": "12 mm", "range": ""},
        {"id": "w7", "description": "Welding position", "details": "6G", "range": "6G"},
    ],
    "ndtTestType": "UT", "ndtReportNo": "UT-118",
    "ndtTestResult": "Accepted",
    "dateOfIssue": "2026-12-02", "issueLocation": "Chennai",
    "validity": "Lifetime of Weldment",
    "certificateStatement": "",
    "acceptedDate": "2026-12-02", "acceptedName": "Verifier One",
}

created = {}
for tag, rtype, num, state in [
    ("UT-VERIFY-01", "METRO_UT", f"UT-VERIFY-{uid}A", ut_filled),
    ("UT-VERIFY-02", "METRO_UT", f"UT-VERIFY-{uid}B", ut_blank),
    ("WS-VERIFY-01", "METRO_WPQT", f"WS-VERIFY-{uid}A", wpqt_filled),
]:
    try:
        rep = call("POST", "/api/metro-inspections", {
            "reportNumber": num, "clientId": client_id, "location": "Verify Yard",
            "reportType": rtype, "inspectorName": "Verifier One",
            "inspectionDate": "2026-12-01",
        })
        call("PUT", f"/api/metro-inspections/{rep['id']}", {
            "reportNumber": num, "location": "Verify Yard",
            "inspectorName": "Verifier One", "inspectionDate": "2026-12-01",
            "formState": state,
        })
        created[tag] = rep["id"]
        print(f"created+saved {tag}: {rep['id']}")
    except Exception as e:
        print(f"FAILED {tag}: {e}")

# Regenerate each PDF through the app path.
import os
os.makedirs("download/preview/r24", exist_ok=True)
for tag, rid in created.items():
    req = urllib.request.Request(f"{BASE}/api/metro-inspections/{rid}/pdf",
                                 headers={"Authorization": f"Bearer {TOK}"})
    pdf = op.open(req, timeout=600).read()
    out = f"download/preview/r24/{tag}.pdf"
    open(out, "wb").write(pdf)
    print(f"pdf {tag}: {len(pdf)} bytes -> {out}")
print(json.dumps(created))
