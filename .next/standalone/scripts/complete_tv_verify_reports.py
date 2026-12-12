#!/usr/bin/env python3
"""Complete the already-created TV-TANK / TV-VESSEL verification reports:
observations, photos (with / without captions), primary photo, certificates.
Retries 404s with a short delay (create/query race in dev)."""
import json, time, http.cookiejar, urllib.request, urllib.error, uuid

BASE = "http://localhost:3000"
ASSETS = "/tmp/dpt-test/assets"
state = json.load(open("/tmp/dpt-test/tv_state.json"))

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

def retry(path, method="GET", body=None, raw=None, raw_filename=None, raw_mime=None, tries=4):
    for i in range(tries):
        st, b = req(path, method, body, raw, raw_filename, raw_mime)
        if st not in (404, 502, 503):
            return st, b
        time.sleep(1.2)
    return st, b

req("/api/auth", "POST", {"email": "admin@inspections.demo", "password": "admin123"})
rid_t = state["TANK"]
rid_v = state["VESSEL"]

# ── TANK observations (tdptObservationRows JSON column) ──
tdpt_rows = [
  {"partDetails": "Shell weld W-01", "idNo": "1", "weldType": "Butt Weld", "customWeldType": "",
   "weldDimension": "150", "indicationType": "Linear Indication", "indicationSize": "Nil",
   "observationResult": "No relevant indication"},
  {"partDetails": "Shell weld W-02", "idNo": "2", "weldType": "Fillet Weld", "customWeldType": "",
   "weldDimension": "153", "indicationType": "Rounded Indication", "indicationSize": "2.5",
   "observationResult": "Indication accepted"},
]
st, b = retry(f"/api/pipeline-inspections/{rid_t}", "PUT",
              {"tdptObservationRows": json.dumps(tdpt_rows),
               "pipelineDescription": "Vertical storage tank shell weld seam",
               "pipelineIdentificationNumber": "EQ-ID-77",
               "materialOfConstruction": "SA-516 Gr. 70",
               "tdptSurfaceTemperature": "26", "tdptDryingTimeAfterPreCleaning": "4",
               "tdptMethodOfApplyingPenetrant": "Spray",
               "tdptMethodOfRemovingExcessPenetrant": "Solvent Wiping",
               "tdptPenetratingTime": "12"})
print("tank PUT:", st)
st, b = retry(f"/api/pipeline-inspections/{rid_v}", "PUT",
              {"pipelineDescription": "Vertical pressure vessel shell + nozzle welds",
               "pipelineIdentificationNumber": "PV-ID-12",
               "materialOfConstruction": "SA-516 Gr. 70",
               "dptSurfaceTemperature": "28", "dptDryingTimeAfterPreCleaning": "5",
               "dptMethodOfApplyingPenetrant": "Spray",
               "dptMethodOfRemovingExcessPenetrant": "Solvent Wiping",
               "dptMethodOfApplyingDeveloper": "Spray", "dptPenetratingTime": "10",
               "dptDevelopmentTime": "7", "dptInterpretationTime": "10"})
print("vessel PUT:", st)

# ── VESSEL observation rows (DptObservation table) ──
st, b = retry(f"/api/pipeline-inspections/{rid_v}/dpt-observations", "POST", {
    "description": "Nozzle weld N-01", "weldType": "Fillet Weld", "weldDimension": "89",
    "indicationType": "Rounded Indication", "indicationSize": "2.5",
    "observationResult": "Indication accepted after repair",
})
print("vessel obs:", st)

# ── Photos ──
def add_photo(rid, fname, caption, primary=False):
    body = {"caption": caption}
    if primary: body["category"] = "PRIMARY"
    st, b = retry(f"/api/pipeline-inspections/{rid}/photos", "POST",
                  raw=open(f"{ASSETS}/{fname}", "rb").read(), raw_filename=fname,
                  raw_mime="image/jpeg", body=body)
    print("photo", fname, primary, "->", st)

add_photo(rid_t, "photo1.jpg", "Dye penetrant applied on shell weld W-01")
add_photo(rid_t, "photo2.jpg", "Developer bleed-out indication close-up")
add_photo(rid_t, "photo3.jpg", "")            # no caption
add_photo(rid_t, "photo1.jpg", "Tank shell weld before testing", primary=True)
add_photo(rid_v, "photo2.jpg", "Vessel nozzle weld penetrant test")
add_photo(rid_v, "photo3.jpg", "")            # no caption
add_photo(rid_v, "photo2.jpg", "", primary=True)  # default caption — must not print

# ── Certificates ──
def add_cert(rid, fname, cat, title):
    st, b = retry(f"/api/pipeline-inspections/{rid}/certificates", "POST",
                  raw=open(f"{ASSETS}/{fname}", "rb").read(), raw_filename=fname,
                  raw_mime="image/png", body={"category": cat, "title": title, "caption": ""})
    print("cert", title, "->", st)

add_cert(rid_t, "eq1.png", "EQUIPMENT", "UT flaw detector calibration")
add_cert(rid_v, "p1.png", "PERSONNEL", "NDT Level 2 certificate")
print("done")
