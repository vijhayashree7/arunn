#!/usr/bin/env python3
"""Verify the full review workflow on the UTFIX demo hardness report:
submit -> admin approve -> revise back to an editable state. Leaves the
report in 'Changes Pending Review'... no — revise returns Approved to an
editable revision; final state is reported. Also re-downloads the approved
PDF."""
import json, urllib.request, http.cookiejar, sys

BASE = "http://localhost:3000"
cj = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
r = opener.open(urllib.request.Request(BASE + "/api/auth",
    data=json.dumps({"email": "admin@inspections.demo", "password": "admin123"}).encode(),
    headers={"Content-Type": "application/json"}, method="POST")); r.read()
tok = next(c.value for c in cj if c.name == "ira_session_v2")
H = {"Authorization": "Bearer " + tok, "Content-Type": "application/json"}

def call(method, path, data=None):
    body = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(BASE + path, data=body, headers=H, method=method)
    return json.loads(opener.open(req, timeout=120).read())

rep = next(x for x in call("GET", "/api/hardness?pageSize=50")["items"]
           if x["reportNumber"] == "UTFIX/DEMO-HARDNESS-1")
rid = rep["id"]
print("start status:", rep["status"])

if rep["status"] in ("Draft", "Returned for Revision"):
    call("POST", f"/api/hardness/{rid}/actions", {"action": "submit"})
    print("after submit:", call("GET", f"/api/hardness/{rid}")["status"])

st = call("GET", f"/api/hardness/{rid}")["status"]
if st in ("Submitted for Review", "Changes Pending Review"):
    call("POST", f"/api/hardness/{rid}/actions", {"action": "approve"})
    print("after approve:", call("GET", f"/api/hardness/{rid}")["status"])

st = call("GET", f"/api/hardness/{rid}")["status"]
if st == "Approved":
    call("POST", f"/api/hardness/{rid}/actions", {"action": "revise"})
    final = call("GET", f"/api/hardness/{rid}")
    print("after revise:", final["status"], "| revision:", final["revisionNumber"])

pdf = opener.open(urllib.request.Request(BASE + f"/api/hardness/{rid}/pdf", headers={"Authorization": "Bearer " + tok}), timeout=180).read()
open("/home/z/my-project/download/UTFIX-DEMO-HARDNESS-1.pdf", "wb").write(pdf)
print(f"final PDF: {len(pdf)} bytes (%PDF={pdf[:4] == b'%PDF'})")
