#!/usr/bin/env python3
"""Download PDFs for the verification reports. Usage: gen_verify_pdfs.py <tag>"""
import json, sys, hashlib, http.cookiejar, urllib.request

BASE = "http://localhost:3000"
tag = sys.argv[1]

class NR(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k): return None

jar = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar), NR)

def req(p, m="GET", b=None):
    h = {}
    t = next((c.value for c in jar if c.name == "ira_session_v2"), None)
    if t: h["Authorization"] = f"Bearer {t}"
    d = json.dumps(b).encode() if b else None
    if d: h["Content-Type"] = "application/json"
    r = urllib.request.Request(BASE + p, data=d, headers=h, method=m)
    resp = op.open(r, timeout=300)
    jar.extract_cookies(resp, resp)
    return resp.read()

req("/api/auth", "POST", {"email": "admin@inspections.demo", "password": "admin123"})
reports = {
  "PIPE_1234": "cmwulxmam0083oobd5k8jzxml",
  "PIPE_MPT_12": "cmwullmmr005joobdc60llauq",
  "TANK_DPT_3": "cmwujr43z00cioowrevxif9o3",
  "TANK_MPT_6": "cmwuduxjr0005oow8ijdw5x7x",
  "Vessel_DPT_08": "cmwud2rru0001oo655eii68pf",
}
for name, rid in reports.items():
    b = req(f"/api/pipeline-inspections/{rid}/pdf")
    open(f"/tmp/dpt-test/{tag}-{name}.pdf", "wb").write(b)
    print(tag, name, len(b), hashlib.md5(b).hexdigest()[:10])
