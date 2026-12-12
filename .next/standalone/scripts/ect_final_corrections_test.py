#!/usr/bin/env python3
"""ECT final-corrections E2E — exercises every API/PDF-testable requirement:
fixed instrument defaults, percentage ranges in colour cells, summary circles,
figure/certificate numbering, personnel first row, instrument template image.
UI-only behaviours (dropdown placeholder, no auto-selected client, circular
chips, purpose input) are covered by code changes + PDF visual inspection."""
import io, json, re, struct, zlib, urllib.request, http.cookiejar, subprocess, sys, time

BASE = "http://localhost:3000"
cj = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
HDR = {"User-Agent": "ect-final-check/1.0"}

def req(path, body=None, method="GET", raw=None, ctype=None):
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    headers = dict(HDR)
    if data is not None:
        headers["Content-Type"] = ctype or "application/json"
    r = urllib.request.Request(BASE + path, data=data, headers=headers, method=method)
    return opener.open(r, timeout=120)

def png(w, h, rgb=(0x88, 0x99, 0xAA)):
    def chunk(t, d):
        c = struct.pack(">I", len(d)) + t + d
        return c + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    row = b"\x00" + bytes(rgb) * w
    return b"".join([
        b"\x89PNG\r\n\x1a\n",
        chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)),
        chunk(b"IDAT", zlib.compress(row * h)),
        chunk(b"IEND", b""),
    ])

def upload(rid, category, blob, fname="t.png", caption=""):
    boundary = "ECTBND"
    body = io.BytesIO()
    body.write(f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{fname}\"\r\nContent-Type: image/png\r\n\r\n".encode())
    body.write(blob)
    body.write(f"\r\n--{boundary}\r\nContent-Disposition: form-data; name=\"category\"\r\n\r\n{category}\r\n".encode())
    body.write(f"--{boundary}\r\nContent-Disposition: form-data; name=\"caption\"\r\n\r\n{caption}\r\n--{boundary}--\r\n".encode())
    return req(f"/api/ect/{rid}/photos", raw=body.getvalue(),
               ctype=f"multipart/form-data; boundary={boundary}", method="POST").status

# 1. login + client (explicit choice — mirrors what the user will do)
resp = req("/api/auth", {"email": "admin@inspections.demo", "password": "admin123"}, "POST")
assert resp.status in (200, 201)
clients = json.load(req("/api/clients?scope=standard"))
client = clients["items"][0]
cid, plants = client["id"], client["plants"]

# 2. create report
rep = json.load(req("/api/ect", {
    "reportNumber": f"ECT-FINAL-{int(time.time())}",
    "clientId": cid,
    "plantId": plants[0]["id"] if plants else None,
    "location": (plants[0]["location"] if plants else "") or "Plant Site",
}, "POST"))
rid = rep["id"]
print("report:", rep["reportNumber"], rid)

# 3. formState — instrument defaults NOT sent for make/model/software/slno/probe
#    (must fall back to reference defaults via normalization), length typed,
#    observations + register rows across ALL seven categories.
state = {
    "equipmentName": "SURFACE CONDENSER", "equipmentIdNo": "C-101", "unit": "VPT",
    "scopeCompleted": "100% of tubes inspected.",
    "findings": "Wall loss observed in selected tubes.",
    "coverageLimitations": "None.",
    "conclusion": "Tubes accepted for service.",
    "observationQuantities": {
        "TOTAL": "100", "INSPECTED": "100", "PLUGGED": "3",
        "WL-0-20": "80", "WL-21-40": "10", "WL-41-60": "4", "WL-61-80": "2", "WL-81-100": "1",
        "PNG": "5",
    },
    "observationCustoms": [],
    "equipment": {
        "equipmentTagNo": "C-101", "equipmentDescription": "Surface Condenser",
        "tubeMaterial": "Cu-Ni", "tubeOutsideDiameter": "19.05",
        "tubeWallThickness": "1.24", "tubeLength": "6000", "totalNoOfTubes": "100",
    },
    "instrument": {
        # The values a UI user starts with (defaultEctFormState preselects the
        # reference values; make/model/software fall back even when empty).
        "instrumentMakeModel": "", "softwareDetails": "",
        "instrumentSlNo": "1035762",
        "probeUsed": "ID probe – Differential with Bobbin",
        "probeSlNo": "AVN-ECT-D-183",
        "probeDiameter": "15",
        "lengthOfProbe": "15",
    },
    "tubeIdentification": {"inspectionViewingFace": "North", "tubeNumbering": "Left to Right",
                           "rowNumbering": "Top to Bottom", "columnNumbering": "Left to Right"},
    "registerRows": [
        {"id": "r1", "rowColumnNo": "R1/C1", "tubeNo": "12", "result": "0–20%", "observation": "OK"},
        {"id": "r2", "rowColumnNo": "R1/C2", "tubeNo": "13", "result": "21–40%", "observation": ""},
        {"id": "r3", "rowColumnNo": "R1/C3", "tubeNo": "14", "result": "41–60%", "observation": ""},
        {"id": "r4", "rowColumnNo": "R2/C1", "tubeNo": "15", "result": "61–80%", "observation": ""},
        {"id": "r5", "rowColumnNo": "R2/C2", "tubeNo": "16", "result": "81–100%", "observation": ""},
        {"id": "r6", "rowColumnNo": "R2/C3", "tubeNo": "17", "result": "Probe Not Going (X)", "observation": ""},
        {"id": "r7", "rowColumnNo": "R3/C1", "tubeNo": "18", "result": "Plugged", "observation": ""},
    ],
    "calibration": {
        "calibrationTubeStandard": "ASME", "tubeMoc": "Cu-Ni",
        "tubeOutsideDiameter": "19.05", "tubeWallThickness": "1.24", "tubeLength": "6000",
        "artificialReflectors": "Circumferential (360 Degree) – 20%, 40% & 60% machined flaws for each type of tubes.",
    },
    "personnel": [],   # fixed first row restored by normalization
}
print("formState:", req(f"/api/ect/{rid}", {"formState": state}, "PUT").status)  # wrapped, like the form view

# 4. uploads — tubesheet ×3 (one captioned, mixed orientation) + certs 2/1/2
print("primary:", upload(rid, "PRIMARY", png(1200, 900)))
print("tubesheet1:", upload(rid, "TUBESHEET", png(1600, 1000), caption="Bundel inlet"))
print("tubesheet2:", upload(rid, "TUBESHEET", png(1000, 1400)))
print("tubesheet3:", upload(rid, "TUBESHEET", png(1600, 1000)))
print("layout:", upload(rid, "TUBE_LAYOUT", png(1400, 1000)))
print("calib:", upload(rid, "CALIBRATION_RESULT", png(1400, 1000)))
print("certL3a:", upload(rid, "CERT_ECT_L3", png(900, 1200)))
print("certL3b:", upload(rid, "CERT_ECT_L3", png(900, 1200)))
print("certL2a:", upload(rid, "CERT_ECT_L2", png(1200, 900)))
print("certINSTRa:", upload(rid, "CERT_ECT_INSTRUMENT", png(900, 1200)))
print("certINSTRb:", upload(rid, "CERT_ECT_INSTRUMENT", png(1200, 900)))

# 5. PDF
pdf = None
for _ in range(10):
    try:
        with req(f"/api/ect/{rid}/pdf") as r:
            pdf = r.read()
        if pdf[:4] == b"%PDF" and len(pdf) > 20000:
            break
    except Exception:
        pass
    time.sleep(1)
assert pdf and pdf[:4] == b"%PDF", "PDF generation failed"
open("/tmp/ect-final.pdf", "wb").write(pdf)
print("PDF bytes:", len(pdf))

txt = subprocess.run(["pdftotext", "/tmp/ect-final.pdf", "-"], capture_output=True, text=True).stdout
pages = txt.split("\f")[:-1]
flat = " ".join(txt.split())  # whitespace-normalized — table cells wrap across lines
checks = {
    "make/model default": "Olympus & MS5800" in flat,
    "software default": "Multiview 6.1R0" in flat,
    "probe reference value": "ID probe – Differential with Bobbin" in flat,
    "probe diameter unit": "15 mm" in flat,
    "probe length unit": "15 m" in flat,
    "observations ranges": all(x in flat for x in ["0–20%", "21–40%", "41–60%", "61–80%", "81–100%"]),
    "register categories": all(x in flat for x in ["Probe Not Going (X)", "Plugged"]),
    "summary percentages": re.search(r"80\.0\s*%", flat) is not None,
    "purpose equipment name": "SURFACE CONDENSER" in flat,
    "purpose fixed wording": "The purpose of this inspection is to carry out Eddy Current Testing" in flat,
    "figure numbers": all(f"Figure {n}" in flat for n in (1, 2, 3)),
    "figure caption separate": bool(re.search(r"Figure 1\s*\n\s*Bundel inlet", txt)),
    "personnel name": "M.Dharmaraj" in flat,
    "personnel position": "ASNT NDT-ECT-Level-3" in flat,
    "personnel quals": all(x in flat for x in ["Quality Management", "Senior Welding Inspector", "Senior Painting Inspector", "Plant Inspector"]),
    "cert headings 15.1/15.2/15.3": all(x in flat for x in ["15.1 ASNT NDT – ECT Level-3 Certificate", "15.2 ECT Level-2 Certificates", "15.3 ECT Instrument Calibration Certificate"]),
    "certificates numbered 1-5": all(f"Certificate {n}" in flat for n in range(1, 6)),
    "toc entry 8 tubesheet": any("7. Tube Sheet Photographs" in p for p in pages[1:2] or pages),
}
# ToC page sanity for certificates (two-per-page: 5 certs → 3 pages)
cert_page = None
for i, p in enumerate(pages, 1):
    if "15.1 ASNT NDT" in p:
        cert_page = i
        break
checks["certs two-per-page (p has 2 headings)"] = cert_page is not None and \
    len(re.findall(r"Certificate \d", pages[cert_page - 1])) >= 2
for k, v in checks.items():
    print(("✓" if v else "✗ FAIL"), k)
print("pages:", len(pages))
blanks = [i + 1 for i, p in enumerate(pages) if len(p.strip()) < 3]
print("blank-ish pages:", blanks or "none")
print("RID:", rid)
sys.exit(0 if all(checks.values()) and not blanks else 1)
