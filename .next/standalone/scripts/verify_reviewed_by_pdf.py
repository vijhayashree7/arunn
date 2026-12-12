#!/usr/bin/env python3
"""Pipeline PDF: confirm the fixed Reviewed By prints in the front-page
sign-off block of a Piping report."""
import json
import subprocess
import urllib.request

BASE = "http://localhost:3000"
FIXED_NAME = "M.Dharmaraj"
FIXED_DESG = "ASNT NDT-ECT-Level-3"
jar = {}


def call(method, path, payload=None, raw=False):
    body = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(BASE + path, data=body, method=method)
    req.add_header("Content-Type", "application/json")
    if jar:
        req.add_header("Cookie", "; ".join(f"{k}={v}" for k, v in jar.items()))
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            for c in r.headers.get_all("Set-Cookie") or []:
                kv = c.split(";", 1)[0]
                if "=" in kv:
                    k, v = kv.split("=", 1)
                    jar[k] = v
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def jcall(method, path, payload=None):
    code, data = call(method, path, payload)
    try:
        return code, json.loads(data)
    except Exception:
        return code, data


ok = True
code, me = jcall("POST", "/api/auth", {"email": "admin@inspections.demo", "password": "admin123"})
code, plants = jcall("GET", "/api/plants")
plant = (plants.get("items") if isinstance(plants, dict) else plants)[0]
code, created = jcall("POST", "/api/pipeline-inspections", {
    "reportNumber": "RB-PDF-PIPING",
    "reportType": "PIPING",
    "clientId": plant["clientId"],
    "plantId": plant["id"],
    "inspectorName": "RB Verify",
})
print("create:", code)
if code not in (200, 201):
    raise SystemExit(1)
pid = created["id"]
code, upd = jcall("PUT", f"/api/pipeline-inspections/{pid}", {
    "secondReviewedByName": "WRONG-REVIEWER-XY",
    "secondReviewedByDesignation": "WRONG-DESIGNATION-XY",
})
code, pdf = call("GET", f"/api/pipeline-inspections/{pid}/pdf")
pdf_ok = code == 200 and pdf[:4] == b"%PDF"
print("pdf:", code, len(pdf), "bytes")
txt = subprocess.run(["pdftotext", "-", "-"], input=pdf, capture_output=True).stdout.decode("utf8", "ignore")
print("PASS" if (pdf_ok and FIXED_NAME in txt and FIXED_DESG in txt and "WRONG-REVIEWER-XY" not in txt)
      else "FAIL", "— pipeline PDF reviewed-by")
code, _ = jcall("DELETE", f"/api/pipeline-inspections/{pid}")
print("cleanup delete:", code)
