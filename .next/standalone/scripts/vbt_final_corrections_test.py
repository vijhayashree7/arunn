#!/usr/bin/env python3
"""VBT final-corrections E2E verification (construction type / minutes /
drawings layout / typography). Creates a fresh VBT report, uploads 5
drawings (3 landscape + 2 portrait, one captioned), fills the form via the
API, downloads the PDF and checks the rendered result."""
import io, json, re, struct, zlib, urllib.request, http.cookiejar, subprocess, sys, time

BASE = "http://localhost:3000"
cj = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
HDR = {"User-Agent": "vbt-final-check/1.0"}

def req(path, body=None, method="GET", raw=None, ctype=None):
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    headers = dict(HDR)
    if data is not None:
        headers["Content-Type"] = ctype or "application/json"
    r = urllib.request.Request(BASE + path, data=data, headers=headers, method=method)
    return opener.open(r, timeout=120)

# 1. login
resp = req("/api/auth", {"email": "admin@inspections.demo", "password": "admin123"}, "POST")
assert resp.status in (200, 201), f"login failed: {resp.status}"

# 2. pick a client
clients = json.load(req("/api/clients?take=1"))
client = clients["items"][0] if "items" in clients else clients[0]
cid = client["id"]

# 3. create the VBT report
rep = json.load(req("/api/vbt", {
    "reportNumber": f"VBT-FINAL-{int(time.time())}",
    "clientId": cid,
    "location": "Sketch Plates",
    "reportType": "VBT",
}, "POST"))
rid = rep["id"]
print("report:", rep["reportNumber"], rid)

# 4. save formState — custom construction + minutes + activities touched
state = {
    "tankName": "Final Check Tank", "tankNo": "T-100", "unit": "Unit 1",
    "results": "Test completed. No bubbles observed — weld seams accepted.",
    "observations": "Full weld coverage achieved with the flat vacuum box.",
    "jointWeldRows": [{"id": "r1", "location": "Sketch Plates", "joint": "Lap Joint", "weld": "Fillet Weld"}],
    "typeOfVacuumBoxUsed": "Flat Type", "testPressure": "15\" Mercury Column",
    "testMedium": "Detergent Liquid", "testSurfaceTemperature": "21",
    "durationOfTest": "30",
    "vacuumBoxFlatSerial": "VB-77", "vacuumBoxFlatCalDue": "2027-01-15",
    "vacuumBoxCornerSerial": "", "vacuumBoxCornerCalDue": "",
    "pressureGaugeSerialNo": "PG-12", "pressureGaugeCalDue": "2027-02-01",
    "acceptanceCriteria": "No Bubbles accepted",
    "technical": {
        "item": "", "tankNo": "T-100", "tankDescription": "Storage Tank",
        "tankDiameter": "12", "tankHeight": "10", "capacity": "1000",
        "material": "IS 2062", "bottomPlateThickness": "8",
        "noOfAnnularPlates": "24", "noOfSketchPlates": "36",
        "noOfWeldsForFlatTest": "60", "totalLengthOfWeldsFlat": "120",
        "totalLengthOfWeldsCorner": "48",
        # CUSTOM construction value — must print verbatim in the PDF
        "typeOfConstruction": "Vertical Cylindrical Tank with Cone Roof",
    },
    "standardsTouched": True, "activitiesTouched": True,
    "standards": [{"id": "s1", "code": "ASME V", "description": "Non-Destructive Examination"}],
    "activities": [{"id": "a1", "label": "Visual Inspection"}, {"id": "a2", "label": "Vacuum Box Test"}],
}
r = req(f"/api/vbt/{rid}", {"formState": state}, "PUT")  # object — same as the form view
print("formState save:", r.status)

# 5. upload 5 drawings — 3 landscape + 2 portrait, Drawing 2 captioned
def png(w, h):
    def chunk(t, d):
        c = struct.pack(">I", len(d)) + t + d
        return c + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    row = b"\x00" + b"\x88\x99\xaa" * w
    return b"".join([
        b"\x89PNG\r\n\x1a\n",
        chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)),
        chunk(b"IDAT", zlib.compress(row * h)),
        chunk(b"IEND", b""),
    ])

drawings = [
    ("drawing-1-landscape.png", png(1600, 1000), ""),
    ("drawing-2-landscape.png", png(1600, 1000), "Tank Bottom Layout"),
    ("drawing-3-landscape.png", png(1600, 1000), ""),
    ("drawing-4-portrait.png", png(1000, 1600), ""),
    ("drawing-5-portrait.png", png(1000, 1600), ""),
]
for i, (fname, blob, _cap) in enumerate(drawings, 1):
    boundary = "VBTBND"
    body = io.BytesIO()
    body.write(f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{fname}\"\r\nContent-Type: image/png\r\n\r\n".encode())
    body.write(blob)
    body.write(f"\r\n--{boundary}\r\nContent-Disposition: form-data; name=\"category\"\r\n\r\nDRAWING\r\n".encode())
    body.write(f"--{boundary}\r\nContent-Disposition: form-data; name=\"caption\"\r\n\r\n{'Tank Bottom Layout' if i == 2 else ''}\r\n".encode())
    body.write(f"--{boundary}--\r\n".encode())
    r = req(f"/api/vbt/{rid}/photos", raw=body.getvalue(),
            ctype=f"multipart/form-data; boundary={boundary}", method="POST")
    print(f"drawing {i} upload:", r.status)

# 5b. a PDF-file drawing (drawing 6) — must flow through the same slots
def minimal_pdf():
    objs = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 400 300] /Contents 4 0 R /Resources << >> >>",
        None,  # stream object built below
    ]
    stream = b"1 0 0 RG 3 w 20 20 360 260 re S\n"
    objs[3] = b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"endstream"
    out = b"%PDF-1.4\n"
    offsets = []
    for i, o in enumerate(objs, 1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n".encode() + o + b"\nendobj\n"
    xref_at = len(out)
    out += b"xref\n0 " + str(len(objs) + 1).encode() + b"\n0000000000 65535 f \n"
    for off in offsets:
        out += f"{off:010d} 00000 n \n".encode()
    out += b"trailer\n<< /Size " + str(len(objs) + 1).encode() + b" /Root 1 0 R >>\nstartxref\n" + str(xref_at).encode() + b"\n%%EOF\n"
    return out

boundary = "VBTBND"
body = io.BytesIO()
body.write(f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"drawing-6.pdf\"\r\nContent-Type: application/pdf\r\n\r\n".encode())
body.write(minimal_pdf())
body.write(f"\r\n--{boundary}\r\nContent-Disposition: form-data; name=\"category\"\r\n\r\nDRAWING\r\n".encode())
body.write(f"--{boundary}\r\nContent-Disposition: form-data; name=\"caption\"\r\n\r\n\r\n--{boundary}--\r\n".encode())
print("drawing 6 (PDF) upload:", req(f"/api/vbt/{rid}/photos", raw=body.getvalue(),
      ctype=f"multipart/form-data; boundary={boundary}", method="POST").status)

# also one inspection photograph (section 9) and one certificate (section 10)
insp_blob = png(900, 700)
body = io.BytesIO()
body.write(f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"photo1.png\"\r\nContent-Type: image/png\r\n\r\n".encode())
body.write(insp_blob)
body.write(f"\r\n--{boundary}\r\nContent-Disposition: form-data; name=\"category\"\r\n\r\nINSPECTION\r\n".encode())
body.write(f"--{boundary}\r\nContent-Disposition: form-data; name=\"caption\"\r\n\r\nWeld seam under test\r\n--{boundary}--\r\n".encode())
print("photo upload:", req(f"/api/vbt/{rid}/photos", raw=body.getvalue(),
      ctype=f"multipart/form-data; boundary={boundary}", method="POST").status)

cert_blob = png(900, 700)
boundary = "VBTBND"
body = io.BytesIO()
body.write(f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"cert.png\"\r\nContent-Type: image/png\r\n\r\n".encode())
body.write(cert_blob)
body.write(f"\r\n--{boundary}\r\nContent-Disposition: form-data; name=\"category\"\r\n\r\nCERT_CALIBRATION\r\n".encode())
body.write(f"--{boundary}\r\nContent-Disposition: form-data; name=\"caption\"\r\n\r\nCalibration Certificate\r\n--{boundary}--\r\n".encode())
print("cert upload:", req(f"/api/vbt/{rid}/photos", raw=body.getvalue(),
      ctype=f"multipart/form-data; boundary={boundary}", method="POST").status)

# 6. download the PDF (poll briefly — generation is async on some routes)
pdf = None
for attempt in range(10):
    try:
        with req(f"/api/vbt/{rid}/pdf") as r:
            pdf = r.read()
        if pdf[:4] == b"%PDF" and len(pdf) > 20000:
            break
    except Exception as e:
        pass
    time.sleep(1)
assert pdf and pdf[:4] == b"%PDF", "PDF generation failed"
open("/tmp/vbt-final.pdf", "wb").write(pdf)
print("PDF bytes:", len(pdf))

# 7. text checks
txt = subprocess.run(["pdftotext", "/tmp/vbt-final.pdf", "-"], capture_output=True, text=True).stdout
pages = txt.count("\f")
checks = {
    "construction custom value": "Vertical Cylindrical Tank with Cone Roof" in txt,
    "no 'Hours' label": "(Hours)" not in txt,
    "duration minutes label": "Duration of Test (Minutes)" in txt,
    "duration value w/ unit": "30 Minutes" in txt,
    "Drawing 1 heading": re.search(r"Drawing 1\b", txt) is not None,
    "Drawing 5 heading": re.search(r"Drawing 5\b", txt) is not None,
    "Drawing 6 (PDF file) heading": re.search(r"Drawing 6\b", txt) is not None,
    "Drawing 2 caption separate": bool(re.search(r"Drawing 2\s*\n\s*Tank Bottom Layout", txt)) or ("Tank Bottom Layout" in txt and "Drawing 2" in txt),
    "no merged heading-caption": "Drawing 2 – Tank Bottom Layout" not in txt,
    "activities section": "List of Inspection Activities" in txt,
    "ToC entry 8": "Tank Bottom Plate Drawing" in txt,
    "photos section": "Vacuum Box Test Photographs" in txt,
    "certificates": "Calibration Certificates" in txt,
}
# ToC page-number sanity: entry 8's page number on the ToC page
toc_page = txt.split("\f")[1]
m = re.search(r"8\.\s*Tank Bottom Plate Drawing\s*[\. ]*\s*(\d+)", toc_page)
checks["ToC has page number for 8"] = m is not None
if m:
    checks["ToC 8 page matches actual"] = f"Drawing 1" in txt.split("\f")[int(m.group(1)) - 1]
for k, v in checks.items():
    print(("✓" if v else "✗ FAIL"), k)
print("pages:", pages)

# 8. blank-page detection (chars per page — a blank page has ~0)
per_page = txt.split("\f")[:-1]
blanks = [i + 1 for i, p in enumerate(per_page) if len(p.strip()) < 3]
print("blank-ish pages (no text; drawing pages have headings so should be none):", blanks or "none")
print("RID:", rid)
sys.exit(0 if all(checks.values()) and not blanks else 1)
