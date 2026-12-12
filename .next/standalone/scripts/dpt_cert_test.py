#!/usr/bin/env python3
"""DPT certificate-layout test harness.

Creates DPT reports (PIPELINE_DPT / VESSEL_DPT / TANK_DPT) with the six
certificate combinations the user specified, uploads photos, downloads the
generated PDFs and renders every page for visual inspection.

Scenarios:
  S1 PIPELINE_DPT  1 EQUIPMENT + 1 PERSONNEL            (captions on both)
  S2 PIPELINE_DPT  1 EQUIPMENT + 2 PERSONNEL            (user's example)
  S3 PIPELINE_DPT  3 EQUIPMENT + 3 PERSONNEL, 3 photos  (mixed captions, 1 two-page PDF cert)
  S4 VESSEL_DPT    2 EQUIPMENT + 1 PERSONNEL            (odd total; one caption blank)
  S5 TANK_DPT      2 EQUIPMENT + 2 PERSONNEL            (different headings share pages)
  S6 PIPELINE_DPT  2 EQUIPMENT + 1 PERSONNEL            (all captions blank)

Writes /tmp/dpt-test/state.json {scenario: reportId} and PDFs in /tmp/dpt-test/.
"""
import json, os, time, http.cookiejar, urllib.request, urllib.error, uuid

BASE = "http://localhost:3000"
OUT = "/tmp/dpt-test"
ASSETS = OUT + "/assets"
os.makedirs(OUT, exist_ok=True)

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
        # multipart upload
        b = uuid.uuid4().hex
        parts = []
        for k, v in (body or {}).items():
            parts.append(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
        parts.append(
            f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="{raw_filename}"\r\n'
            f'Content-Type: {raw_mime}\r\n\r\n'.encode() + raw + b"\r\n")
        parts.append(f"--{b}--\r\n".encode())
        data = b"".join(parts)
        headers["Content-Type"] = f"multipart/form-data; boundary={b}"
    elif body is not None:
        data = json.dumps(body).encode(); headers["Content-Type"] = "application/json"
    r = urllib.request.Request(BASE + path, data=data, headers=headers, method=method)
    try: resp = op.open(r, timeout=600)
    except urllib.error.HTTPError as e: resp = e
    jar.extract_cookies(resp, r)
    return resp.status, resp.read()

def jparse(body):
    try: return json.loads(body)
    except Exception: return {}

# ── login ──
st, _ = req("/api/auth", "POST", {"email": "admin@inspections.demo", "password": "admin123"})
assert st == 200, st
print("admin logged in")

CLIENT_ID = "cmvw1lemr002jq29lc45cm5sb"   # Raftaar Terminals Pvt Ltd
PLANT_ID  = "cmvw1lems00rnq29lcbztv1e3"   # Mangalore Plant (from earlier run)

# discover plant id properly (client list embeds plants)
st, body = req("/api/clients")
clients = jparse(body)
clients = clients if isinstance(clients, list) else next(v for v in clients.values() if isinstance(v, list))
cl = next(c for c in clients if c["id"] == CLIENT_ID)
PLANT_ID = cl["plants"][0]["id"]
print("plant:", PLANT_ID)

def asset(name):
    mime = "application/pdf" if name.endswith(".pdf") else (
        "image/png" if name.endswith(".png") else "image/jpeg")
    return open(os.path.join(ASSETS, name), "rb").read(), name, mime

stamp = str(int(time.time()))
state = {}

def create_report(label, rtype):
    st, body = req("/api/pipeline-inspections", "POST", {
        "reportType": rtype,
        "reportNumber": f"DPT-CERT-{label}-{stamp}",
        "title": f"DPT Cert Layout {label}",
        "clientId": CLIENT_ID,
        "plantId": PLANT_ID,
        "inspectionDate": "2026-11-24",
        "generalInformation": "Certificate layout verification report.",
        "status": "Draft",
    })
    assert st in (200, 201), (st, body)
    rid = jparse(body)["id"]
    state[label] = rid
    print(f"[{label}] {rtype} -> {rid}")
    return rid

def upload_cert(rid, fname, category, title, caption=""):
    raw, fn, mime = asset(fname)
    st, body = req(f"/api/pipeline-inspections/{rid}/certificates", "POST", raw=raw,
        raw_filename=fn, raw_mime=mime,
        body={"category": category, "title": title, "caption": caption})
    assert st in (200, 201), (st, body, fname)
    cid = jparse(body)["id"]
    print(f"  cert {fname} [{category}] title='{title}' caption='{caption}' -> {cid}")
    return cid

def upload_photo(rid, fname, caption):
    raw, fn, mime = asset(fname)
    st, body = req(f"/api/pipeline-inspections/{rid}/photos", "POST", raw=raw,
        raw_filename=fn, raw_mime=mime, body={"caption": caption})
    assert st in (200, 201), (st, body, fname)
    print(f"  photo {fname} caption='{caption}'")

def download_pdf(label):
    rid = state[label]
    st, payload = req(f"/api/pipeline-inspections/{rid}/pdf")
    assert st == 200 and payload[:4] == b"%PDF", (st, payload[:80])
    pdf_path = f"{OUT}/{label}.pdf"
    open(pdf_path, "wb").write(payload)
    print(f"[{label}] PDF {len(payload)} bytes")
    return pdf_path

# ── S1: one cert in each section ──
rid = create_report("S1", "PIPELINE_DPT")
upload_cert(rid, "eq1.png", "EQUIPMENT", "Ultrasonic Flaw Detector — Cal Supplied", "Calibration certificate — UT machine")
upload_cert(rid, "p1.png",  "PERSONNEL", "NDT Level 2 — cert a", "Figure A — technician certification")
download_pdf("S1")

# ── S2: user's example — 1 equipment + 2 personnel ──
rid = create_report("S2", "PIPELINE_DPT")
upload_cert(rid, "eq2.png", "EQUIPMENT", "Thickness Gauge — Cal Supplied", "Calibration certificate — gauge")
upload_cert(rid, "p2.png",  "PERSONNEL", "NDT Level 2 — cert b", "Figure B — technician certification")
upload_cert(rid, "p3.png",  "PERSONNEL", "NDT Level 3 — cert c", "")
download_pdf("S2")

# ── S3: multiple in both + photos + a two-page PDF cert + blanks ──
rid = create_report("S3", "PIPELINE_DPT")
upload_cert(rid, "eq3.png",    "EQUIPMENT", "DPT Kit Chemicals — lot cert", "Visible dye batch certificate")
upload_cert(rid, "eq4.pdf",    "EQUIPMENT", "Megger — two page PDF cert", "Multi-page instrument certificate")
upload_cert(rid, "eq_land.png","EQUIPMENT", "Landscape scan of cal report", "")
upload_cert(rid, "p3.png",     "PERSONNEL", "NDT Level 3 — senior", "Level 3 approval certificate")
upload_cert(rid, "p1.png",     "PERSONNEL", "NDT Level 2 — tech one", "")
upload_cert(rid, "p2.png",     "PERSONNEL", "NDT Level 2 — tech two", "Second technician certificate")
upload_photo(rid, "photo1.jpg", "Dye applied on weld seam")
upload_photo(rid, "photo2.jpg", "Developed indications")
upload_photo(rid, "photo3.jpg", "Final cleaned surface")
download_pdf("S3")

# ── S4: odd total (3) on VESSEL_DPT ──
rid = create_report("S4", "VESSEL_DPT")
upload_cert(rid, "eq1.png", "EQUIPMENT", "Vessel cal cert — eq", "Calibration certificate")
upload_cert(rid, "eq2.png", "EQUIPMENT", "Vessel cal cert — eq 2", "")
upload_cert(rid, "p1.png",  "PERSONNEL", "NDT Level 2 — vessel tech", "Personnel certificate")
download_pdf("S4")

# ── S5: different headings sharing pages, TANK_DPT ──
rid = create_report("S5", "TANK_DPT")
upload_cert(rid, "eq3.png", "EQUIPMENT", "Tank gauge cal", "Gauge calibration certificate")
upload_cert(rid, "p1.png",  "PERSONNEL", "NDT Level 2 — tank tech a", "Technician A certificate")
upload_cert(rid, "eq_land.png", "EQUIPMENT", "Tank thickness meter cal", "")
upload_cert(rid, "p2.png",  "PERSONNEL", "NDT Level 2 — tank tech b", "")
download_pdf("S5")

# ── S6: every caption blank ──
rid = create_report("S6", "PIPELINE_DPT")
upload_cert(rid, "eq1.png", "EQUIPMENT", "Pipe cal cert — no caption", "")
upload_cert(rid, "p4.png",  "PERSONNEL", "NDT Level 2 — no caption", "")
download_pdf("S6")

json.dump({"stamp": stamp, **state}, open(f"{OUT}/state.json", "w"), indent=1)
print("state.json written")
