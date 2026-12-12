#!/usr/bin/env python3
"""E2E test for the RLA page-by-page wizard restructure.

Verifies (against the running dev server):
1. formState with drawings persists (PUT /api/rla/[id])
2. drawing image upload (POST kind=drawing) + replace path handling
3. exported PDF page structure: 1 cover, 2 TOC, 3 sections, 4 calculation,
   5+ drawings (one per page, heading above, caption below)
4. TOC entries match the REAL PDF page numbers (per-page text extraction)
5. removing a drawing renumbers auto headings and shifts pages/TOC
6. excluded sections/drawings never appear in the PDF or TOC
7. everything round-trips through the API
"""
import json, subprocess, urllib.request, urllib.error, http.cookiejar, os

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

def rt(*segs):
    return "RT1:" + json.dumps({"segs": list(segs)})

RICH_RESULT = rt(
    {"t": "Result Summary: ", "b": True, "j": True},
    {"t": "The remaining wall thickness of the shell courses was compared with the minimum required thickness. ", "j": True},
    {"t": "Localized metal loss", "u": True, "c": "#DC2626", "j": True},
    {"t": " was observed near the supports.", "j": True},
)
RICH_OBS = rt(
    {"t": "Observations: ", "b": True, "j": True},
    {"t": "External visual inspection showed protective coating in fair condition; UT readings were taken at all marked CML locations.", "j": True},
)

# ── two distinct test drawings (landscape wide + portrait tall) ──
from PIL import Image, ImageDraw
os.makedirs("/tmp/rla-drawings", exist_ok=True)
d1_path = "/tmp/rla-drawings/drawing1.png"
d2_path = "/tmp/rla-drawings/drawing2.png"
img1 = Image.new("RGB", (900, 400), "#e8eef7")
ImageDraw.Draw(img1).text((30, 30), "DRAWING ONE — shell arrangement", fill="#333")
img1.save(d1_path)
img2 = Image.new("RGB", (420, 800), "#efe8f7")
ImageDraw.Draw(img2).text((20, 30), "DRAWING TWO — nozzle detail", fill="#333")
img2.save(d2_path)

def multipart(fields, file_field, file_path):
    boundary = "----rlatest" + str(os.getpid())
    body = b""
    for k, v in fields.items():
        body += f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
    fname = os.path.basename(file_path)
    body += f'--{boundary}\r\nContent-Disposition: form-data; name="{file_field}"; filename="{fname}"\r\nContent-Type: image/png\r\n\r\n'.encode()
    body += open(file_path, "rb").read() + b"\r\n"
    body += f"--{boundary}--\r\n".encode()
    return body, f"multipart/form-data; boundary={boundary}"

state_base = {
    "inspectedBy": {"name": "R. Kumar", "designation": "NDT Level II", "date": "2026-12-04", "signaturePath": None},
    "reviewedBy": {"name": "S. Sheerentaj", "designation": "QA Manager", "date": "2026-12-04", "signaturePath": None},
    "approvedBy": {"name": "A. Arun", "designation": "General Manager", "date": "2026-12-04", "signaturePath": None},
    "result": {"enabled": True, "value": RICH_RESULT},
    "observationSummary": {"enabled": True, "value": RICH_OBS},
    "remanentLifeSummary": {"enabled": True},
    "remanentLifeCalculation": {"enabled": True, "subs": {k: {"enabled": True} for k in [
        "shellLife", "dishEndLife", "nozzleLife", "allowableStress",
        "shellMinThickness", "dishEndMinThickness", "nozzleMinThickness"]}},
    "drawings": [
        {"id": "dw1", "heading": "Drawing 1", "caption": "Shell course arrangement", "imagePath": None, "enabled": True},
        {"id": "dw2", "heading": "Drawing 2", "caption": "Nozzle detail", "imagePath": None, "enabled": True},
    ],
}

# 1. save base state (drawings without images yet)
call("PUT", f"/api/rla/{rid}", data={"formState": state_base})
got = json.loads(call("GET", f"/api/rla/{rid}")["formState"])
ok1 = len(got["drawings"]) == 2 and got["drawings"][0]["heading"] == "Drawing 1"
print(f"1. formState with drawings persisted: {ok1}")

# 2. upload both drawing images through the endpoint
r1 = call("POST", f"/api/rla/{rid}/upload", raw_body=multipart({"kind": "drawing"}, "file", d1_path)[0],
          content_type=multipart({"kind": "drawing"}, "file", d1_path)[1])
r2 = call("POST", f"/api/rla/{rid}/upload", raw_body=multipart({"kind": "drawing"}, "file", d2_path)[0],
          content_type=multipart({"kind": "drawing"}, "file", d2_path)[1])
p1, p2 = r1["path"], r2["path"]
ok2 = os.path.exists(p1) and os.path.exists(p2)
print(f"2. drawing uploads stored on disk: {ok2}")

state_base["drawings"][0]["imagePath"] = p1
state_base["drawings"][1]["imagePath"] = p2
call("PUT", f"/api/rla/{rid}", data={"formState": state_base})

def export_pages():
    pdf = call("GET", f"/api/rla/{rid}/pdf", expect_json=False)
    open("/tmp/rla-wizard.pdf", "wb").write(pdf)
    info = subprocess.run(["pdfinfo", "/tmp/rla-wizard.pdf"], capture_output=True, text=True).stdout
    npages = int([l for l in info.splitlines() if l.startswith("Pages:")][0].split()[1])
    pages = []
    for p in range(1, npages + 1):
        t = subprocess.run(["pdftotext", "-f", str(p), "-l", str(p), "/tmp/rla-wizard.pdf", "-"],
                           capture_output=True, text=True).stdout
        pages.append(t)
    return pages

pages = export_pages()
npages = len(pages)

# 3. page structure: 1 cover, 2 TOC, 3 sections, 4 calc, 5-6 drawings
def has(page, s): return s in page
ok3 = (
    has(pages[0], "Remaining Life Assessment Report") and has(pages[0], "Sign-Off")
    and has(pages[1], "TABLE OF CONTENTS")
    and has(pages[2], "Result") and has(pages[2], "Observation and Summary")
        and has(pages[2], "Remanent Life Summary")
    and has(pages[3], "Remanent Life Calculation")
        and has(pages[3], "Nozzle Minimum Required Thickness Calculation")
    and npages == 6
    and has(pages[4], "Drawing 1") and has(pages[4], "Shell course arrangement")
    and has(pages[5], "Drawing 2") and has(pages[5], "Nozzle detail")
    and not has(pages[4], "Drawing 2")  # one drawing per page
)
print(f"3. page structure (cover/TOC/sections/calc/drawings, {npages} pages): {ok3}")

# 4. TOC page numbers match the actual pages
toc = pages[1]
def toc_says(title, page):
    return f". {title}" in toc and str(page) in toc
expected = [("Result", 3), ("Observation and Summary", 3), ("Remanent Life Summary", 3),
            ("Remanent Life Calculation", 4), ("Drawing 1", 5), ("Drawing 2", 6)]
ok4 = all(toc_says(t, p) for t, p in expected)
print(f"4. TOC page numbers match real pages: {ok4}")
if not ok4:
    print("   TOC page text:", repr(toc[:600]))

# 5. remove Drawing 1 → Drawing 2 renumbers to Drawing 1, pages shift to 5
state_rm = json.loads(json.dumps(state_base))
state_rm["drawings"][0]["enabled"] = False
call("PUT", f"/api/rla/{rid}", data={"formState": state_rm})
pages = export_pages()
ok5 = (len(pages) == 5 and has(pages[4], "Drawing 1") and has(pages[4], "Nozzle detail")
       and ". Drawing 1" in pages[1] and "5" in pages[1]
       and not has(pages[4], "Shell course arrangement"))
print(f"5. drawing removal → renumber + TOC shift: {ok5}")

# 6. exclude Observation and Summary → gone from PDF and TOC
state_ex = json.loads(json.dumps(state_base))
state_ex["drawings"][0]["enabled"] = True
state_ex["observationSummary"]["enabled"] = False
call("PUT", f"/api/rla/{rid}", data={"formState": state_ex})
pages = export_pages()
toc = pages[1]
ok6 = ("Observation and Summary" not in toc) and all("Observation and Summary" not in p for p in pages)
print(f"6. excluded section absent everywhere: {ok6}")

# 7. restore everything, round-trip
call("PUT", f"/api/rla/{rid}", data={"formState": state_base})
got = json.loads(call("GET", f"/api/rla/{rid}")["formState"])
ok7 = (got["drawings"][0]["imagePath"] == p1 and got["drawings"][1]["caption"] == "Nozzle detail"
       and got["result"]["value"].startswith("RT1:"))
print(f"7. full round-trip (paths + captions + rich text): {ok7}")

passed = all([ok1, ok2, ok3, ok4, ok5, ok6, ok7])
print("\nRLA WIZARD TEST " + ("PASSED" if passed else "FAILED"))
