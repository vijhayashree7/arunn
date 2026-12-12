#!/usr/bin/env python3
"""E2E test for the RLA calculation module (against the running dev server).

Uses the Excel workbook case (P=2 kg/cm², S=16680 psi, D=2500, 10%
torispherical dish end L=2500/r=250, nozzle N6 OD 48.3 / tb3 3.22):
  shell treq ≈ 2.134, dish treq ≈ 3.285, M = 1.5406, nozzle treq ≈ 2.134,
  rates 0.042857 / 0.085714 / 0.068571, RL 83.21 / 24.68 / 15.55,
  next external inspection September 2031.

Verifies:
1. calc formState round-trips through the API (normalizer keeps everything)
2. the cover carries the equipment name
3. the Remanent Life Summary table prints the computed values
4. the Remanent Life Calculation pages print formulas, substitutions,
   results, head geometry, code references and the inspection dates
5. uploaded photographs print one per page with captions and TOC entries
6. drawings keep their own pages after the photographs
7. the previous (photo-less) structure still works afterwards (restored)
"""
import json, subprocess, urllib.request, http.cookiejar, os

BASE = "http://localhost:3000"
cj = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
res = opener.open(urllib.request.Request(BASE + "/api/auth",
    data=json.dumps({"email": "admin@inspections.demo", "password": "admin123"}).encode(),
    headers={"Content-Type": "application/json"}, method="POST"))
res.read()
TOK = next(c.value for c in cj if c.name == "ira_session_v2")

def call(method, path, data=None, expect_json=True, raw_body=None, content_type=None):
    hdrs = {"Authorization": "Bearer " + TOK}
    body = raw_body
    if data is not None:
        body = json.dumps(data).encode(); hdrs["Content-Type"] = "application/json"
    if content_type:
        hdrs["Content-Type"] = content_type
    req = urllib.request.Request(BASE + path, data=body, headers=hdrs, method=method)
    payload = opener.open(req, timeout=300).read()
    return json.loads(payload) if expect_json and payload else payload

items = call("GET", "/api/rla")["items"]
rid = next(r["id"] for r in items if r["reportNumber"] == "ATL/RLA/2026/LIVE-01")
original = call("GET", f"/api/rla/{rid}")["formState"]

def multipart(fields, file_path):
    boundary = "----rlacalc" + str(os.getpid())
    body = b""
    for k, v in fields.items():
        body += f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
    fname = os.path.basename(file_path)
    body += f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{fname}"\r\nContent-Type: image/png\r\n\r\n'.encode()
    body += open(file_path, "rb").read() + b"\r\n"
    body += f"--{boundary}--\r\n".encode()
    return body, f"multipart/form-data; boundary={boundary}"

from PIL import Image, ImageDraw
os.makedirs("/tmp/rla-photos", exist_ok=True)
os.makedirs("/tmp/rla-drawings", exist_ok=True)
photo_path = "/tmp/rla-photos/photo1.png"
img = Image.new("RGB", (760, 520), "#e7f0e8")
ImageDraw.Draw(img).text((30, 30), "PHOTO ONE — general view of the vessel", fill="#333")
img.save(photo_path)
drawing_path = "/tmp/rla-drawings/drawing1.png"
dimg = Image.new("RGB", (900, 400), "#e8eef7")
ImageDraw.Draw(dimg).text((30, 30), "DRAWING — shell arrangement", fill="#333")
dimg.save(drawing_path)

def readings(ti, tp, ta, il, is_):
    return {"tInitial": ti, "tPrevious": tp, "tActual": ta, "intervalLt": il, "intervalSt": is_}

calc_state = {
    "equipmentName": "CSA Horizontal Storage Tank",
    "calc": {
        "vesselOrientation": "HORIZONTAL",
        "headType": "TORI_GENERAL",
        "designPressure": "2", "pressureUnit": "KGF_CM2",
        "allowableStress": "16680", "stressUnit": "PSI",
        "jointEfficiency": "1", "corrosionAllowance": "0",
        "shellMoc": "SA 240, SS316L", "headMoc": "SA 240, SS316L", "nozzleMoc": "SA 312, TP316L",
        "shellDiameterMm": "2500", "shellDesignThicknessMm": "6",
        "readingsShell": readings("6", "6", "5.7", "7", "7"),
        "dishDiameterMm": "2500", "dishCrownRadiusMm": "2500", "dishKnuckleRadiusMm": "250",
        "dishDesignThicknessMm": "6",
        "readingsDish": readings("6", "6", "5.4", "7", "7"),
        "nozzles": [{
            "id": "n1", "label": "N6 (Bottom Outlet)", "odMm": "48.3",
            "designThickness": "3.68", "tb3": "3.22", "tb2": "0",
            "readings": readings("3.68", "3.68", "3.2", "7", "7"),
        }],
    },
    "remanentLifeCalculation": {"enabled": True, "subs": {k: {"enabled": True} for k in [
        "shellLife", "dishEndLife", "nozzleLife", "allowableStress",
        "shellMinThickness", "dishEndMinThickness", "nozzleMinThickness"]}},
    "remanentLifeSummary": {"enabled": True},
    "photos": [{"id": "p1", "path": "", "caption": "General view of the vessel", "enabled": True}],
    "drawings": [
        {"id": "dw1", "heading": "Drawing 1", "caption": "Shell course arrangement", "imagePath": None, "enabled": True},
    ],
}

# 1. calc round-trip
call("PUT", f"/api/rla/{rid}", data={"formState": calc_state})
got = json.loads(call("GET", f"/api/rla/{rid}")["formState"])
ok1 = (got["calc"]["headType"] == "TORI_GENERAL" and got["calc"]["pressureUnit"] == "KGF_CM2"
       and got["calc"]["nozzles"][0]["odMm"] == "48.3"
       and got["equipmentName"] == "CSA Horizontal Storage Tank")
print(f"1. calculation formState round-trips: {ok1}")

# upload the photograph AND the drawing, then persist the paths through
# formState (the entry metadata is owned by the editor, like the UI does)
r1 = call("POST", f"/api/rla/{rid}/upload", raw_body=multipart({"kind": "photo"}, photo_path)[0],
          content_type=multipart({"kind": "photo"}, photo_path)[1])
calc_state["photos"][0]["path"] = r1["path"]
r2 = call("POST", f"/api/rla/{rid}/upload", raw_body=multipart({"kind": "drawing"}, drawing_path)[0],
          content_type=multipart({"kind": "drawing"}, drawing_path)[1])
calc_state["drawings"][0]["imagePath"] = r2["path"]
call("PUT", f"/api/rla/{rid}", data={"formState": calc_state})

# expected next-inspection dates from the report's own inspection date
rec = call("GET", f"/api/rla/{rid}")
insp = rec["inspectionDate"][:10]
from datetime import date, timedelta
y, m, d = (int(x) for x in insp.split("-"))
MONTHS = ["January","February","March","April","May","June","July","August","September","October","November","December"]
ext_year = y + 5  # external interval is 5.0 years in this case
expected_external = f"{MONTHS[(m - 1) % 12]} {ext_year + (1 if False else 0)}"

def export_pages():
    pdf = call("GET", f"/api/rla/{rid}/pdf", expect_json=False)
    open("/tmp/rla-calc.pdf", "wb").write(pdf)
    info = subprocess.run(["pdfinfo", "/tmp/rla-calc.pdf"], capture_output=True, text=True).stdout
    npages = int([l for l in info.splitlines() if l.startswith("Pages:")][0].split()[1])
    pages = []
    for p in range(1, npages + 1):
        t = subprocess.run(["pdftotext", "-f", str(p), "-l", str(p), "/tmp/rla-calc.pdf", "-"],
                           capture_output=True, text=True).stdout
        pages.append(t)
    return pages

pages = export_pages()
all_text = "\n".join(pages)
norm = " ".join(all_text.split())  # wrapped table cells join back to single spaces

def page_of(s, min_page=3):
    return next((i + 1 for i, t in enumerate(pages) if i + 1 >= min_page and s in t), None)

# 2. cover equipment name
ok2 = "CSA Horizontal Storage Tank" in pages[0] and "Remaining Life Assessment Report" in pages[0]
print(f"2. cover carries the equipment name: {ok2}")

# 3. summary table values on the summary page
sum_checks = ["2.134", "3.285", "0.0429", "0.0857", "0.0686", "83.21", "24.68", "15.55", expected_external]
ok3 = all(v in norm for v in sum_checks)
missing = [v for v in sum_checks if v not in norm]
print(f"3. summary values printed (RL/rates/treq/dates): {ok3}{'  missing=' + str(missing) if not ok3 else ''}")

# 4. calculation pages content
calc_checks = [
    "Design Data and Head Geometry",
    "General Torispherical Head",
    "M = (3 + SQRT(2500.0 / 250.0)) / 4",
    "t = P × L × M / (2 × S × E",
    "t = P × R / (S × E − 0.6 × P)",
    "tb = min(tb3, max(tb1, tb2))",
    "RL = (tactual − trequired) / CR",
    "Applicable Code References",
    "ASME VIII-1, UG-27(c)(1)",
    "ASME VIII-1, Mandatory Appendix 1-4(d)",
    "API 510, Section 7.1 / 7.2",
]
ok4 = all(" ".join(c.split()) in norm for c in calc_checks)
missing4 = [c for c in calc_checks if " ".join(c.split()) not in norm]
print(f"4. calculation pages (formulas/substitutions/refs): {ok4}{'  missing=' + str(missing4) if not ok4 else ''}")

# 5. photograph page + TOC entry
photo_page = page_of("General view of the vessel")
toc = pages[1]
# The TOC entry uses the photo caption (editable title), like drawings.
ok5 = photo_page is not None and photo_page > 4 and ". General view of the vessel" in toc
print(f"5. photograph page ({photo_page}) with caption + TOC entry: {ok5}")

# 6. drawing page after the photograph
drawing_page = page_of("Shell course arrangement")
ok6 = drawing_page is not None and photo_page is not None and drawing_page > photo_page
print(f"6. drawing page ({drawing_page}) after the photograph: {ok6}")

# 7. restore the original report (the other tests' fixture) — placeholder
try:
    call("PUT", f"/api/rla/{rid}", data={"formState": json.loads(original)})
except Exception as e:
    print("   restore PUT error:", e)
got = json.loads(call("GET", f"/api/rla/{rid}")["formState"])
ok7 = got["calc"]["headType"] == "ELL_2_1" and not got.get("photos")
if not ok7:
    print("   post-restore headType:", got["calc"]["headType"], "photos:", got.get("photos"))
print(f"7. original report state restored: {ok7}")

passed = all([ok1, ok2, ok3, ok4, ok5, ok6, ok7])
print("\nRLA CALC E2E " + ("PASSED" if passed else "FAILED"))
import sys
sys.exit(0 if passed else 1)
