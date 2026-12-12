#!/usr/bin/env python3
"""Cert/heading/speed verification fixture:
- employee + DPT report (8 photos, mixed captions)
- 2 equipment certs (PNG: one with caption, one without)
- 1 personnel cert (2-page PDF with caption) → exercises multi-page
  continuation + poppler raster cache
- caption edits via the new PATCH endpoint
- timed PDF downloads (employee, then admin) — first (generate) vs
  repeat (server cache) vs third (server cache)
State -> /tmp/cert-verify/state.json
"""
import json, io, http.cookiejar, urllib.request, urllib.error, time, os
from PIL import Image, ImageDraw

BASE = "http://localhost:3000"
OUT = "/tmp/cert-verify"
os.makedirs(OUT, exist_ok=True)

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

class Session:
    def __init__(self):
        self.jar = http.cookiejar.CookieJar()
        self.op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.jar), NoRedirect)
    def req(self, path, method="GET", body=None, raw=None, ctype=None):
        headers = {}
        tok = next((c.value for c in self.jar if c.name == "ira_session_v2"), None)
        if tok: headers["Authorization"] = f"Bearer {tok}"
        data = raw
        if body is not None:
            data = json.dumps(body).encode()
            headers["Content-Type"] = "application/json"
        elif ctype:
            headers["Content-Type"] = ctype
        r = urllib.request.Request(BASE + path, data=data, headers=headers, method=method)
        try: resp = self.op.open(r, timeout=600)
        except urllib.error.HTTPError as e: resp = e
        self.jar.extract_cookies(resp, r)
        payload = resp.read()
        try: parsed = json.loads(payload) if payload[:1] in (b"{", b"[") else None
        except Exception: parsed = None
        return resp.status, parsed, payload

def multipart(fields):
    bound = "certbound1234567890"
    buf = io.BytesIO()
    for name, value in fields:
        buf.write(f"--{bound}\r\n".encode())
        if isinstance(value, tuple):
            fn, content, ct = value
            buf.write(f'Content-Disposition: form-data; name="{name}"; filename="{fn}"\r\n'.encode())
            buf.write(f"Content-Type: {ct}\r\n\r\n".encode())
            buf.write(content)
            buf.write(b"\r\n")
        else:
            buf.write(f'Content-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode())
    buf.write(f"--{bound}--\r\n".encode())
    return buf.getvalue(), f"multipart/form-data; boundary={bound}"

def png(text, color, size=(900, 620)):
    im = Image.new("RGB", size, color)
    d = ImageDraw.Draw(im)
    d.rectangle([16, 16, size[0]-16, size[1]-16], outline="white", width=8)
    d.text((70, size[1]//2 - 10), text, fill="white")
    out = io.BytesIO(); im.save(out, "PNG")
    return out.getvalue()

def cert_pdf(text, pages=2):
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import A4
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    for p in range(pages):
        c.setFont("Helvetica-Bold", 22)
        c.drawCentredString(297, 620, "CERTIFICATE")
        c.setFont("Helvetica", 14)
        c.drawCentredString(297, 560, f"{text} — page {p+1}")
        c.line(120, 520, 475, 520)
        c.showPage()
    c.save()
    return buf.getvalue()

emp = Session()
admin = Session()

# 1. admin creates a fresh employee (per-run account), employee logs in
stamp = str(int(time.time()))
emp_email = f"cert-verify-{stamp}@inspections.demo"
st, _, _ = admin.req("/api/auth", "POST", {"email": "admin@inspections.demo", "password": "admin123"}); assert st == 200
st, b, _ = admin.req("/api/users", "POST", {
    "email": emp_email, "name": f"Cert Verify {stamp}", "password": "certemp123", "role": "EMPLOYEE",
})
if st not in (200, 201):
    raise SystemExit(f"employee create failed {st}: {b}")
st, _, _ = emp.req("/api/auth", "POST", {"email": emp_email, "password": "certemp123"}); assert st == 200
print("employee logged in:", emp_email)

# 2. report on the existing demo client/plant (employee-owned)
CLIENT_ID = "cmvw1lela0003q29ltygr65p7"   # Aarti Industries Ltd (has mapped logo)
PLANT_ID = "cmvw1lelb0005q29lqzdy5k9l"    # Vapi Plant
report = {
    "reportType": "PIPELINE_DPT", "reportNumber": f"CERT-VERIFY-{stamp}", "title": "Cert Verify Report",
    "clientId": CLIENT_ID, "plantId": PLANT_ID, "location": "Vapi Plant", "inspectionDate": "2026-11-24",
    "generalInformation": "Cert/heading/speed verification report.",
    "inspectionDescription": "Visual and dye penetrant examination of the selected weld joints was carried out during the day shift under normal ambient conditions. No relevant indications were observed at the time of inspection.",
    "siteObservationSummary": "Visual and dye penetrant examination of the selected weld joints was carried out during the day shift under normal ambient conditions. No relevant indications were observed at the time of inspection.",
    "results": "Accept — no relevant indications.",
    "conclusion": "Test conclusion for verification.",
    "status": "Draft",
}
st, b, _ = emp.req("/api/pipeline-inspections", "POST", report); assert st in (200, 201), b
rid = b["id"]
print("report:", rid)

# 3. photos: 8, odd with caption / even without
for i in range(1, 9):
    body, ct = multipart([
        ("file", (f"photo{i}.png", png(f"photo{i}", (60 + i * 20, 90, 160 - i * 12)), "image/png")),
        ("caption", f"Figure sample caption {i}" if i % 2 == 1 else ""),
    ])
    st, b, _ = emp.req(f"/api/pipeline-inspections/{rid}/photos", "POST", raw=body, ctype=ct)
    assert st in (200, 201), (st, b)

# 4. certificates: eq1 captioned, eq2 captionless, personnel 2-page PDF captioned
body, ct = multipart([
    ("file", ("UFD_Calibration_2026.png", png("UFD CALIBRATION", (20, 60, 120)), "image/png")),
    ("category", "EQUIPMENT"), ("title", "UFD Calibration 2026"),
    ("caption", "Calibration Certificate — Ultrasonic Flaw Detector"),
])
st, b, _ = emp.req(f"/api/pipeline-inspections/{rid}/certificates", "POST", raw=body, ctype=ct)
assert st in (200, 201), (st, b)
eq1 = b["id"]

body, ct = multipart([
    ("file", ("yoke_calibration_scan.png", png("YOKE CALIBRATION", (120, 40, 20)), "image/png")),
    ("category", "EQUIPMENT"), ("title", "Yoke Calibration 2026"),
])
st, b, _ = emp.req(f"/api/pipeline-inspections/{rid}/certificates", "POST", raw=body, ctype=ct)
assert st in (200, 201), (st, b)
eq2 = b["id"]

body, ct = multipart([
    ("file", ("kumar_ndt2_certificate.pdf", cert_pdf("NDT LEVEL 2 — R. KUMAR"), "application/pdf")),
    ("category", "PERSONNEL"), ("title", "NDT Level 2 — Kumar"),
    ("caption", "NDT Level 2 Certificate — R. Kumar (RT/UT/PT)"),
])
st, b, _ = emp.req(f"/api/pipeline-inspections/{rid}/certificates", "POST", raw=body, ctype=ct)
assert st in (200, 201), (st, b)
per1 = b["id"]
print("certificates uploaded:", eq1, eq2, per1)

# 5. PATCH the captionless equipment cert to a real caption, then PATCH it
#    back to empty — verifies the edit endpoint both ways.
st, b, _ = emp.req(f"/api/pipeline-inspections/{rid}/certificates/{eq2}", "PATCH",
                   {"caption": "Temp caption"}); assert st == 200, (st, b)
st, b, _ = emp.req(f"/api/pipeline-inspections/{rid}/certificates/{eq2}", "PATCH",
                   {"caption": ""}); assert st == 200 and b["caption"] is None, (st, b)
print("PATCH caption edit ✓ (set + cleared)")

# 6. timed downloads: first (generate) / second (server cache) / third
times = []
for n in (1, 2, 3):
    t0 = time.time()
    st, _, payload = emp.req(f"/api/pipeline-inspections/{rid}/pdf")
    dt = time.time() - t0
    assert st == 200 and payload[:4] == b"%PDF", (st, payload[:40])
    times.append(round(dt, 2))
    if n == 1:
        open(f"{OUT}/employee-1.pdf", "wb").write(payload)
print("employee download times (s): first", times[0], "| cached", times[1], "| cached", times[2])

# 7. admin download (same cached bytes)
t0 = time.time()
st, _, payload2 = admin.req(f"/api/pipeline-inspections/{rid}/pdf")
dt = time.time() - t0
assert st == 200 and payload2[:4] == b"%PDF"
print(f"admin download (server cache): {round(dt,2)}s")
open(f"{OUT}/admin.pdf", "wb").write(payload2)

json.dump({"emp_email": emp_email, "emp_pass": "certemp123", "rid": rid,
           "certs": {"eq1": eq1, "eq2": eq2, "per1": per1}, "times": times},
          open(f"{OUT}/state.json", "w"))
print("state saved")
