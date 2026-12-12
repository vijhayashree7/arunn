#!/usr/bin/env python3
"""Generate the TV verification PDFs and run text-level layout checks."""
import json, subprocess, sys, http.cookiejar, urllib.request

BASE = "http://localhost:3000"
state = json.load(open("/tmp/dpt-test/tv_state.json"))

class NR(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

jar = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar), NR)

def req(p, m="GET", b=None):
    h = {}
    t = next((c.value for c in jar if c.name == "ira_session_v2"), None)
    if t: h["Authorization"] = f"Bearer {t}"
    d = json.dumps(b).encode() if b else None
    if d: h["Content-Type"] = "application/json"
    r = urllib.request.Request(BASE + p, data=d, headers=h, method=m)
    resp = op.open(r, timeout=600)
    jar.extract_cookies(resp, resp)
    return resp.status, resp.read()

req("/api/auth", "POST", {"email": "admin@inspections.demo", "password": "admin123"})

for label, rid in state.items():
    st, b = req(f"/api/pipeline-inspections/{rid}/pdf")
    path = f"/tmp/dpt-test/tv-{label}.pdf"
    open(path, "wb").write(b)
    print(f"[{label}] {st} {len(b)} bytes -> {path}")
    txt = subprocess.run(["pdftotext", "-layout", path, "-"],
                         capture_output=True, text=True).stdout
    pages = txt.split("\f")
    print(f"  pages: {len(pages) - 1}")
    p1 = pages[0]
    print("  ── page-1 header lines:")
    for kw in ("ARUN TECH", "Storage Tank" if label == "TANK" else "Pressure Vessel",
               "Dye Penetrant Testing Report"):
        print(f"    {kw!r}: {'OK' if kw in p1 else 'MISSING'}")
    wrong = "Tank Dye Penetrant" if label == "TANK" else "Vessel Dye Penetrant"
    print(f"    no equipment word in title: {'OK' if wrong not in p1 else 'FAIL'}")
    print("  ── page-1 info table order:")
    order = ["Report No.", "Date", "Client", "Client Details", "Location", "Plant Name",
             "Unit Name", "Equipment / " + ("Tank" if label == "TANK" else "Vessel") + " Description",
             "Equipment Identification No.", "Material of Construction", "Applicable Standard"]
    pos = -1
    seq_ok = True
    for kw in order:
        i = p1.find(kw)
        if i < 0:
            print(f"    row {kw!r}: MISSING")
            seq_ok = False
            continue
        if i < pos:
            print(f"    row {kw!r}: OUT OF ORDER")
            seq_ok = False
        pos = max(pos, i)
    print(f"    order: {'OK' if seq_ok else 'CHECK ABOVE'}")
    print("    Inspector row absent:", "OK" if "\nInspector" not in p1 else "FAIL")
    print("    Client Details value:", "OK" if "R. Mehta" in p1 and "98400 55121" in p1 else "MISSING")
    print("    no empty filler row ('—' alone):", "OK" if " —\n" not in p1.replace("— ", "") or p1.count("—") < 12 else "CHECK")
    # dropdown + numeric displays (params page)
    body = "\f".join(pages[1:])
    checks = [
        ("Spray", "Method of Applying = Spray"),
        ("Solvent Wiping", "Method of Removing = Solvent Wiping"),
        ("28 °C" if label == "VESSEL" else "26 °C", "Surface Temperature with unit"),
        ("10 minutes" if label == "VESSEL" else "12 minutes", "Penetrating Time with unit"),
        ("Nil", "indication 'Nil' preserved"),
        ("2.5 mm", "indication size with unit"),
        ("Inspected By", "sign-off present"),
        ("Approved By", "Approved By sign-off present"),
    ]
    for kw, what in checks:
        print(f"    {what}: {'OK' if kw in body else 'MISSING'}")
    for fn in ("photo1.jpg", "photo2.jpg", "photo3.jpg", "primary_"):
        if fn in txt:
            print(f"    filename leak {fn!r}: FAIL")
    print("    filename fallback: none found" if not any(
        fn in txt for fn in ("photo1.jpg", "photo2.jpg", "photo3.jpg", "primary_")) else "")
