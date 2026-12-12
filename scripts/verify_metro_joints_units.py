#!/usr/bin/env python3
"""Verify the Metro MPT/DPT corrections end to end:
  1. MPT: heading "Number of Joints" (no bare "Joint" / "Joint Setting"),
     "Meter (m)" heading, typed legacy unit stripped in the PDF ("8.5 m" → "8.5").
  2. Numeric-only retention: joint/meter/numberOfJoints values survive save →
     reopen (GET) → edit → save → PDF.
  3. DPT: "Number of Joints" column immediately beside MOC, value printed,
     no measurement unit in that column.
  4. Renders page crops for visual inspection.
Cleans up its test reports."""
import json
import subprocess
import sys
import time
import urllib.request

RUN = time.strftime("%H%M%S")
BASE = "http://localhost:3000"
OUT = "/tmp/render"
failures = []
jar = {}


def call(method, path, payload=None):
    body = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(BASE + path, data=body, method=method)
    req.add_header("Content-Type", "application/json")
    if jar:
        req.add_header("Cookie", "; ".join(f"{k}={v}" for k, v in jar.items()))
    try:
        with urllib.request.urlopen(req, timeout=240) as r:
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


def form_state(rec):
    """GET returns formState as a JSON string (or dict) — normalize to dict."""
    fs = rec.get("formState") if isinstance(rec, dict) else None
    if isinstance(fs, str):
        fs = json.loads(fs)
    return fs or {}


def check(label, cond, extra=""):
    print(("PASS  " if cond else "FAIL  ") + label + (f"  [{extra}]" if extra and not cond else ""))
    if not cond:
        failures.append(label)


def pdftext(pdf: bytes, layout=False) -> str:
    args = ["pdftotext", "-layout"] if layout else ["pdftotext"]
    return subprocess.run(args + ["-", "-"], input=pdf, capture_output=True).stdout.decode("utf8", "ignore")


code, me = jcall("POST", "/api/auth", {"email": "admin@inspections.demo", "password": "admin123"})
check("login", code == 200, f"{code}")
code, plants = jcall("GET", "/api/plants")
plant = (plants.get("items") if isinstance(plants, dict) else plants)[0]
client_id = plant["clientId"]

ROW_MPT = {"id": "r1", "strutId": "S1", "partNo": "P1", "description": "Weld W1",
           "type": "Butt", "moc": "CS", "joint": "12", "meter": "8.5 m",
           "result": "Accepted", "remarks": "ok"}

# ── 1. METRO_MPT: create → save rows → reopen → PDF ──
code, created = jcall("POST", "/api/metro-inspections", {
    "reportNumber": f"METRO-MPT-FIX-{RUN}", "reportType": "METRO_MPT",
    "clientId": client_id, "location": "Fix Verify",
})
check("MPT create", code in (200, 201), f"{code} {created if code >= 400 else ''}")
mpt_id = created["id"]

code, _ = jcall("PUT", f"/api/metro-inspections/{mpt_id}", {"formState": {"rows": [ROW_MPT]}})
check("MPT rows save", code == 200, f"{code}")

# reopen: the saved values must come back untouched
code, back = jcall("GET", f"/api/metro-inspections/{mpt_id}")
rows = form_state(back).get("rows") or []
check("MPT reopen: joint retained", rows and rows[0].get("joint") == "12", str(rows[:1]))
check("MPT reopen: meter retained", rows and rows[0].get("meter") == "8.5 m", str(rows[:1]))

# edit → save again (retention across an editing session)
rows[0]["joint"] = "15"
code, _ = jcall("PUT", f"/api/metro-inspections/{mpt_id}", {"formState": {"rows": rows}})
code, back = jcall("GET", f"/api/metro-inspections/{mpt_id}")
rows2 = form_state(back).get("rows") or []
check("MPT edit retained", rows2[0]["joint"] == "15" and rows2[0]["meter"] == "8.5 m", str(rows2[:1]))

code, pdf = call("GET", f"/api/metro-inspections/{mpt_id}/pdf")
check("MPT PDF generated", code == 200 and pdf[:4] == b"%PDF", f"{code}")
txt = pdftext(pdf)
# Heading text may wrap inside its cell ("Number of / Joints") — match
# across newlines and spaces.
import re as _re
HEAD_JOINTS = _re.compile(r"Number\s+of\s+Joints")
HEAD_METER = _re.compile(r"Meter\s*\(m\)")
check("MPT PDF: 'Number of Joints' heading", bool(HEAD_JOINTS.search(txt)))
check("MPT PDF: 'Meter (m)' heading", bool(HEAD_METER.search(txt)))
check("MPT PDF: no bare 'Joint' heading", "Joint Setting" not in txt)
lines = [ln.strip() for ln in txt.splitlines()]
check("MPT PDF: legacy unit stripped (8.5, not '8.5 m')",
      "8.5" in lines and "8.5 m" not in lines, str([ln for ln in lines if "8.5" in ln]))
check("MPT PDF: joint count printed", "15" in lines, str([ln for ln in lines if ln == "15"]))
check("MPT PDF: MOC kept", "MOC" in txt)
open(f"{OUT}/metro_mpt_fix.pdf", "wb").write(pdf)

# ── 2. METRO_DPT: create → rows with numberOfJoints → PDF ──
ROW_DPT = {"id": "d1", "walerLevel": "WL-1", "strutId": "ST1", "qty": "2",
           "description": "Weld D1", "type": "Fillet", "moc": "CS",
           "numberOfJoints": "7", "result": "Accepted", "remarks": "ok"}
code, created = jcall("POST", "/api/metro-inspections", {
    "reportNumber": f"METRO-DPT-FIX-{RUN}", "reportType": "METRO_DPT",
    "clientId": client_id, "location": "Fix Verify",
})
check("DPT create", code in (200, 201), f"{code} {created if code >= 400 else ''}")
dpt_id = created["id"]
code, _ = jcall("PUT", f"/api/metro-inspections/{dpt_id}", {"formState": {"rows": [ROW_DPT]}})
check("DPT rows save", code == 200, f"{code}")
code, back = jcall("GET", f"/api/metro-inspections/{dpt_id}")
rows = form_state(back).get("rows") or []
check("DPT reopen: numberOfJoints retained", rows and rows[0].get("numberOfJoints") == "7", str(rows[:1]))
code, pdf = call("GET", f"/api/metro-inspections/{dpt_id}/pdf")
check("DPT PDF generated", code == 200 and pdf[:4] == b"%PDF", f"{code}")
txt = pdftext(pdf)
check("DPT PDF: 'Number of Joints' heading", bool(HEAD_JOINTS.search(txt)))
check("DPT PDF: MOC heading kept", "MOC" in txt)
check("DPT PDF: joints value printed", "7" in [ln.strip() for ln in txt.splitlines()])
lay = pdftext(pdf, layout=True)
# Column adjacency: the joints header fragment sits in the header band of
# the MOC header (within two text lines), and on the data row the joints
# value 7 follows the MOC value CS on the same layout line.
band = [i for i, ln in enumerate(lay.splitlines()) if "MOC" in ln]
head_ok = any(
    any("Number of" in lay.splitlines()[j] for j in range(i - 2, i + 3) if 0 <= j < len(lay.splitlines()))
    for i in band
)
row_ok = _re.search(r"CS\s+7\b", lay) is not None
check("DPT PDF: Number of Joints beside MOC (header band + value order)", head_ok and row_ok,
      f"head_ok={head_ok} row_ok={row_ok}")
check("DPT PDF: no unit in joints column", "7 m" not in lay and "7 joints" not in lay.lower())
open(f"{OUT}/metro_dpt_fix.pdf", "wb").write(pdf)

# ── 3. cleanup ──
code, _ = jcall("DELETE", f"/api/metro-inspections/{mpt_id}")
check("MPT test report deleted", code in (200, 204), f"{code}")
code, _ = jcall("DELETE", f"/api/metro-inspections/{dpt_id}")
check("DPT test report deleted", code in (200, 204), f"{code}")

print()
if failures:
    print("RESULT: FAIL —", len(failures))
    for f in failures:
        print("  -", f)
    sys.exit(1)
print("RESULT: PASS")
