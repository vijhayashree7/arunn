#!/usr/bin/env python3
"""Re-download PDFs for the existing DPT test reports (state.json) and render
every page for visual inspection."""
import json, os, sys, http.cookiejar, urllib.request, urllib.error

BASE = "http://localhost:3000"
OUT = "/tmp/dpt-test"

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

jar = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar), NoRedirect)

def req(path):
    headers = {}
    tok = next((c.value for c in jar if c.name == "ira_session_v2"), None)
    if tok: headers["Authorization"] = f"Bearer {tok}"
    r = urllib.request.Request(BASE + path, headers=headers)
    try: resp = op.open(r, timeout=600)
    except urllib.error.HTTPError as e: resp = e
    jar.extract_cookies(resp, r)
    return resp.status, resp.read()

st, _ = req("/api/auth" if False else "/api/auth")  # placeholder
state = json.load(open(f"{OUT}/state.json"))

# login
import json as _j
r = urllib.request.Request(BASE + "/api/auth", data=_j.dumps({"email": "admin@inspections.demo", "password": "admin123"}).encode(),
                           headers={"Content-Type": "application/json"}, method="POST")
resp = op.open(r, timeout=60); jar.extract_cookies(resp, resp)

for label in ["S1", "S2", "S3", "S4", "S5", "S6"]:
    rid = state[label]
    st, payload = req(f"/api/pipeline-inspections/{rid}/pdf")
    assert st == 200 and payload[:4] == b"%PDF", (label, st, payload[:80])
    open(f"{OUT}/{label}.pdf", "wb").write(payload)
    print(f"[{label}] PDF {len(payload)} bytes OK")
print("done")
