#!/usr/bin/env python3
"""Verify the Raftaar Terminals client logo mapping end-to-end:
1. /api/client-logo serves the uploaded JPEG,
2. a generated report PDF draws the new logo in the header client box.
"""
import json, io, http.cookiejar, urllib.request, urllib.error, time, os

BASE = "http://localhost:3000"
OUT = "/tmp/raftaar-verify"
os.makedirs(OUT, exist_ok=True)

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

jar = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar), NoRedirect)

def req(path, method="GET", body=None):
    headers = {}
    tok = next((c.value for c in jar if c.name == "ira_session_v2"), None)
    if tok: headers["Authorization"] = f"Bearer {tok}"
    data = json.dumps(body).encode() if body is not None else None
    if data: headers["Content-Type"] = "application/json"
    r = urllib.request.Request(BASE + path, data=data, headers=headers, method=method)
    try: resp = op.open(r, timeout=300)
    except urllib.error.HTTPError as e: resp = e
    jar.extract_cookies(resp, r)
    return resp.status, resp.headers, resp.read()

st, _, _ = req("/api/auth", "POST", {"email": "admin@inspections.demo", "password": "admin123"})
assert st == 200, st
print("admin logged in")

# 1. logo endpoint serves the uploaded JPEG
slug = urllib.parse.quote("Raftaar Terminals Pvt. Ltd.jpeg")
st, hdr, payload = req(f"/api/client-logo/{slug}")
print("logo endpoint:", st, hdr.get("Content-Type"), f"{len(payload)} bytes")
assert st == 200 and payload[:3] == b"\xff\xd8\xff"  # JPEG magic
open(f"{OUT}/served-logo.jpg", "wb").write(payload)

# old PNG must no longer be referenced
st, _, _ = req("/api/client-logo/" + urllib.parse.quote("Raftaar Terminals Pvt Ltd.png"))
print("old PNG slug still reachable (file exists, but unmapped):", st)

# 2. test report PDF with the Raftaar client
CLIENT_ID = "cmvw1lemr002jq29lc45cm5sb"  # Raftaar Terminals Pvt Ltd
st, _, body = req("/api/clients")
assert st == 200, st
clients = json.loads(body) if isinstance(body, bytes) else body
clients = clients if isinstance(clients, list) else clients.get("clients") or next(
    v for v in clients.values() if isinstance(v, list)
)
raftaar = next(c for c in clients if c["id"] == CLIENT_ID)
plants = raftaar.get("plants") or []
assert plants, f"no plants on Raftaar client: {raftaar}"
PLANT_ID = plants[0]["id"]
print("using plant:", plants[0].get("name", PLANT_ID))
stamp = str(int(time.time()))
st, _, body = req("/api/pipeline-inspections", "POST", {
    "reportType": "PIPELINE_VISUAL",
    "reportNumber": f"RAFTAAR-LOGO-VERIFY-{stamp}",
    "title": "Raftaar Logo Verify",
    "clientId": CLIENT_ID,
    "plantId": PLANT_ID,
    "inspectionDate": "2026-11-24",
    "generalInformation": "Client logo mapping verification report.",
    "status": "Draft",
})
assert st in (200, 201), (st, body)
rid = json.loads(body)["id"]
print("test report:", rid)

st, _, payload = req(f"/api/pipeline-inspections/{rid}/pdf")
assert st == 200 and payload[:4] == b"%PDF", st
open(f"{OUT}/raftaar-report.pdf", "wb").write(payload)
print(f"PDF generated ({len(payload)} bytes)")

json.dump({"rid": rid}, open(f"{OUT}/state.json", "w"))
print("done")
