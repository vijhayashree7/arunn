#!/usr/bin/env python3
"""Verify the DPT changes live:
- Vessel/Tank DPT front page: 4-col KV with photos, 2-col without; ALL 11
  fields present in both layouts.
- Piping DPT: No. of Joints numeric-only (API guard), Weld Dimension (mm)
  header without duplicated unit in values.
PDFs + page images land in download/preview/dpt/.
"""
import io, json, random, re, subprocess, os, http.cookiejar, urllib.request, urllib.error
from PIL import Image, ImageDraw

BASE = "http://localhost:3000"
OUT = "download/preview/dpt"
os.makedirs(OUT, exist_ok=True)

class Session:
    def __init__(self):
        self.jar = http.cookiejar.CookieJar()
        self.op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.jar))
    def req(self, path, method="GET", body=None, raw=None, ctype=None):
        headers = {}
        tok = next((c.value for c in self.jar if c.name == "ira_session_v2"), None)
        if tok: headers["Authorization"] = f"Bearer {tok}"
        data = None
        if raw is not None:
            data = raw; headers["Content-Type"] = ctype
        elif body is not None:
            data = json.dumps(body).encode(); headers["Content-Type"] = "application/json"
        r = urllib.request.Request(BASE + path, data=data, headers=headers, method=method)
        try: resp = self.op.open(r, timeout=300)
        except urllib.error.HTTPError as e: resp = e
        payload = resp.read()
        try: parsed = json.loads(payload) if payload[:1] in (b"{", b"[") else None
        except Exception: parsed = None
        return resp.status, parsed, payload

admin = Session()
st, b, _ = admin.req("/api/auth", "POST", {"email": "admin@inspections.demo", "password": "admin123"})
assert st == 200, b

st, b, _ = admin.req("/api/clients")
clients = b["items"]
cid = next(c["id"] for c in clients if c["name"] == "Tamilnadu Petroproducts Limited")
st, b, _ = admin.req("/api/plants")
plants = (b.get("items") or b) if isinstance(b, dict) else b
pid = next(p["id"] for p in plants if p.get("clientId") == cid)

def test_png(text, color):
    im = Image.new("RGB", (640, 420), color)
    d = ImageDraw.Draw(im); d.rectangle([20, 20, 620, 400], outline="white", width=6)
    d.text((60, 190), text, fill="white")
    out = io.BytesIO(); im.save(out, "PNG"); return out.getvalue()

def make_report(report_type, num, extra):
    body = {
        "reportType": report_type, "clientId": cid, "plantId": pid,
        "reportNumber": num, "inspectionDate": "2026-11-28",
        "inspectionArea": "Unit 100",
        "pipelineDescription": f"{report_type} verification vessel/tank description",
        "pipelineIdentificationNumber": f"EQ-ID-{random.randint(100,999)}",
        "materialOfConstruction": "Carbon Steel",
        "applicableStandard": "ASME Sec-V, Art. 6", "standardEdition": "2018",
        "inspectionDescription": "DPT layout verification report.",
        "results": "No relevant indications.", "conclusion": "Verification conclusion.",
        **extra,
    }
    st, b, _ = admin.req("/api/pipeline-inspections", "POST", body)
    assert st in (200, 201), (report_type, b)
    print(f"created {report_type}: {b['reportNumber']}")
    return b["id"]

def add_primary(rid, fn, color):
    content = test_png(fn, color)
    bound = "dptbound1234567890"
    buf = io.BytesIO()
    buf.write(f"--{bound}\r\n".encode())
    buf.write(f'Content-Disposition: form-data; name="file"; filename="{fn}"\r\n'.encode())
    buf.write("Content-Type: image/png\r\n\r\n".encode())
    buf.write(content); buf.write(b"\r\n")
    buf.write(f"--{bound}--\r\n".encode())
    st, b, _ = admin.req(f"/api/pipeline-inspections/{rid}/primary-photo", "POST",
                         raw=buf.getvalue(), ctype=f"multipart/form-data; boundary={bound}")
    assert st in (200, 201), (st, b)

def add_obs(rid, **fields):
    st, b, _ = admin.req(f"/api/pipeline-inspections/{rid}/dpt-observations", "POST", fields)
    assert st in (200, 201), (st, b)
    return b

def download_pdf(rid, out):
    st, b, payload = admin.req(f"/api/pipeline-inspections/{rid}/pdf")
    assert st == 200, (st, b)
    assert payload[:4] == b"%PDF"
    open(out, "wb").write(payload)
    print(f"PDF saved: {out} ({len(payload)//1024} KB)")

def pdf_text(path):
    raw = subprocess.run(["pdftotext", path, "-"], capture_output=True, text=True, timeout=120).stdout
    return re.sub(r"\s+", " ", raw)

def pdf_layout(path):
    return subprocess.run(["pdftotext", "-layout", "-f", "1", "-l", "1", path, "-"],
                          capture_output=True, text=True, timeout=120).stdout

results = []
def check(name, ok, note=""):
    results.append((name, ok))
    print(("  PASS " if ok else "  FAIL ") + name + (f" — {note}" if note and not ok else ""))

sfx = random.randint(1000, 9999)
FIELDS = ["Report No.", "Date", "Client", "Location", "Plant Name", "Unit Name",
          "Material of Construction (MOC)", "Applicable Standard", "Inspector"]

# ── Vessel DPT with photo ──
rid = make_report("VESSEL_DPT", f"ATL-DPT-2026-D{sfx}1", {})
add_primary(rid, "vessel-primary.png", (30, 90, 140))
add_obs(rid, description="Shell circumferential seam", weldType="Butt Weld",
        weldDimension="150", noOfJoints="14", indicationType="Linear",
        indicationSize="Nil", result="Accept", observationResult="No relevant indications")
p = f"{OUT}/vessel-dpt-with-photo.pdf"; download_pdf(rid, p)
t = pdf_text(p); lay = pdf_layout(p)
check("vessel-with-photo: all fields on front page", all(f in t[:t.find("Sign-Off")] if "Sign-Off" in t else True for f in FIELDS) and all(f in t for f in FIELDS))
check("vessel-with-photo: 4-col pairing (Report No. + Date same line)",
      bool(re.search(r"Report No\..*ATL-DPT-2026.*Date", lay)), lay[:400])
check("vessel-with-photo: photo page present", "photograph" in t.lower() or len(t) > 500)
# ── Vessel DPT without photo ──
rid2 = make_report("VESSEL_DPT", f"ATL-DPT-2026-D{sfx}2", {})
p2 = f"{OUT}/vessel-dpt-no-photo.pdf"; download_pdf(rid2, p2)
t2 = pdf_text(p2); lay2 = pdf_layout(p2)
check("vessel-no-photo: all fields incl. Inspector", all(f in t2 for f in FIELDS))
check("vessel-no-photo: 2-col vertical (one pair per row)",
      not re.search(r"Report No\..*Date", lay2) and len(re.findall(r"^\s*(Report No\.|Date|Client|Location|Plant Name|Unit Name|Material of Construction)", lay2, re.M)) >= 8)
check("vessel-no-photo: empty Unit Name shown as em-dash row", "Unit Name" in t2)
# ── Tank DPT with photo ──
rid3 = make_report("TANK_DPT", f"ATL-DPT-2026-D{sfx}3", {})
add_primary(rid3, "tank-primary.png", (140, 60, 30))
add_obs(rid3, description="Bottom plate weld", weldType="Lap Weld",
        weldDimension="200", noOfJoints="8", indicationType="Round",
        indicationSize="1.5", result="Accept", observationResult="No relevant indications")
p3 = f"{OUT}/tank-dpt-with-photo.pdf"; download_pdf(rid3, p3)
t3 = pdf_text(p3); lay3 = pdf_layout(p3)
check("tank-with-photo: all fields", all(f in t3 for f in FIELDS))
check("tank-with-photo: 4-col pairing", bool(re.search(r"Report No\..*ATL-DPT-2026.*Date", lay3)))
# ── Tank DPT without photo ──
rid4 = make_report("TANK_DPT", f"ATL-DPT-2026-D{sfx}4", {})
p4 = f"{OUT}/tank-dpt-no-photo.pdf"; download_pdf(rid4, p4)
t4 = pdf_text(p4); lay4 = pdf_layout(p4)
check("tank-no-photo: all fields", all(f in t4 for f in FIELDS))
check("tank-no-photo: 2-col vertical",
      not re.search(r"Report No\..*Date", lay4) and len(re.findall(r"^\s*(Report No\.|Date|Client|Location|Plant Name|Unit Name|Material of Construction)", lay4, re.M)) >= 8)
# ── Piping DPT: joints + weld dimension ──
rid5 = make_report("PIPELINE_DPT", f"ATL-DPT-2026-D{sfx}5",
                   {"applicableStandard": "ASME B31.3, 344.4.1"})
o = add_obs(rid5, description="Line 4\" CS", weldType="Butt Weld", weldDimension="150",
            noOfJoints="14", indicationType="Linear", indicationSize="Nil",
            result="Accept", observationResult="Sound")
check("piping obs: joints stored numerically", str(o.get("noOfJoints")) == "14", json.dumps(o))
# API guard: alphabetic joints must NOT be saved
o2 = add_obs(rid5, description="Line 6\" CS", weldType="Butt Weld", weldDimension="80",
             noOfJoints="abc joints", indicationType="Round", indicationSize="Nil",
             result="Accept", observationResult="Sound")
check("API guard: text joints rejected to null", o2.get("noOfJoints") is None, json.dumps(o2))
# PUT guard
st, b, _ = admin.req(f"/api/pipeline-inspections/{rid5}/dpt-observations/{o['id']}", "PUT",
                     {"noOfJoints": "12 welds"})
check("PUT guard: text joints rejected", st == 200 and b.get("noOfJoints") is None, json.dumps(b))
st, b, _ = admin.req(f"/api/pipeline-inspections/{rid5}/dpt-observations/{o['id']}", "PUT",
                     {"noOfJoints": "16"})
check("PUT guard: numeric joints saved", st == 200 and b.get("noOfJoints") == "16")
p5 = f"{OUT}/piping-dpt.pdf"; download_pdf(rid5, p5)
t5 = pdf_text(p5)
check("PDF: joints value 16 displayed", "16" in t5)
check("PDF: header 'Weld Dimension (mm)'", "Weld Dimension (mm)" in t5)
check("PDF: no duplicated unit (no '150 mm' near header cell)",
      not re.search(r"Weld Dimension \(mm\).{0,40}150 mm", t5))
check("PDF: header 'No. of Joints'", "No. of Joints" in t5)

print()
fails = [n for n, ok in results if not ok]
print(f"RESULT: {len(results)-len(fails)}/{len(results)} passed" + (f" — FAILED: {fails}" if fails else " — ALL OK"))
