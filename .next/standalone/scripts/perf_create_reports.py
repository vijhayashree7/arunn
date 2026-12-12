#!/usr/bin/env python3
"""Create PERF-S (small) and PERF-L (large) test reports for performance
measurement of the Review rendering path."""
import json, os, time, http.cookiejar, urllib.request, urllib.error, uuid

BASE = "http://localhost:3000"
OUT = "/tmp/dpt-test"
ASSETS = OUT + "/assets"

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
st, body = req("/api/clients")
clients = jparse(body)
clients = clients if isinstance(clients, list) else next(v for v in clients.values() if isinstance(v, list))
CLIENT_ID = next(c for c in clients if "Raftaar" in c["name"])["id"]
PLANT_ID = next(c for c in clients if "Raftaar" in c["name"])["plants"][0]["id"]
stamp = str(int(time.time()))
state = {}

def create(label):
    st, body = req("/api/pipeline-inspections", "POST", {
        "reportType": "PIPELINE_DPT", "reportNumber": f"PERF-{label}-{stamp}",
        "title": f"Perf {label}", "clientId": CLIENT_ID, "plantId": PLANT_ID,
        "inspectionDate": "2026-11-24", "generalInformation": "Performance verification report.",
        "applicableStandard": "ASME B36.10M", "standardEdition": "2021", "status": "Draft",
    })
    assert st in (200, 201), (st, body)
    rid = jparse(body)["id"]
    state[label] = rid
    print(f"[{label}] {rid}")
    return rid

def add_obs(rid, i):
    st, body = req(f"/api/pipeline-inspections/{rid}/dpt-observations", "POST", {
        "description": f"Weld seam W-{i:02d} near support {i}", "weldType": "Fillet Weld",
        "weldDimension": f"{100+i*7}", "indicationType": "Rounded Indication" if i % 3 else "Linear Indication",
        "indicationSize": f"{2+i%5} mm", "result": "Reject" if i == 7 else "Accept",
        "remarks": "Surface ground and re-tested" if i == 7 else "",
    })
    assert st in (200, 201), (st, body)

rid_s = create("S")
for i in range(1, 4):
    req(f"/api/pipeline-inspections/{rid_s}/photos", "POST",
        raw=open(f"{ASSETS}/photo1.jpg", "rb").read(), raw_filename="photo1.jpg",
        raw_mime="image/jpeg", body={"caption": f"Surface photo {i}"})
req(f"/api/pipeline-inspections/{rid_s}/certificates", "POST",
    raw=open(f"{ASSETS}/p1.png", "rb").read(), raw_filename="p1.png", raw_mime="image/png",
    body={"category": "PERSONNEL", "title": "NDT L2 cert", "caption": "Technician"})

rid_l = create("L")
for i in range(1, 15):
    add_obs(rid_l, i)
photos = ["photo1.jpg", "photo2.jpg", "photo3.jpg"] * 3  # 9 photos
for i, p in enumerate(photos, 1):
    req(f"/api/pipeline-inspections/{rid_l}/photos", "POST",
        raw=open(f"{ASSETS}/{p}", "rb").read(), raw_filename=p, raw_mime="image/jpeg",
        body={"caption": f"Dye penetrant inspection photo {i} — weld seam close-up"})
certs = [("eq1.png", "EQUIPMENT", "UT flaw detector cal"), ("eq2.png", "EQUIPMENT", "Thickness gauge cal"),
         ("p1.png", "PERSONNEL", "NDT L2 — tech a"), ("p2.png", "PERSONNEL", "NDT L2 — tech b"),
         ("eq_land.png", "EQUIPMENT", "Land survey cal")]
for f, cat, t in certs:
    req(f"/api/pipeline-inspections/{rid_l}/certificates", "POST",
        raw=open(f"{ASSETS}/{f}", "rb").read(), raw_filename=f, raw_mime="image/png",
        body={"category": cat, "title": t, "caption": t})

json.dump({"stamp": stamp, **state}, open(f"{OUT}/perf_state.json", "w"), indent=1)
print("state saved")
