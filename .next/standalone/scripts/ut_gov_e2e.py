#!/usr/bin/env python3
"""UT (GOV) end-to-end verification:
create a VESSEL_UT and a PIPING_UT test report through the API (the same
calls the UI makes), reopen both to verify persistence, download their PDFs
and save page renders for visual inspection."""
import json, urllib.request, http.cookiejar, sys

BASE = "http://localhost:3000"
cj = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
r = opener.open(urllib.request.Request(BASE + "/api/auth",
    data=json.dumps({"email": "admin@inspections.demo", "password": "admin123"}).encode(),
    headers={"Content-Type": "application/json"}, method="POST")); r.read()
tok = next(c.value for c in cj if c.name == "ira_session_v2")
H = {"Authorization": "Bearer " + tok, "Content-Type": "application/json"}

def api(path, method="GET", body=None):
    req = urllib.request.Request(BASE + path, headers=H,
        data=json.dumps(body).encode() if body is not None else None, method=method)
    return json.loads(opener.open(req, timeout=180).read())

clients = api("/api/clients")["items"]
client = next(c for c in clients if not c.get("metro"))
plant = client["plants"][0]
print(f"client: {client['name']} / plant: {plant['name']}")

# ── Test report 1: VESSEL UT ──
vessel_state = {
    "results": "<p>UT thickness survey completed. All observed readings are within the acceptance limits of the governing code.</p>",
    "observations": "<p>External visual examination showed general soundness; no significant metal loss was observed at the surveyed points.</p>",
    "technical": {
        "description": "UT GOV verification vessel",
        "designCode": "ASME Sec. VIII Div. 1",
        "fluidService": "Process water",
        "inspectionCode": "API 510",
        "designPressure": "10 kg/cm2",
        "designTemperature": "120 C",
        "operatingPressure": "8 kg/cm2",
        "operatingTemperature": "90 C",
        "moc": "SA 516 Gr.70",
        "jointEfficiency": "0.85",
        "corrosionAllowance": "1.5 mm",
        "monthYearCommissioned": "03/2019",
        "shellNominalThickness": "12",
        "dishEndNominalThickness": "10",
    },
    "nozzles": [
        {"nozzleNo": "N1", "sizeInch": "2", "schedule": "Sch 40", "nominalThickness": "8.56", "remarks": "Top course"},
        {"nozzleNo": "N2", "sizeInch": "6", "schedule": "Sch 80", "nominalThickness": "11.0", "remarks": ""},
    ],
    "observedRows": [
        {"spotNo": "V-01", "locationRef": "1500", "sapPointNo": "SAP-101", "pointDescription": "Shell course 2 — nozzle N1 vicinity",
         "sizeInch": "2", "schedule": "Sch 40", "nominalThk": "12",
         "r12": "11.6", "r3": "11.8", "r6": "11.5", "r9": "11.7", "remarks": ""},
        {"spotNo": "V-02", "locationRef": "2600", "sapPointNo": "SAP-102", "pointDescription": "Dish end crown",
         "sizeInch": "", "schedule": "", "nominalThk": "10",
         "r12": "9.4", "r3": "9.6", "r6": "", "r9": "", "remarks": "Accessible area limited"},
    ],
    "readingRows": [
        {"spotNo": "V-01", "locationRef": "1500", "sapPointNo": "SAP-101", "pointDescription": "Shell course 2 — nozzle N1 vicinity",
         "sizeInch": "2", "schedule": "Sch 40", "nominalThk": "12", "originalThk": "12",
         "y1": "11.6", "y1Date": "2025-06-10", "y2": "11.5", "y2Date": "2026-12-09"},
    ],
    "remarks": "<p>No further action required until the next statutory ultrasonic survey.</p>",
    "certification": {
        "testedBy": {"name": "R. Kumar", "designation": "UT Level-2", "date": "2026-12-09"},
        "verifiedBy": {"name": "", "designation": "", "date": ""},
    },
    "parameters": {
        "testingStandard": "ASME Sec. V Art. 4",
        "acceptanceCriteria": "Min. thickness per API 510 tmin calculation",
        "utProcedure": "ATL/NDT/PROC/UT/04",
        "equipmentMake": "Olympus", "equipmentModel": "EPOCH 650", "equipmentSerialNo": "EZ650AB12",
        "equipmentCalibrationDue": "2027-03-15", "lwFrequency": "5 MHz", "lwSize": "10 mm dia",
        "lwSerialNo": "P551-2345", "typeOfCrystal": "Dual element",
        "calibrationBlockDimension": "Step wedge — SA 516 Gr.70",
        "surfaceTemperature": "35 C", "method": "Pulse echo, contact",
        "couplant": "Gel", "surfacePreparation": "Wire brush + grinder", "surfaceFinish": "Sa 2.5 / smooth",
    },
}
v = api("/api/ut-gov", "POST", {
    "reportNumber": "ATL/UTGOV-V/2026/01", "reportType": "VESSEL_UT",
    "clientId": client["id"], "plantId": plant["id"], "location": plant.get("location") or "",
    "inspectionDate": "2026-12-09", "formState": vessel_state,
})
print(f"VESSEL_UT created: {v['id']} {v['reportNumber']}")

# ── Test report 2: PIPING UT ──
piping_state = {
    "results": "<p>Wall thickness readings recorded at selected piping points comply with the minimum thickness requirements of API 570.</p>",
    "observations": "<p>No visible corrosion features at the measurement points; coating intact.</p>",
    "technical": {
        "description": "UT GOV verification line 6 inch CS",
        "designCode": "ASME B31.3",
        "fluidService": "Crude oil",
        "inspectionCode": "API 570",
        "designPressure": "15 kg/cm2", "designTemperature": "150 C",
        "operatingPressure": "12 kg/cm2", "operatingTemperature": "110 C",
        "moc": "CS — A 106 Gr.B", "jointEfficiency": "1.0",
        "corrosionAllowance": "3 mm", "monthYearCommissioned": "07/2018",
    },
    "pipes": [
        {"pipeSizeInch": "6", "pipeSchedule": "Sch 40", "nominalWallThickness": "7.11"},
        {"pipeSizeInch": "4", "pipeSchedule": "Sch 80", "nominalWallThickness": "6.02"},
    ],
    "observedRows": [
        {"spotNo": "P-01", "locationRef": "EL +4500", "sapPointNo": "SAP-201", "pointDescription": "6 inch line — downstream of orifice",
         "sizeInch": "6", "schedule": "Sch 40", "nominalThk": "7.11",
         "r12": "6.9", "r3": "6.8", "r6": "7.0", "r9": "6.9", "remarks": ""},
    ],
    "readingRows": [
        {"spotNo": "P-01", "locationRef": "EL +4500", "sapPointNo": "SAP-201", "pointDescription": "6 inch line — downstream of orifice",
         "sizeInch": "6", "schedule": "Sch 40", "nominalThk": "7.11", "originalThk": "7.11",
         "y1": "6.9", "y1Date": "2025-11-02", "y2": "6.8", "y2Date": "2026-12-08"},
    ],
    "remarks": "<p>Next thickness monitoring due in 12 months.</p>",
    "certification": {
        "testedBy": {"name": "S. Prasad", "designation": "UT Level-2", "date": "2026-12-08"},
        "verifiedBy": {"name": "", "designation": "", "date": ""},
    },
    "parameters": {
        "testingStandard": "ASME Sec. V Art. 4", "acceptanceCriteria": "API 570 tmin",
        "utProcedure": "ATL/NDT/PROC/UT/04",
        "equipmentMake": "Kett", "equipmentModel": "UM-3", "equipmentSerialNo": "UM3-7712",
        "equipmentCalibrationDue": "2027-01-20", "lwFrequency": "4 MHz", "lwSize": "6 mm dia",
        "lwSerialNo": "D790-118", "typeOfCrystal": "Single element",
        "calibrationBlockDimension": "Step wedge — CS", "surfaceTemperature": "40 C",
        "method": "Pulse echo, contact", "couplant": "Oil",
        "surfacePreparation": "Wire brush", "surfaceFinish": "Bare metal",
    },
}
p = api("/api/ut-gov", "POST", {
    "reportNumber": "ATL/UTGOV-P/2026/01", "reportType": "PIPING_UT",
    "clientId": client["id"], "plantId": plant["id"], "location": plant.get("location") or "",
    "inspectionDate": "2026-12-08", "formState": piping_state,
})
print(f"PIPING_UT created: {p['id']} {p['reportNumber']}")

# ── Reopen both — verify persistence ──
for label, rid, expect in [("VESSEL_UT", v["id"], "ASME Sec. VIII Div. 1"), ("PIPING_UT", p["id"], "ASME B31.3")]:
    g = api(f"/api/ut-gov/{rid}")
    st = json.loads(g["formState"])
    ok = st["technical"]["designCode"] == expect
    nobs = len(st["observedRows"]); nread = len(st["readingRows"])
    print(f"{label}: reopen OK={ok} designCode={st['technical']['designCode']} observed={nobs} readings={nread} standards={len(st['referenceStandards'])} certs.testedBy={st['certification']['testedBy']['name']}")

# ── PDFs ──
for label, rid, rep in [("vessel", v["id"], v["reportNumber"]), ("piping", p["id"], p["reportNumber"])]:
    req = urllib.request.Request(BASE + f"/api/ut-gov/{rid}/pdf", headers={"Authorization": "Bearer " + tok})
    pdf = opener.open(req, timeout=300).read()
    out = f"/home/z/my-project/download/ut-gov-{label}.pdf"
    open(out, "wb").write(pdf)
    print(f"{label} PDF: {len(pdf)//1024}KB -> {out} ({rep})")

# ── list + report-summary wiring ──
lst = api("/api/ut-gov")
print(f"list: {len(lst['items'])} UT-GOV report(s)")
