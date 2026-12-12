#!/usr/bin/env python3
# VBT media E2E — unlimited photos/drawings + empty-section hiding.
# -I mode: reads only /tmp files it creates itself.
import io, json, os, urllib.request, urllib.error, uuid
import http.cookiejar

BASE = "http://localhost:3000"

# ── login ──
cj = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
r = op.open(urllib.request.Request(BASE + "/api/auth", data=json.dumps(
    {"email": "admin@inspections.demo", "password": "admin123"}).encode(),
    headers={"Content-Type": "application/json"}, method="POST"))
r.read()
TOK = next(c.value for c in cj if c.name == "ira_session_v2")

def api(path, data=None, headers=None, method=None, raw=False):
    h = {"Authorization": "Bearer " + TOK}
    if headers: h.update(headers)
    body = None
    if data is not None:
        body = data if isinstance(data, bytes) else json.dumps(data).encode()
        h.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(BASE + path, data=body, headers=h, method=method or ("POST" if body is not None else "GET"))
    try:
        res = op.open(req)
        b = res.read()
        return (res.status, b if raw else json.loads(b))
    except urllib.error.HTTPError as e:
        return (e.code, e.read())

def multipart(fields, files):
    bound = uuid.uuid4().hex
    out = io.BytesIO()
    for k, v in fields.items():
        out.write(f"--{bound}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode())
    for k, (fname, ctype, blob) in files.items():
        out.write(f"--{bound}\r\nContent-Disposition: form-data; name=\"{k}\"; filename=\"{fname}\"\r\nContent-Type: {ctype}\r\n\r\n".encode())
        out.write(blob); out.write(b"\r\n")
    out.write(f"--{bound}--\r\n".encode())
    return out.getvalue(), f"multipart/form-data; boundary={bound}"

# ── test assets ──
os.system("pip list 2>/dev/null | grep -qi pillow || pip install pillow -q")
from PIL import Image, ImageDraw

def make_jpg(color, w=640, h=480, label="P"):
    img = Image.new("RGB", (w, h), color)
    d = ImageDraw.Draw(img)
    d.rectangle([w//4, h//4, 3*w//4, 3*h//4], outline="white", width=6)
    d.text((w//2-30, h//2-10), label, fill="white")
    buf = io.BytesIO(); img.save(buf, "JPEG", quality=88)
    return buf.getvalue()

def make_png(color, w=800, h=600):
    img = Image.new("RGB", (w, h), color)
    ImageDraw.Draw(img).line([0, 0, w, h], fill="white", width=10)
    buf = io.BytesIO(); img.save(buf, "PNG")
    return buf.getvalue()

def make_2page_pdf():
    from reportlab.pdfgen import canvas
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=(595, 842))
    for i in (1, 2):
        c.setFont("Helvetica-Bold", 40)
        c.drawString(120, 400, f"VBT DRAWING PDF {i}/2")
        c.showPage()
    c.save()
    return buf.getvalue()

photos_jpg = [make_jpg(c, label=str(i+1)) for i, c in enumerate(
    [(220,60,60),(60,140,220),(60,180,90),(230,180,60),(150,80,200),(90,200,200),(120,120,120)])]
drawing_png = make_png((40, 90, 160))
drawing_pdf = make_2page_pdf()
replace_jpg = make_jpg((250, 120, 20), label="R")

# ── report with PARTIAL content (only some fields filled) ──
REPORT_NO = "VBT-MEDIA-TEST-12"
st, clients = api("/api/clients?scope=standard")
coro = next(c for c in clients["items"] if "COROMANDEL" in c["name"])
# Test Pressure + two technical measurements (units must render in the
# PDF) + one calibration due date (calendar-picked, ISO stored, dd/mm/yyyy
# printed). Temperature stays at its reference default 21.
form = {
    "testPressure": '15" Mercury Column',
    # the UI seeds this from defaultVbtFormState() — the reference default 21
    "testSurfaceTemperature": "21",
    # technical measurements live nested under "technical" in the state
    "technical": {"tankDiameter": "12.5", "capacity": "1234.5"},
    "vacuumBoxFlatCalDue": "2027-01-15",
}
st, rep = api("/api/vbt", {"reportNumber": REPORT_NO, "clientId": coro["id"],
    "plantId": coro["plants"][0]["id"], "location": "Test", "inspectionDate": "2026-12-07",
    "inspectorName": "E2E", "formState": form})
assert st == 201, (st, rep)
RID = rep["id"]
# The create endpoint seeds defaultVbtFormState() — content is saved via
# the regular PUT (same as the form's Save Draft), so push the partial
# state now.
st, _ = api(f"/api/vbt/{RID}", {"reportNumber": REPORT_NO, "clientId": coro["id"],
    "plantId": coro["plants"][0]["id"], "location": "Test", "inspectionDate": "2026-12-07",
    "inspectorName": "E2E", "formState": form}, method="PUT")
assert st == 200, st
print(f"report created {RID}")

# ── upload 7 inspection photos (two with captions for the figure headings) ──
ids = []
photo_captions = ["Vacuum Box Inspection at Weld Joint", "", "Vacuum Box Pressure Checking", "", "", "", ""]
for i, blob in enumerate(photos_jpg):
    body, ctype = multipart({"caption": photo_captions[i], "category": "INSPECTION"}, {"file": (f"photo{i+1}.jpg", "image/jpeg", blob)})
    st, ph = api(f"/api/vbt/{RID}/photos", body, {"Content-Type": ctype})
    assert st == 201, (st, ph)
    ids.append(ph["id"])
print(f"7 inspection photos uploaded: {len(ids)}")

# ── upload certificates: 2 calibration + 1 inspection + 1 equipment ──
cert_jpg = make_jpg((70, 110, 200), label="CERT")
for cap, cat, fname in [
    ("Pressure Gauge Calibration Certificate", "CERT_CALIBRATION", "gauge-cert.jpg"),
    ("", "CERT_CALIBRATION", "gauge-cert-2.jpg"),
    ("Weld Inspection Report", "CERT_INSPECTION", "weld-insp-cert.jpg"),
    ("Vacuum Box Equipment Certificate", "CERT_EQUIPMENT", "vb-equip-cert.jpg"),
]:
    body, ctype = multipart({"caption": cap, "category": cat}, {"file": (fname, "image/jpeg", cert_jpg)})
    st, cert = api(f"/api/vbt/{RID}/photos", body, {"Content-Type": ctype})
    assert st == 201, (st, cert, cat)
st, cal_pool = api(f"/api/vbt/{RID}/photos?category=CERT_CALIBRATION")
assert len(cal_pool["items"]) == 2, f"expected 2 calibration certs, got {len(cal_pool['items'])}"
st, insp_pool = api(f"/api/vbt/{RID}/photos?category=CERT_INSPECTION")
assert len(insp_pool["items"]) == 1 and insp_pool["items"][0]["caption"] == "Weld Inspection Report"
print("certificates uploaded: 2 calibration + 1 inspection + 1 equipment (separate pools)")

# ── upload 1 image drawing + 1 PDF drawing (2 source pages) ──
body, ctype = multipart({"caption": "Bottom Plate Overview", "category": "DRAWING"}, {"file": ("bottom-plate.png", "image/png", drawing_png)})
st, d1 = api(f"/api/vbt/{RID}/photos", body, {"Content-Type": ctype})
assert st == 201, (st, d1)
body, ctype = multipart({"caption": "", "category": "DRAWING"}, {"file": ("weld-layout.pdf", "application/pdf", drawing_pdf)})
st, d2 = api(f"/api/vbt/{RID}/photos", body, {"Content-Type": ctype})
assert st == 201, (st, d2)
print(f"drawings: {d1['fileName']}, {d2['fileName']} (pdf)")

# ── replace photo #2 IN PLACE ──
body, ctype = multipart({"caption": "", "category": "INSPECTION", "replacePhotoId": ids[1]}, {"file": ("replacement.jpg", "image/jpeg", replace_jpg)})
st, ph = api(f"/api/vbt/{RID}/photos", body, {"Content-Type": ctype})
assert st == 201, (st, ph)
st, pool = api(f"/api/vbt/{RID}/photos?category=INSPECTION")
assert len(pool["items"]) == 7, f"expected 7 photos after replace, got {len(pool['items'])}"
assert pool["items"][1]["id"] == ph["id"], "replaced photo not in position 2"
assert ids[1] != ph["id"]
print("replace in place OK — position 2 kept, pool still 7")

# ── remove photo #7 → gallery 6 ──
st, _ = api(f"/api/vbt/{RID}/photos/{ids[6]}", method="DELETE")
assert st == 200
st, pool = api(f"/api/vbt/{RID}/photos?category=INSPECTION")
assert len(pool["items"]) == 6
print("remove OK — 6 photos left (one gallery page)")

# ── generate the PDF ──
st, pdf = api(f"/api/vbt/{RID}/pdf", raw=True)
assert st == 200 and pdf[:5] == b"%PDF-", (st, pdf[:40])
open("/tmp/vbt_media.pdf", "wb").write(pdf)
import subprocess
info = subprocess.run(["pdfinfo", "/tmp/vbt_media.pdf"], capture_output=True, text=True).stdout
pages = int([l for l in info.splitlines() if l.startswith("Pages")][0].split()[-1])
txt = subprocess.run(["pdftotext", "-layout", "/tmp/vbt_media.pdf", "-"], capture_output=True, text=True).stdout

checks = [
    ("title is VACUUM BOX TESTING", "VACUUM BOX TESTING" in txt),
    ("long old title fully removed", "Tank Bottom Plate Weld Inspection" not in txt),
    ("old '(VBT)' suffix removed", "Vacuum Box Testing Report" not in txt),
    ("2. Test Parameters present", "2. Test Parameters" in txt),
    ("Test Pressure row present", "Mercury Column" in txt),
    ("temperature default 21 row present", "21" in txt and "Test Surface Temperature" in txt),
    ("fixed unit m renders (12.5 m)", "12.5 m" in txt),
    ("fixed unit m³ renders (1234.5 m³)", "1234.5 m³" in txt),
    ("calibration due prints dd/mm/yyyy", "15/01/2027" in txt),
    ("standards section ABSENT (untouched)", "Reference Standards" not in txt),
    ("activities section ABSENT (untouched)", "List of Inspection Activities" not in txt),
    ("Drawing 1 heading", "Drawing 1 – Bottom Plate Overview" in txt),
    ("Drawing 2 heading (page 1 of pdf drawing)", txt.count("Drawing 2") >= 2),
    ("gallery heading", "Vacuum Box Test Photographs" in txt),
    ("Figure 1", "Figure 1" in txt), ("Figure 6", "Figure 6" in txt),
    ("figure heading above (caption #1)", "Figure 1 – Vacuum Box Inspection at Weld Joint" in txt),
    ("figure heading above (caption #3)", "Figure 3 – Vacuum Box Pressure Checking" in txt),
    ("certification section heading", "10. Certification" in txt),
    ("calibration sub-heading (2 certs)", "10.1 Calibration Certificates" in txt),
    ("inspection sub-heading", "10.2 Inspection Certificates" in txt),
    ("equipment sub-heading", "10.3 Equipment / Instrument Certificates" in txt),
    ("Certificate 1 – calibration caption", "Certificate 1 – Pressure Gauge Calibration Certificate" in txt),
    ("Certificate 2 (uncaptioned)", "Certificate 2" in txt),
    ("Certificate 3 – inspection caption", "Certificate 3 – Weld Inspection Report" in txt),
    ("Certificate 4 – equipment caption", "Certificate 4 – Vacuum Box Equipment Certificate" in txt),
    ("no Figure 7 (removed)", "Figure 7" not in txt),
    ("ToC has General Information", "General Information" in txt),
    ("ToC lists drawings", "Tank Bottom Plate Drawing" in txt),
    ("ToC lists photographs", "Vacuum Box Test Photographs" in txt),
    ("ToC lists certification", "Certification" in txt),
]
# expected pages: 1 front + 1 toc + 1 params + 1 technical + 1 drawing-image
#               + 2 drawing-pdf + 1 gallery + 2 certification = 9
# (certificates flow two per page across the type sections, Vessel layout)
checks.append(("page count == 9 (two certificates per page)", pages == 9))
fails = [name for name, ok in checks if not ok]
for name, ok in checks: print(("PASS " if ok else "FAIL ") + name)
print(f"pages={pages}")
if fails:
    raise SystemExit("E2E FAILED: " + ", ".join(fails))

# ── two certificates share ONE page (Vessel slot arrangement) ──
p9 = subprocess.run(["pdftotext", "-layout", "-f", "9", "-l", "9", "/tmp/vbt_media.pdf", "-"],
                    capture_output=True, text=True).stdout
assert "Certificate 3" in p9 and "Certificate 4" in p9, \
    f"certificates 3 and 4 not on the same page (Vessel two-per-page broken): {p9[:200]}"
assert "10.2 Inspection Certificates" in p9 and "10.3 Equipment / Instrument Certificates" in p9, \
    "type sub-headings missing on the shared page"
print("PASS certificates 3+4 share page 9 with their own type sub-headings (Vessel slots)")

# ── standards touched → section prints ──
fs = dict(form); fs["standardsTouched"] = True
fs["standards"] = [{"id": "s1", "code": "ASME V", "description": "Non-Destructive Examination"},
                   {"id": "s2", "code": "API Std. 653", "description": "Welded Steel Tanks"}]
fs["signPrepared"] = {"name": "Preparer P", "designation": "NDT Tech", "date": "2026-12-05"}
fs["signReviewed"] = {"name": "Reviewer R", "designation": "QA Manager", "date": "2026-12-06"}
st, _ = api(f"/api/vbt/{RID}", {"reportNumber": REPORT_NO, "clientId": coro["id"],
    "plantId": coro["plants"][0]["id"], "location": "Test", "inspectionDate": "2026-12-07",
    "inspectorName": "E2E", "formState": fs}, method="PUT")
assert st == 200, st
st, pdf = api(f"/api/vbt/{RID}/pdf", raw=True)
open("/tmp/vbt_media2.pdf", "wb").write(pdf)
txt2 = subprocess.run(["pdftotext", "-layout", "/tmp/vbt_media2.pdf", "-"], capture_output=True, text=True).stdout
assert "6. Reference Standards" in txt2 and "API Std. 653" in txt2, "touched standards section missing"
print("PASS standards touched → section prints (2 entered rows)")

# ── submit + ADMIN APPROVE → Approved By date auto-stamped ──
st, _ = api(f"/api/vbt/{RID}/actions", {"action": "submit"})
assert st == 200, st
st, appr = api(f"/api/vbt/{RID}/actions", {"action": "approve"})
assert st == 200 and appr.get("status") == "Approved", (st, appr)
assert appr.get("approvedAt"), "approval did not stamp approvedAt"
print(f"PASS admin approval stamped approvedAt = {appr['approvedAt']}")
st, pdf = api(f"/api/vbt/{RID}/pdf", raw=True)
open("/tmp/vbt_media3.pdf", "wb").write(pdf)
txt3 = subprocess.run(["pdftotext", "-layout", "/tmp/vbt_media3.pdf", "-"], capture_output=True, text=True).stdout
approved_dmy = appr["approvedAt"][:10].split("-"); approved_dmy.reverse()
approved_dmy = "/".join(approved_dmy)
checks2 = [
    ("Approved By date auto in PDF (08/12/2026 style)", f"Date: {approved_dmy}" in txt3),
    ("Prepared By calendar date prints dd/mm/yyyy", "Date: 05/12/2026" in txt3),
    ("Reviewed By calendar date prints dd/mm/yyyy", "Date: 06/12/2026" in txt3),
    ("no manual or empty dates in sign-off", txt3.count("Date: —") == 0),
    ("certification section intact after approval", "10. Certification" in txt3 and "Certificate 1 – Pressure Gauge Calibration Certificate" in txt3),
]
fails2 = [n for n, ok in checks2 if not ok]
for n, ok in checks2: print(("PASS " if ok else "FAIL ") + n)
if fails2:
    raise SystemExit("E2E FAILED (approval): " + ", ".join(fails2))

# ── legacy report unchanged: May-2025 demo still prints its standards ──
st, lst = api("/api/vbt")
may = next(r0 for r0 in lst["items"] if "MAY-2025" in r0["reportNumber"])
st, pdf = api(f"/api/vbt/{may['id']}/pdf", raw=True)
open("/tmp/vbt_may.pdf", "wb").write(pdf)
txt4 = subprocess.run(["pdftotext", "-layout", "/tmp/vbt_may.pdf", "-"], capture_output=True, text=True).stdout
assert "6. Reference Standards" in txt4, "legacy report lost its standards section!"
assert "PHOSPHORIC ACID STORAGE TANK" in txt4, "legacy report content changed!"
print(f"PASS legacy report {may['reportNumber']} unchanged (standards + data still print)")

print("\nALL E2E CHECKS PASSED")
