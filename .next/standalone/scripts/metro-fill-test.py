#!/usr/bin/env python3
"""Fill the four Metro test reports with reference-document data, upload
photos, and download the generated PDFs for visual comparison."""
import json
import subprocess
import urllib.request

TOKEN = open("/tmp/metro-token.txt").read().strip()
BASE = "http://localhost:3000"

REPORTS = {
    "METRO_MPT": "cmwnekevm0001shomgsrunvr8",
    "METRO_DPT": "cmwnekewt0005shomneuo55k4",
    "METRO_UT": "cmwnekexu0009shomi28i5n4o",
    "METRO_WPQT": "cmwnekeyu000dshomq2e3gmqg",
}


def put(url, data):
    req = urllib.request.Request(
        url,
        data=json.dumps(data).encode(),
        headers={"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"},
        method="PUT",
    )
    with urllib.request.urlopen(req) as r:
        return json.load(r)


def upload_photo(report_id, path, caption):
    subprocess.run(
        [
            "curl", "-s", "-X", "POST",
            "-H", f"Authorization: Bearer {TOKEN}",
            "-F", f"file=@{path}",
            "-F", f"caption={caption}",
            "-F", "category=INSPECTION",
            f"{BASE}/api/metro-inspections/{report_id}/photos",
        ],
        check=True, capture_output=True,
    )


def upload_cert(report_id, path):
    subprocess.run(
        [
            "curl", "-s", "-X", "POST",
            "-H", f"Authorization: Bearer {TOKEN}",
            "-F", f"file=@{path}",
            "-F", "category=CERTIFICATE",
            f"{BASE}/api/metro-inspections/{report_id}/photos",
        ],
        check=True, capture_output=True,
    )


def get_pdf(report_id, out):
    subprocess.run(
        ["curl", "-s", "-H", f"Authorization: Bearer {TOKEN}", f"{BASE}/api/metro-inspections/{report_id}/pdf", "-o", out],
        check=True, capture_output=True,
    )


def row(i, **kw):
    d = {"id": f"r{i}"}
    d.update(kw)
    return d


# ─── MPT (reference image 1) ───
mpt_rows = [
    row(1, strutId="1A-WB-1", partNo="Waler-1", description="UB 610 *229*125", type="Butt Weld", moc="CS", joint="2", meter="6.0", result="Accepted", remarks="-"),
    row(2, strutId="1B-WB-1", partNo="Waler-2", description="UB 610 *229*125", type="Butt Weld", moc="CS", joint="2", meter="6.0", result="Accepted", remarks="-"),
    row(3, strutId="1AA-WB-1", partNo="Waler-3", description="UB 610 *229*125", type="Butt Weld", moc="CS", joint="2", meter="6.0", result="Accepted", remarks="-"),
    row(4, strutId="1BA-WB-1", partNo="Waler-4", description="UB 610 *229*125", type="Butt Weld", moc="CS", joint="2", meter="6.0", result="Accepted", remarks="-"),
    row(5, strutId="1CA-WB-1", partNo="Waler-5", description="UB 610 *229*125", type="Butt Weld", moc="CS", joint="2", meter="6.0", result="Accepted", remarks="-"),
]
MPT = {
    "clientLine1": "M/s. L&T GEOSTRUCTURE PRIVATE LIMITED-UG-04 CMRL PROJECT",
    "clientLine2": "KANCHIPURAM FABRICATION YARD",
    "yokeType": "Electrical Magnet",
    "typeOfInstrument": "MPT",
    "magneticMedium": "Wet Particle Iron Spray",
    "reportNo": "ATL/LAT-UG 04 MPT/2026/021",
    "instrumentSlNo": "201501012123",
    "contrastMedium": "N/A",
    "inspectionDate": "2026-05-28",
    "developerMakeBatch": "N/A",
    "poleSpacing": '2" to 8"',
    "pageNo": "1",
    "typeOfCurrent": "AC",
    "surfaceCondition": "As Welded",
    "itemDescription": "Greenways 1st Level Strut & waler at Kanchipuram Steel Yard",
    "demagnetize": "Yes",
    "surfaceTemperature": "Normal",
    "testProcedure": "ASME Sec.V / AWS D1.1",
    "conclusion": "During Magnetic Particle Inspection of above items, no significant defect was noticed.",
    "signOff": {
        "inspectedName": "Abdul Rasak.N",
        "inspectedDate": "2026-05-28",
        "approvedByHeading": "Reviewed by L & T GeoStructure Private Limited",
        "approvedName": "Jagannath.G",
        "approvedDate": "2026-05-28",
    },
    "rows": mpt_rows,
}

# ─── DPT (reference image 2) ───
dpt_rows = [
    row(1, walerLevel="Greenways Main Station Box First level Strut fabrication", strutId="1Bx-ST-2", qty="1", description="UB 610 *229*125", type="Fillet Weld", moc="CS", result="Accepted", remarks="-"),
    row(2, walerLevel="Greenways Main Station Box First level Strut fabrication", strutId="1B-ST-2", qty="1", description="UB 610 *229*125", type="Fillet Weld", moc="CS", result="Accepted", remarks="-"),
    row(3, walerLevel="Greenways Main Station Box First level Strut fabrication", strutId="1A-ST-3", qty="1", description="UB 610 *229*125", type="Fillet Weld", moc="CS", result="Accepted", remarks="-"),
    row(4, walerLevel="Greenways Main Station Box First level Strut fabrication", strutId="1B-ST-1", qty="8", description="UB 610 *229*125", type="Fillet Weld", moc="CS", result="Accepted", remarks="-"),
    row(5, walerLevel="Greenways Main Station Box First level Strut fabrication", strutId="1A-ST-1", qty="4", description="UB 610 *229*125", type="Fillet Weld", moc="CS", result="Accepted", remarks="-"),
    row(6, walerLevel="Greenways Main Station Box First level Strut fabrication", strutId="1A-ST-1A", qty="4", description="UB 610 *229*125", type="Fillet Weld", moc="CS", result="Accepted", remarks="-"),
]
DPT = {
    "clientLine1": "L&T GEOSTRUCTURE PRIVATE LIMITED - UG-04 CMRL PROJECT",
    "subContract": "-",
    "reportNo": "ATL/L&T-UG 04/DPT/2026/019",
    "date": "26-May-26",
    "cleanerMake": "MR 701",
    "penetrantMake": "MR 85",
    "developerMake": "MR 70 I",
    "penetrantTime": "10 MIN",
    "developingTime": "10 MIN",
    "location": "Greenways 1st Level Strut & waler at Kanchipuram steel Yard",
    "dateOfInspection": "2026-05-26",
    "inspectionRequestNo": "N/A",
    "material": "Carbon Steel",
    "materialOther": "",
    "surfaceCondition": {
        "Welded": "Yes", "Brushed": "Yes", "Cast": "N/A", "Ground": "N/A",
        "Forged": "N/A", "Bent": "N/A", "Rolled": "N/A", "Machined": "N/A", "Other": "N/A",
    },
    "acceptanceStandard": "AWS.D 1.1",
    "surfaceTemperature": "Normal",
    "weldTypeConfiguration": "Fillet Weld",
    "stage": {
        "Before Weld": "N/A", "After Weld": "Yes", "Before PWHT": "N/A",
        "After PWHT": "N/A", "Other": "N/A",
    },
    "stageOther": "",
    "inspectedName": "Jagannath.G",
    "approvedName": "",
    "approvalDate": "2026-05-26",
    "rows": dpt_rows,
}

# ─── UT (reference image 3) ───
UT = {
    "client": "CMRL",
    "subContract": "L & T GEOSTRUCTURE PRIVATE LIMITED",
    "project": "METRO PHASE",
    "testReportNo": "ATL/L&T-UG-04/UTS/2026/030",
    "testDate": "2026-07-16",
    "jobLocation": "RK Salai.",
    "material": "Carbon steel",
    "jobDescription": "Gantry Beam",
    "couplant": "Oil",
    "referenceDocuments": "",
    "utProcedureNo": "ATL/NDT/PROC/UFD/18",
    "acceptanceStandard": "AWS D1.1",
    "ufd": {
        "equipmentType": "A Scan Pulse Echo",
        "machineMake": "Olympus",
        "model": "Epoch 650",
        "machineSrNo": "160233008",
        "calibrationDueDate": "2027-01-18",
    },
    "probes": [
        row(1, probeType="Shear wave", probeAngle="45°", frequency="4 Mhz", size="8x9 mm", probeNo="2401246", range="125", referenceDb="62.1", scanningDb="62.1"),
        row(2, probeType="Shear wave", probeAngle="70°", frequency="4 Mhz", size="8x9 mm", probeNo="01806828R", range="125", referenceDb="59.1", scanningDb="59.1"),
        row(3, probeType="Longitudinal wave", probeAngle="0°", frequency="4 Mhz", size="10 mm", probeNo="726482018", range="100", referenceDb="48.2", scanningDb="54.3"),
    ],
    "scanning": {
        "calibrationBlock": "200x90x19 mm",
        "extentOfExamination": "100%",
        "referenceLevel": "100% of DAC",
        "surfaceCondition": "Clean & Smooth",
        "flawSizingTechnique": "6 dB drop",
        "flawSizingOther": "",
    },
    "rows": [
        row(1, description="Gantry Beam", numberOfJoints="8", thickness="40,20 mm", weldType="Butt Weld", moc="CS", totalMeter="8 M", result="Accepted"),
        row(2, description="Strut Grid", numberOfJoints="8", thickness="40,20 mm", weldType="Butt Weld", moc="CS", totalMeter="10 M", result="Accepted"),
    ],
    "note": "No Reportable Indications Was Found.",
    "inspectedName": "Abdul Rasak.N",
    "inspectedDate": "2026-07-16",
}

# ─── WPQT (reference image 4) ───
WPQT = {
    "subContractorRef": "TARUN KUMAR MAITI",
    "reportNo": "ATL/URC-UG 04/WQT/2024/018",
    "company": "URC CONSTRUCTION PVT LTD",
    "date": "04.01.2024",
    "projectTitle": "CMRL",
    "location": "MANDAVELI",
    "weldingProcedureSpecification": "CMRL/WPS/001 dtd:14-07-2011",
    "referenceNo": "N/A",
    "welderName": "DEBASHIS MONDAL",
    "identification": "UG-04/WID/018",
    "dateAndPlaceOfTest": "04.01.2024 and MANDAVELI",
    "employer": "URC CONSTRUCTION PVT LTD",
    "codeTestingStandard": "BS 4871 Part:1 and BS 4872 Part:1",
    "certPhotoId": "",
    "weldDetails": [
        row(1, description="Welding Process", details="SMAW", range="SMAW"),
        row(2, description="Rod or Plate", details="ROD", range="ROD"),
        row(3, description="Joint Type", details='"FILLET" Joint', range='"FILLET" Joint'),
        row(4, description="Parent Material Specification / Group", details="P.No.:1 (IS 2062 Gr.B)", range="P.No.:1"),
        row(5, description="Filler Metal Specification / Group", details="SFA -5.1 F-NO.4/E 7018", range="SFA -5.1 F-NO.4/E 7018"),
        row(6, description="Test piece Thickness", details="20mm", range="All sizes"),
        row(7, description="Welding position", details="1F", range="Flat"),
    ],
    "ndtTestTypeAndReportNo": "Ultrasonic Test Report No. ATL/URC-UG 04/UT/2024/018",
    "ndtTestResult": "Accepted",
    "dateOfIssue": "04.01.2024",
    "issueLocation": "Chennai",
    "validity": "Until This Project",
    "certificateStatement": "The information provided in this certificate is accurate. The test weld was executed, prepared, and examined in compliance with the standards outlined in BS 4870, as well as the specifications and requirements specified by the client for the URC CONSTRUCTION PVT LTD, specifically Chennai Metro Project Phase II UG-04.",
    "acceptedDate": "2024-01-04",
    "acceptedName": "TARUN KUMAR MAITI",
}

STATES = {"METRO_MPT": MPT, "METRO_DPT": DPT, "METRO_UT": UT, "METRO_WPQT": WPQT}

for rtype, rid in REPORTS.items():
    put(f"{BASE}/api/metro-inspections/{rid}", {"formState": STATES[rtype]})
    print(f"filled {rtype}")

upload_photo(REPORTS["METRO_MPT"], "/tmp/metro-test/photo1.jpg", "Yoke inspection on waler joint")
upload_photo(REPORTS["METRO_MPT"], "/tmp/metro-test/photo2.jpg", "Wet particle indication check")
upload_photo(REPORTS["METRO_DPT"], "/tmp/metro-test/photo3.jpg", "Penetrant application on strut weld")
upload_photo(REPORTS["METRO_UT"], "/tmp/metro-test/photo1.jpg", "UT probe on gantry beam weld")
upload_cert(REPORTS["METRO_WPQT"], "/tmp/metro-test/photo2.jpg")
upload_photo(REPORTS["METRO_WPQT"], "/tmp/metro-test/photo3.jpg", "Test weld coupon overview")
upload_photo(REPORTS["METRO_WPQT"], "/tmp/metro-test/photo1.jpg", "Welder at work")
print("photos uploaded")

for rtype, rid in REPORTS.items():
    out = f"/tmp/metro-{rtype}.pdf"
    get_pdf(rid, out)
    size = len(open(out, "rb").read())
    print(f"pdf {rtype}: {size} bytes")
