#!/usr/bin/env python3
"""MPT verification: Piping MPT + Vessel MPT + Tank MPT.
For each type (employee-owned): 7 photos (odd captioned / even blank),
2 equipment certs (captioned PNG + captionless PNG), 1 personnel captioned
PNG. Timed PDF downloads (generate + cached repeat), then admin download.
State -> /tmp/mpt-verify/state.json
"""
import json, io, http.cookiejar, urllib.request, urllib.error, time, os
from PIL import Image, ImageDraw

BASE = "http://localhost:3000"
OUT = "/tmp/mpt-verify"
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
    bound = "mptbound1234567890"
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

CLIENT_ID = "cmvw1lela0003q29ltygr65p7"   # Aarti Industries Ltd
PLANT_ID = "cmvw1lelb0005q29lqzdy5k9l"    # Vapi Plant
stamp = str(int(time.time()))

admin = Session()
st, _, _ = admin.req("/api/auth", "POST", {"email": "admin@inspections.demo", "password": "admin123"}); assert st == 200

emp_email = f"mpt-verify-{stamp}@inspections.demo"
st, b, _ = admin.req("/api/users", "POST", {
    "email": emp_email, "name": f"MPT Verify {stamp}", "password": "mptemp123", "role": "EMPLOYEE",
})
assert st in (200, 201), b
emp = Session()
st, _, _ = emp.req("/api/auth", "POST", {"email": emp_email, "password": "mptemp123"}); assert st == 200
print("employee logged in:", emp_email)

MPT_FIELDS = {
    "mptMethod": "Dry Continuous",
    "typeOfCurrent": "AC Yoke",
    "mptStandard": "ASME Sec VIII Div 1 App-7",
    "mptSurfaceCondition": "Clean, dry, free of oil and scale",
    "mptScope": "Selected weld joints and attachments",
    "tmptMethod": "Dry Continuous",
    "tmptTypeOfCurrent": "AC Yoke",
}
results = {}
for rtype in ("PIPELINE_MPT", "VESSEL_MPT", "TANK_MPT"):
    tag = rtype.replace("_", "-").lower()
    report = {
        "reportType": rtype, "reportNumber": f"MPT-VERIFY-{rtype}-{stamp}",
        "title": "MPT Verify Report", "clientId": CLIENT_ID, "plantId": PLANT_ID,
        "location": "Vapi Plant", "inspectionDate": "2026-11-24",
        "generalInformation": f"MPT verification report ({rtype}).",
        "inspectionDescription": "Magnetic particle examination of the selected weld joints was carried out during the day shift. No relevant indications were observed.",
        "siteObservationSummary": "Magnetic particle examination of the selected weld joints was carried out during the day shift. No relevant indications were observed.",
        "results": "Accept — no relevant indications.",
        "conclusion": "Test conclusion for MPT verification.",
        "status": "Draft",
        **MPT_FIELDS,
    }
    st, b, _ = emp.req("/api/pipeline-inspections", "POST", report)
    assert st in (200, 201), (rtype, st, b)
    rid = b["id"]
    print(f"\n=== {rtype}: {rid}")

    for i in range(1, 8):
        body, ct = multipart([
            ("file", (f"{tag}-photo{i}.png", png(f"{tag} photo{i}", (60 + i * 20, 90, 160 - i * 12)), "image/png")),
            ("caption", f"MPT figure caption {i}" if i % 2 == 1 else ""),
        ])
        st, b, _ = emp.req(f"/api/pipeline-inspections/{rid}/photos", "POST", raw=body, ctype=ct)
        assert st in (200, 201), (rtype, st, b)

    body, ct = multipart([
        ("file", (f"{tag}_yoke_calibration.png", png("MPT YOKE CALIBRATION", (20, 60, 120)), "image/png")),
        ("category", "EQUIPMENT"), ("title", "Yoke Calibration 2026"),
        ("caption", "Calibration Certificate — Magnetic Yoke"),
    ])
    st, b, _ = emp.req(f"/api/pipeline-inspections/{rid}/certificates", "POST", raw=body, ctype=ct)
    assert st in (200, 201), (rtype, st, b)
    body, ct = multipart([
        ("file", (f"{tag}_uncaptioned_cert.png", png("UNCAPTIONED CERT", (120, 40, 20)), "image/png")),
        ("category", "EQUIPMENT"), ("title", "Uncaptioned Cert"),
    ])
    st, b, _ = emp.req(f"/api/pipeline-inspections/{rid}/certificates", "POST", raw=body, ctype=ct)
    assert st in (200, 201), (rtype, st, b)
    body, ct = multipart([
        ("file", (f"{tag}_ndt2_cert.png", png("NDT LEVEL 2", (90, 30, 90)), "image/png")),
        ("category", "PERSONNEL"), ("title", "NDT Level 2 — Kumar"),
        ("caption", "NDT Level 2 Certificate — R. Kumar (MT)"),
    ])
    st, b, _ = emp.req(f"/api/pipeline-inspections/{rid}/certificates", "POST", raw=body, ctype=ct)
    assert st in (200, 201), (rtype, st, b)

    times = []
    for n in (1, 2):
        t0 = time.time()
        st, _, payload = emp.req(f"/api/pipeline-inspections/{rid}/pdf")
        dt = time.time() - t0
        assert st == 200 and payload[:4] == b"%PDF", (rtype, st)
        times.append(round(dt, 2))
        open(f"{OUT}/{tag}-{n}.pdf", "wb").write(payload)
    print(f"employee download: first {times[0]}s | cached {times[1]}s")

    t0 = time.time()
    st, _, payload = admin.req(f"/api/pipeline-inspections/{rid}/pdf")
    assert st == 200
    print(f"admin download (server cache): {round(time.time()-t0,2)}s")
    results[rtype] = {"rid": rid, "times": times}

json.dump({"emp_email": emp_email, "emp_pass": "mptemp123",
           "stamp": stamp, "results": results}, open(f"{OUT}/state.json", "w"))
print("\nstate saved")
