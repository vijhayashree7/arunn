#!/usr/bin/env python3
"""End-to-end test for: Applicable Standards section, custom edition,
light-blue theme, page-based review parity.

Creates: T1 PIPELINE_DPT (certs+photos+custom edition), T2 PIPELINE_DPT with
14 observation rows (multi-page long table), T3 VESSEL_DPT, T4 TANK_DPT.
Downloads PDFs, renders pages, prints verification info.
"""
import json, os, time, http.cookiejar, urllib.request, urllib.error, uuid, subprocess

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

def jparse(b):
    try: return json.loads(b)
    except Exception: return {}

st, _ = req("/api/auth", "POST", {"email": "admin@inspections.demo", "password": "admin123"})
assert st == 200
st, body = req("/api/clients")
clients = jparse(body)
clients = clients if isinstance(clients, list) else next(v for v in clients.values() if isinstance(v, list))
CLIENT_ID = next(c for c in clients if "Raftaar" in c["name"])["id"]
PLANT_ID = next(c for c in clients if "Raftaar" in c["name"])["plants"][0]["id"]
stamp = str(int(time.time()))
state = {}

def create(label, rtype, edition=""):
    b = {
        "reportType": rtype, "reportNumber": f"STD-{label}-{stamp}",
        "title": f"Standards Theme {label}", "clientId": CLIENT_ID, "plantId": PLANT_ID,
        "inspectionDate": "2026-11-24", "generalInformation": "Verification report.",
        "applicableStandard": "ASME B36.10M", "status": "Draft",
    }
    if edition: b["standardEdition"] = edition
    st, body = req("/api/pipeline-inspections", "POST", b)
    assert st in (200, 201), (st, body)
    rid = jparse(body)["id"]
    state[label] = rid
    print(f"[{label}] {rtype} -> {rid}  edition={edition or '(none)'}")
    return rid

def add_obs(rid, i):
    st, body = req(f"/api/pipeline-inspections/{rid}/dpt-observations", "POST", {
        "description": f"Weld seam W-{i:02d} near support {i}", "weldType": "Fillet Weld",
        "weldDimension": f"{100+i*7}", "indicationType": "Rounded Indication" if i % 3 else "Linear Indication",
        "indicationSize": f"{2+i%5} mm", "result": "Reject" if i == 7 else "Accept",
        "remarks": "Surface ground and re-tested" if i == 7 else "",
    })
    assert st in (200, 201), (st, body)

# T1 — DPT + custom edition + certificates + photos
rid = create("T1", "PIPELINE_DPT", "2019 Addendum A")
def up_cert(fname, cat, title, caption=""):
    mime = "application/pdf" if fname.endswith(".pdf") else "image/png"
    st, body = req(f"/api/pipeline-inspections/{rid}/certificates", "POST",
        raw=open(f"{ASSETS}/{fname}", "rb").read(), raw_filename=fname, raw_mime=mime,
        body={"category": cat, "title": title, "caption": caption})
    assert st in (200, 201), (st, body)
up_cert("eq1.png", "EQUIPMENT", "UT flaw detector cal", "Calibration certificate — UT machine")
up_cert("p1.png", "PERSONNEL", "NDT Level 2 — tech a", "Technician certification")
for i, cap in enumerate(["Dye applied on weld seam", "Developed indications", "Final cleaned surface"], 1):
    st, body = req(f"/api/pipeline-inspections/{rid}/photos", "POST",
        raw=open(f"{ASSETS}/photo{i}.jpg", "rb").read(), raw_filename=f"photo{i}.jpg",
        raw_mime="image/jpeg", body={"caption": cap})
    assert st in (200, 201)

# Custom-edition guard: sending the literal word "Custom" must store null.
st, body = req(f"/api/pipeline-inspections/{rid}", "PATCH", {"standardEdition": "Custom"})
val = jparse(body).get("standardEdition", "?")
print(f"PATCH 'Custom' -> stored {val!r}  {'PASS' if val is None else 'FAIL'}")
st, body = req(f"/api/pipeline-inspections/{rid}", "PATCH", {"standardEdition": "2019 Addendum A"})
val = jparse(body).get("standardEdition", "?")
print(f"PATCH custom text -> stored {val!r}  {'PASS' if val == '2019 Addendum A' else 'FAIL'}")

# T2 — DPT with a long observations table (multi-page)
rid = create("T2", "PIPELINE_DPT")
for i in range(1, 15):
    add_obs(rid, i)
print("T2: 14 observation rows added")

# T3 / T4 — other DPT families
create("T3", "VESSEL_DPT", "2021")
create("T4", "TANK_DPT")

json.dump({"stamp": stamp, **state}, open(f"{OUT}/std_state.json", "w"), indent=1)

for label in ("T1", "T2", "T3", "T4"):
    rid = state[label]
    st, payload = req(f"/api/pipeline-inspections/{rid}/pdf")
    assert st == 200 and payload[:4] == b"%PDF", (label, st)
    open(f"{OUT}/{label}.pdf", "wb").write(payload)
    n = subprocess.run(["pdfinfo", f"{OUT}/{label}.pdf"], capture_output=True, text=True).stdout
    pages = next(l.split()[-1] for l in n.split("\n") if l.startswith("Pages"))
    print(f"[{label}] PDF {len(payload)} bytes, {pages} pages")
print("state.json written")
