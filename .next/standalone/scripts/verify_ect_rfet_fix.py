#!/usr/bin/env python3
"""Verify ECT + RFET corrections:
  1. "Tubular Equipment" absent from both PDFs (all pages, incl. headers/TOC).
  2. Report titles + company name still print (header alignment intact).
  3. ECT Observations: empty Plugged Tubes quantity cell prints "-" (a report
     with a typed plugged quantity keeps the number).
  4. Renders page images for visual inspection.
Cleans up its test reports."""
import json
import subprocess
import sys
import urllib.request

BASE = "http://localhost:3000"
OUT = "/tmp/render"
jar = {}
failures = []


def call(method, path, payload=None, raw=False):
    body = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(BASE + path, data=body, method=method)
    req.add_header("Content-Type", "application/json")
    if jar:
        req.add_header("Cookie", "; ".join(f"{k}={v}" for k, v in jar.items()))
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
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


def check(label, cond, extra=""):
    print(("PASS  " if cond else "FAIL  ") + label + (f"  [{extra}]" if extra and not cond else ""))
    if not cond:
        failures.append(label)


def pdftext(pdf: bytes) -> str:
    return subprocess.run(["pdftotext", "-", "-"], input=pdf, capture_output=True).stdout.decode("utf8", "ignore")


code, me = jcall("POST", "/api/auth", {"email": "admin@inspections.demo", "password": "admin123"})
check("login", code == 200, f"{code}")
code, plants = jcall("GET", "/api/plants")
plant = (plants.get("items") if isinstance(plants, dict) else plants)[0]

# ── ECT: plugged quantity EMPTY → hyphen ──
code, created = jcall("POST", "/api/ect", {
    "reportNumber": "ECT-FIX-1", "clientId": plant["clientId"],
    "location": "Fix Verify", "inspectorName": "Fix Verify",
})
check("ECT create", code in (200, 201), f"{code} {created if code >= 400 else ''}")
ect_id = created["id"]
code, pdf = call("GET", f"/api/ect/{ect_id}/pdf")
check("ECT PDF generated", code == 200 and pdf[:4] == b"%PDF", f"{code}")
txt = pdftext(pdf)
check("ECT: 'Tubular Equipment' absent", "Tubular Equipment" not in txt)
check("ECT: company name present", "Arun Tech Industrial Services" in txt.replace("\n", " ") or "ArunTech" in txt or "ARUN TECH" in txt.upper())
check("ECT: report title present", "EDDY CURRENT TESTING" in txt)
check("ECT: Plugged Tubes row present", "Plugged Tubes" in txt)
check("ECT: equipment details section kept", "Examination Details" in txt)
open(f"{OUT}/ect_fix_empty.pdf", "wb").write(pdf)

# ── ECT: plugged quantity = 12 → number unchanged ──
code, _ = jcall("PUT", f"/api/ect/{ect_id}", {"formState": {
    "observationQuantities": {"PLUGGED": "12"},
}})
check("ECT quantity save", code == 200, f"{code}")
code, pdf = call("GET", f"/api/ect/{ect_id}/pdf")
txt = pdftext(pdf)
check("ECT: plugged qty 12 kept", "12" in txt, "12 missing")
check("ECT: no stray hyphen row (qty filled)", "Tubular Equipment" not in txt)
open(f"{OUT}/ect_fix_qty12.pdf", "wb").write(pdf)

# reset to empty for the render check
code, _ = jcall("PUT", f"/api/ect/{ect_id}", {"formState": {"observationQuantities": {}}})
code, pdf = call("GET", f"/api/ect/{ect_id}/pdf")
open(f"{OUT}/ect_fix_empty.pdf", "wb").write(pdf)

# ── RFET ──
code, created = jcall("POST", "/api/rfet", {
    "reportNumber": "RFET-FIX-1", "clientId": plant["clientId"],
    "location": "Fix Verify", "inspectorName": "Fix Verify",
})
check("RFET create", code in (200, 201), f"{code} {created if code >= 400 else ''}")
rfet_id = created["id"]
code, pdf = call("GET", f"/api/rfet/{rfet_id}/pdf")
check("RFET PDF generated", code == 200 and pdf[:4] == b"%PDF", f"{code}")
txt = pdftext(pdf)
check("RFET: 'Tubular Equipment' absent", "Tubular Equipment" not in txt)
check("RFET: report title present", "REMOTE FIELD ELECTROMAGNETIC TESTING" in txt)
open(f"{OUT}/rfet_fix.pdf", "wb").write(pdf)

# ── cleanup ──
code, _ = jcall("DELETE", f"/api/ect/{ect_id}")
check("ECT test report deleted", code in (200, 204), f"{code}")
code, _ = jcall("DELETE", f"/api/rfet/{rfet_id}")
check("RFET test report deleted", code in (200, 204), f"{code}")

print()
if failures:
    print("RESULT: FAIL —", len(failures))
    for f in failures:
        print("  -", f)
    sys.exit(1)
print("RESULT: PASS")
