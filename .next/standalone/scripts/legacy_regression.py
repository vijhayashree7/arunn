#!/usr/bin/env python3
"""Regression: non-DPT report (PIPELINE_VISUAL) must keep the LEGACY
certificate rendering. Verifies via pdftotext page-by-page, no rendering."""
import json, os, time, http.cookiejar, urllib.request, urllib.error, uuid, subprocess

BASE = "http://localhost:3000"
OUT = "/tmp/dpt-test"
ASSETS = OUT + "/assets"

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

jar = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar), NoRedirect)

def req(path, method="GET", body=None, raw=None, raw_filename=None, raw_mime=None):
    headers = {}
    tok = next((c.value for c in jar if c.name == "ira_session_v2"), None)
    if tok: headers["Authorization"] = f"Bearer {tok}"
    data = None
    if raw is not None:
        b = uuid.uuid4().hex
        parts = []
        for k, v in (body or {}).items():
            parts.append(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
        parts.append(f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="{raw_filename}"\r\n'
                     f'Content-Type: {raw_mime}\r\n\r\n'.encode() + raw + b"\r\n")
        parts.append(f"--{b}--\r\n".encode())
        data = b"".join(parts); headers["Content-Type"] = f"multipart/form-data; boundary={b}"
    elif body is not None:
        data = json.dumps(body).encode(); headers["Content-Type"] = "application/json"
    r = urllib.request.Request(BASE + path, data=data, headers=headers, method=method)
    try: resp = op.open(r, timeout=600)
    except urllib.error.HTTPError as e: resp = e
    jar.extract_cookies(resp, r)
    return resp.status, resp.read()

st, _ = req("/api/auth", "POST", {"email": "admin@inspections.demo", "password": "admin123"})
assert st == 200
CLIENT_ID = "cmvw1lemr002jq29lc45cm5sb"
PLANT_ID = json.load(open(f"{OUT}/state.json"))  # reuse ids logic below
st, body = req("/api/clients")
clients = json.loads(body)
clients = clients if isinstance(clients, list) else next(v for v in clients.values() if isinstance(v, list))
PLANT_ID = next(c for c in clients if c["id"] == CLIENT_ID)["plants"][0]["id"]

stamp = str(int(time.time()))
st, body = req("/api/pipeline-inspections", "POST", {
    "reportType": "PIPELINE_VISUAL",
    "reportNumber": f"LEGACY-REG-{stamp}",
    "title": "Legacy cert regression",
    "clientId": CLIENT_ID, "plantId": PLANT_ID,
    "inspectionDate": "2026-11-24",
    "generalInformation": "Non-DPT regression check.",
    "status": "Draft",
})
rid = json.loads(body)["id"]
print("legacy report:", rid)

def up(fname, cat, title, caption=""):
    mime = "application/pdf" if fname.endswith(".pdf") else "image/png"
    st, body = req(f"/api/pipeline-inspections/{rid}/certificates", "POST", raw=open(f"{ASSETS}/{fname}", "rb").read(),
        raw_filename=fname, raw_mime=mime, body={"category": cat, "title": title, "caption": caption})
    assert st in (200, 201), (st, body)

up("eq1.png", "EQUIPMENT", "Visual cal cert", "Calibration certificate")
up("p1.png", "PERSONNEL", "NDT Level 2 — visual", "Personnel certificate")

st, payload = req(f"/api/pipeline-inspections/{rid}/pdf")
assert st == 200 and payload[:4] == b"%PDF"
open(f"{OUT}/LEGACY.pdf", "wb").write(payload)
print(f"LEGACY PDF {len(payload)} bytes")

# page-by-page text check
txt = subprocess.run(["pdftotext", "-layout", f"{OUT}/LEGACY.pdf", "-"], capture_output=True, text=True).stdout
pages = txt.split("\f")
hits = {}
for i, p in enumerate(pages, 1):
    if "Certification" in p: hits.setdefault("main-heading-page", i)
    if "Instrument Calibration (" in p: hits.setdefault("equip-counted-heading", (i, [l.strip() for l in p.split("\n") if "Instrument Calibration (" in l][0]))
    if "Inspector Certificates (" in p: hits.setdefault("personnel-counted-heading", (i, [l.strip() for l in p.split("\n") if "Inspector Certificates (" in l][0]))
    if "EQ CERT 1" in p: hits.setdefault("eq-cert-page", i)
    if "NDT L2 CERT A" in p: hits.setdefault("p-cert-page", i)
print(json.dumps(hits, indent=1))
json.dump({"legacy_rid": rid}, open(f"{OUT}/legacy_state.json", "w"))
checks = [
    hits.get("equip-counted-heading") and hits.get("personnel-counted-heading"),  # bracketed counts KEPT
    hits.get("eq-cert-page") != hits.get("p-cert-page"),                          # sections on SEPARATE pages
    hits.get("main-heading-page") == hits.get("eq-cert-page"),                    # main heading with first section
]
print("LEGACY REGRESSION:", "PASS" if all(checks) else f"FAIL {checks}")
