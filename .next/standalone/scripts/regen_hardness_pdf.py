#!/usr/bin/env python3
"""Re-download the PDF for the existing UTFIX/DEMO-HARDNESS-1 report."""
import json, urllib.request, http.cookiejar, sys

BASE = "http://localhost:3000"
cj = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
r = opener.open(urllib.request.Request(BASE + "/api/auth",
    data=json.dumps({"email": "admin@inspections.demo", "password": "admin123"}).encode(),
    headers={"Content-Type": "application/json"}, method="POST")); r.read()
tok = next(c.value for c in cj if c.name == "ira_session_v2")
H = {"Authorization": "Bearer " + tok}

req = urllib.request.Request(BASE + "/api/hardness?pageSize=50", headers=H)
items = json.loads(opener.open(req, timeout=60).read())["items"]
rep = next(x for x in items if x["reportNumber"] == "UTFIX/DEMO-HARDNESS-1")
pdf = opener.open(urllib.request.Request(BASE + f"/api/hardness/{rep['id']}/pdf", headers=H), timeout=180).read()
open("/home/z/my-project/download/UTFIX-DEMO-HARDNESS-1.pdf", "wb").write(pdf)
print(f"regenerated: {len(pdf)} bytes")
