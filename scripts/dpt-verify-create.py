#!/usr/bin/env python3
"""Create representative Piping/Vessel/Tank DPT test reports with photos,
captions, Other-weld-type rows and \n\n\\n-prefixed descriptions; download
their PDFs as EMPLOYEE and as ADMIN for visual verification."""
import io
import json
import http.cookiejar
import urllib.request
import urllib.error
from PIL import Image, ImageDraw

BASE = "http://localhost:3000"

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

class Session:
    def __init__(self):
        self.jar = http.cookiejar.CookieJar()
        self.op = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(self.jar), NoRedirect())

    def req(self, path, method="GET", body=None, raw=None, ctype=None):
        headers = {}
        tok = None
        for c in self.jar:
            if c.name == "ira_session_v2":
                tok = c.value
        if tok:
            headers["Authorization"] = f"Bearer {tok}"
        data = None
        if raw is not None:
            data = raw
            headers["Content-Type"] = ctype
        elif body is not None:
            data = json.dumps(body).encode()
            headers["Content-Type"] = "application/json"
        r = urllib.request.Request(BASE + path, data=data, headers=headers, method=method)
        try:
            resp = self.op.open(r, timeout=300)
        except urllib.error.HTTPError as e:
            resp = e
        self.jar.extract_cookies(resp, r)
        payload = resp.read()
        try:
            parsed = json.loads(payload) if payload[:1] in (b"{", b"[") else None
        except Exception:
            parsed = None
        return (resp.status, parsed, payload)

def multipart(fields):
    bound = "testbound1234567890"
    buf = io.BytesIO()
    for name, value in fields:
        buf.write(f"--{bound}\r\n".encode())
        if isinstance(value, tuple):  # file field: (filename, content, ctype)
            fn, content, ct = value
            buf.write(f'Content-Disposition: form-data; name="{name}"; filename="{fn}"\r\n'.encode())
            buf.write(f"Content-Type: {ct}\r\n\r\n".encode())
            buf.write(content)
            buf.write(b"\r\n")
        else:
            buf.write(f'Content-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode())
    buf.write(f"--{bound}--\r\n".encode())
    return buf.getvalue(), f"multipart/form-data; boundary={bound}"

def test_png(text, color):
    im = Image.new("RGB", (640, 420), color)
    d = ImageDraw.Draw(im)
    d.rectangle([20, 20, 620, 400], outline="white", width=6)
    d.text((60, 190), text, fill="white")
    out = io.BytesIO()
    im.save(out, "PNG")
    return out.getvalue()

admin = Session()
st, b, _ = admin.req("/api/auth", "POST", {"email": "admin@inspections.demo", "password": "admin123"})
assert st == 200, b
print("admin logged in")

# fresh employee for the Employee-side test
import random
emp_email = f"dpt-verify-{random.randint(1000,9999)}@inspections.demo"
st, b, _ = admin.req("/api/users", "POST", {
    "email": emp_email, "name": "DPT Verify Emp", "password": "dptemp123", "role": "EMPLOYEE",
})
assert st in (200, 201), b
emp = Session()
st, b, _ = emp.req("/api/auth", "POST", {"email": emp_email, "password": "dptemp123"})
assert st == 200, b
EMP_ID = b["id"]
print("employee logged in:", emp_email, EMP_ID)

RT1_LEADING_BLANKS = ('RT1:{"segs":[{"t":"\\n\\n\\n"},{"t":"Visual and dye penetrant examination of the '
                      'selected weld joints was carried out during the day shift under normal ambient '
                      'conditions. No relevant indications were observed at the time of inspection."}]}')

CLIENT_ID = "cmvw1lela0003q29ltygr65p7"   # Aarti Industries Ltd (has mapped logo)
PLANT_ID = "cmvw1lelb0005q29lqzdy5k9l"    # Vapi Plant (belongs to that client)

def make_report(sess, report_type, extra, num):
    body = {
        "reportType": report_type,
        "clientId": CLIENT_ID,
        "plantId": PLANT_ID,
        "reportNumber": num,
        "location": "Vapi Plant",
        "inspectionDate": "2026-11-24",
        "inspectionDescription": RT1_LEADING_BLANKS,
        "siteObservationSummary": RT1_LEADING_BLANKS,
        "results": RT1_LEADING_BLANKS,
        "conclusion": "Test conclusion for PDF verification.",
        **extra,
    }
    st, b, _ = sess.req("/api/pipeline-inspections", "POST", body)
    assert st in (200, 201), (report_type, b)
    rid = b["id"]
    print(f"created {report_type}: {rid} ({b.get('reportNumber')})")
    return rid

def add_obs(sess, rid, **fields):
    st, b, _ = sess.req(f"/api/pipeline-inspections/{rid}/dpt-observations", "POST", fields)
    assert st in (200, 201), b
    return b

def add_photo(sess, rid, fn, color, caption):
    content = test_png(fn, color)
    body, ct = multipart([
        ("file", (fn, content, "image/png")),
        ("caption", caption),
    ])
    st, b, _ = sess.req(f"/api/pipeline-inspections/{rid}/photos", "POST", raw=body, ctype=ct)
    assert st in (200, 201), (st, b if isinstance(b, dict) else b[:200])
    return b

def add_primary(sess, rid, fn, color):
    content = test_png(fn, color)
    body, ct = multipart([("file", (fn, content, "image/png"))])
    st, b, _ = sess.req(f"/api/pipeline-inspections/{rid}/primary-photo", "POST", raw=body, ctype=ct)
    assert st in (200, 201), (st, b if isinstance(b, dict) else b[:200])
    return b

def download_pdf(sess, rid, out):
    st, b, payload = sess.req(f"/api/pipeline-inspections/{rid}/pdf")
    assert st == 200, (st, b if isinstance(b, dict) else b[:200])
    assert payload[:4] == b"%PDF", payload[:20]
    open(out, "wb").write(payload)
    print(f"PDF saved: {out} ({len(payload)//1024} KB)")
    return out

reports = {}

# ── PIPING DPT (employee-created) ──
rid = make_report(emp, "PIPELINE_DPT", num="DPT-VERIFY-01", extra={
    "pipelineDescription": "Process line weld joints — DPT verification",
})
add_obs(emp, rid, description="Elbow E-03 weld", weldType="Butt Weld",
        weldDimension="150", indicationType="No Indication", indicationSize="Nil",
        observationResult="Accept — no relevant indications")
add_obs(emp, rid, description="Nozzle N6 weld", weldType="Other", customWeldType="Nozzle Set-In Weld",
        weldDimension="150 mm", indicationType="Rounded Indication", indicationSize="2.5",
        observationResult="Accept — indication within limits")
add_primary(emp, rid, "primary.png", (230, 120, 40))
add_photo(emp, rid, "photo1.png", (40, 90, 160), "Weld joint E-03 after DPT — clean surface")
add_photo(emp, rid, "photo2.png", (40, 130, 60), "Developer application on nozzle N6")
add_photo(emp, rid, "photo3.png", (140, 40, 120), "")
reports["piping"] = rid
download_pdf(emp, rid, "/tmp/dpt-verify/piping-employee.pdf")
download_pdf(admin, rid, "/tmp/dpt-verify/piping-admin.pdf")

# ── VESSEL DPT (admin-created) ──
rid = make_report(admin, "VESSEL_DPT", num="DPT-VERIFY-02", extra={
    "vesselDescription": "Reactor vessel DPT verification",
})
add_obs(admin, rid, description="Shell seam weld S-2", weldType="Fillet Weld",
        weldDimension="600", indicationType="No Indication", indicationSize="Nil",
        observationResult="Accept")
add_obs(admin, rid, description="Nozzle weld", weldType="Other", customWeldType="Set-On Nozzle Weld",
        weldDimension="300 mm", indicationType="Linear Indication", indicationSize="1.8",
        observationResult="Accept — grind and re-check")
add_photo(admin, rid, "vessel1.png", (160, 100, 30), "Vessel shell weld after DPT")
add_photo(admin, rid, "vessel2.png", (60, 60, 140), "Indication marking on nozzle weld")
reports["vessel"] = rid
download_pdf(admin, rid, "/tmp/dpt-verify/vessel-admin.pdf")

# ── TANK DPT (admin-created) ──
rid = make_report(admin, "TANK_DPT", num="DPT-VERIFY-03", extra={
    "tankDescription": "Storage tank floor plate DPT verification",
})
st, b, payload = admin.req(f"/api/pipeline-inspections/{rid}", "PUT", {
    "tdptObservationRows": json.dumps([
        {"partDetails": "Floor plate FP-1", "idNo": "FP-1", "weldType": "Butt Weld",
         "customWeldType": "", "weldDimension": "12", "indicationType": "No Indication",
         "indicationSize": "Nil", "observationResult": "Accept"},
        {"partDetails": "Shell-to-bottom weld", "idNo": "SB-1", "weldType": "Other",
         "customWeldType": "Lap Weld", "weldDimension": "8 mm", "indicationType": "Rounded Indication",
         "indicationSize": "1.2", "observationResult": "Accept — repair verified"},
    ]),
})
assert st == 200, (st, b if isinstance(b, dict) else b[:300])
add_photo(admin, rid, "tank1.png", (30, 110, 110), "Tank floor weld after DPT")
reports["tank"] = rid
download_pdf(admin, rid, "/tmp/dpt-verify/tank-admin.pdf")

# also regenerate the EXISTING report 09 (zebra text) to verify the
# description-spacing fix on real user data (download only — no data change)
st, b, _ = admin.req("/api/pipeline-inspections")
if st == 200:
    items = b if isinstance(b, list) else b.get("items") or b.get("reports") or []
    for it in items:
        if it.get("reportNumber") == "09" and it.get("reportType") == "PIPELINE_DPT":
            try:
                download_pdf(admin, it["id"], "/tmp/dpt-verify/report09.pdf")
            except Exception as e:
                print("report09 download note:", e)
            break

import os
os.makedirs("/tmp/dpt-verify", exist_ok=True)
json.dump({"emp_email": emp_email, "reports": reports}, open("/tmp/dpt-verify/state.json", "w"))
print("STATE:", json.dumps({"emp_email": emp_email, "reports": reports}))
