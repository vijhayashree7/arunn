#!/usr/bin/env python3
"""Create Tank + Vessel DPT test reports for the header/photo/dropdown/numeric
verification: photos with and without captions, certificates, DPT parameters
with dropdown + numeric values, primary photo."""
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
    try:
        resp = op.open(r, timeout=600)
    except urllib.error.HTTPError as e:
        resp = e
    jar.extract_cookies(resp, resp)
    return resp.status, resp.read()

def jparse(b):
    try:
        return json.loads(b)
    except Exception:
        return {}

st, _ = req("/api/auth", "POST", {"email": "admin@inspections.demo", "password": "admin123"})
st, body = req("/api/clients")
clients = jparse(body)
clients = clients if isinstance(clients, list) else next(v for v in clients.values() if isinstance(v, list))
c = next(x for x in clients if "Raftaar" in x["name"])
CLIENT_ID = c["id"]
PLANT_ID = c["plants"][0]["id"]
stamp = str(int(time.time()))
state = {}

def create(label, rtype):
    st, body = req("/api/pipeline-inspections", "POST", {
        "reportType": rtype,
        "reportNumber": f"TV-{label}-{stamp}",
        "title": f"TV verify {label}",
        "clientId": CLIENT_ID, "plantId": PLANT_ID,
        "inspectionDate": "2026-11-24",
        "generalInformation": "Tank/Vessel verification report.",
        "applicableStandard": "ASME Sec VIII Div 1", "standardEdition": "2021",
        "pipelineDescription": "Vertical storage tank shell weld seam",
        "pipelineIdentificationNumber": "EQ-ID-77",
        "materialOfConstruction": "SA-516 Gr. 70",
        "dptSurfaceTemperature": "28",
        "dptDryingTimeAfterPreCleaning": "5",
        "dptMethodOfApplyingPenetrant": "Spray",
        "dptMethodOfRemovingExcessPenetrant": "Solvent Wiping",
        "dptMethodOfApplyingDeveloper": "Spray",
        "dptPenetratingTime": "10",
        "dptDevelopmentTime": "7",
        "dptInterpretationTime": "10",
        "tdptSurfaceTemperature": "26",
        "tdptDryingTimeAfterPreCleaning": "4",
        "tdptMethodOfApplyingPenetrant": "Spray",
        "tdptMethodOfRemovingExcessPenetrant": "Solvent Wiping",
        "tdptPenetratingTime": "12",
    })
    assert st in (200, 201), (st, body[:300])
    rid = jparse(body)["id"]
    state[label] = rid
    print(f"[{label}] {rtype} {rid}")

def add_obs(rid, prefix, i):
    st, body = req(f"/api/pipeline-inspections/{rid}/dpt-observations", "POST", {
        "description": f"Shell weld W-{i:02d}", "weldType": "Butt Weld" if i % 2 else "Fillet Weld",
        "weldDimension": f"{150 + i * 3}", "indicationType": "Rounded Indication" if i % 2 else "Linear Indication",
        "indicationSize": "2.5" if i % 2 else "Nil",
        "observationResult": "Indication accepted" if i % 2 else "No relevant indication",
    })
    assert st in (200, 201), (st, body[:200])

rid_t = create("TANK", "TANK_DPT")
import json as _json
tdpt_rows = [
  {"partDetails": "Shell weld W-01", "idNo": "1", "weldType": "Butt Weld", "customWeldType": "",
   "weldDimension": "150", "indicationType": "Linear Indication", "indicationSize": "Nil",
   "observationResult": "No relevant indication"},
  {"partDetails": "Shell weld W-02", "idNo": "2", "weldType": "Fillet Weld", "customWeldType": "",
   "weldDimension": "153", "indicationType": "Rounded Indication", "indicationSize": "2.5",
   "observationResult": "Indication accepted"},
]
st, body = req(f"/api/pipeline-inspections/{rid_t}", "PUT", {"tdptObservationRows": _json.dumps(tdpt_rows)})
print("  tdptRows PUT:", st)
# gallery: 2 captioned + 1 uncaptioned
req(f"/api/pipeline-inspections/{rid_t}/photos", "POST",
    raw=open(f"{ASSETS}/photo1.jpg", "rb").read(), raw_filename="photo1.jpg",
    raw_mime="image/jpeg", body={"caption": "Dye penetrant applied on shell weld W-01"})
req(f"/api/pipeline-inspections/{rid_t}/photos", "POST",
    raw=open(f"{ASSETS}/photo2.jpg", "rb").read(), raw_filename="photo2.jpg",
    raw_mime="image/jpeg", body={"caption": "Developer bleed-out indication close-up"})
req(f"/api/pipeline-inspections/{rid_t}/photos", "POST",
    raw=open(f"{ASSETS}/photo3.jpg", "rb").read(), raw_filename="photo3.jpg",
    raw_mime="image/jpeg", body={})  # NO caption
req(f"/api/pipeline-inspections/{rid_t}/photos", "POST",
    raw=open(f"{ASSETS}/photo1.jpg", "rb").read(), raw_filename="primary_tank.jpg",
    raw_mime="image/jpeg", body={"category": "PRIMARY", "caption": "Tank shell weld before testing"})
req(f"/api/pipeline-inspections/{rid_t}/certificates", "POST",
    raw=open(f"{ASSETS}/eq1.png", "rb").read(), raw_filename="eq1.png", raw_mime="image/png",
    body={"category": "EQUIPMENT", "title": "UT flaw detector calibration", "caption": ""})

rid_v = create("VESSEL", "VESSEL_DPT")
add_obs(rid_v, "vdpt", 1)
req(f"/api/pipeline-inspections/{rid_v}/photos", "POST",
    raw=open(f"{ASSETS}/photo2.jpg", "rb").read(), raw_filename="photo2.jpg",
    raw_mime="image/jpeg", body={"caption": "Vessel nozzle weld penetrant test"})
req(f"/api/pipeline-inspections/{rid_v}/photos", "POST",
    raw=open(f"{ASSETS}/photo3.jpg", "rb").read(), raw_filename="photo3.jpg",
    raw_mime="image/jpeg", body={})  # NO caption
req(f"/api/pipeline-inspections/{rid_v}/photos", "POST",
    raw=open(f"{ASSETS}/photo2.jpg", "rb").read(), raw_filename="primary_vessel.jpg",
    raw_mime="image/jpeg", body={"category": "PRIMARY"})  # default caption — must NOT print
req(f"/api/pipeline-inspections/{rid_v}/certificates", "POST",
    raw=open(f"{ASSETS}/p1.png", "rb").read(), raw_filename="p1.png", raw_mime="image/png",
    body={"category": "PERSONNEL", "title": "NDT Level 2 certificate", "caption": ""})

json.dump({"stamp": stamp, **state}, open(f"{OUT}/tv_state.json", "w"), indent=1)
print("state saved")
