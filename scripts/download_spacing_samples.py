#!/usr/bin/env python3
"""Download a fresh sample PDF for each non-Metro module (covering every
pipeline branch family) after the heading→table spacing change."""
import json, urllib.request, http.cookiejar, sys

BASE = "http://localhost:3000"
cj = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
r = opener.open(urllib.request.Request(BASE + "/api/auth",
    data=json.dumps({"email": "admin@inspections.demo", "password": "admin123"}).encode(),
    headers={"Content-Type": "application/json"}, method="POST")); r.read()
tok = next(c.value for c in cj if c.name == "ira_session_v2")
H = {"Authorization": "Bearer " + tok}

# One representative per branch family + hardness/vbt/ect
wanted = [
    ("pipeline-inspections", "PIPELINE_THICKNESS", "piping-thickness"),
    ("pipeline-inspections", "PIPELINE_DPT", "piping-dpt"),
    ("pipeline-inspections", "VESSEL_MPT", "vessel-mpt"),
    ("pipeline-inspections", "VESSEL_UTM", "vessel-utm"),
    ("pipeline-inspections", "VESSEL_WELD_SCAN", "vessel-weldscan"),
    ("pipeline-inspections", "TANK_DPT", "tank-dpt"),
    ("pipeline-inspections", "TANK_UTM", "tank-utm"),
    ("vbt", None, "vbt"),
    ("ect", None, "ect"),
    ("hardness", None, "hardness"),
]
for module, rtype, slug in wanted:
    try:
        items = json.loads(opener.open(urllib.request.Request(
            BASE + f"/api/{module}?pageSize=100", headers=H), timeout=60).read())["items"]
    except Exception as e:
        print(f"{slug}: LIST ERR {e}"); continue
    rep = None
    if rtype:
        rep = next((x for x in items if x.get("reportType") == rtype), None)
    elif slug == "hardness":
        rep = next((x for x in items if "UTFIX" in x.get("reportNumber", "")), None)
    else:
        rep = items[0] if items else None
    if not rep:
        print(f"{slug}: no report"); continue
    try:
        pdf = opener.open(urllib.request.Request(
            BASE + f"/api/{module}/{rep['id']}/pdf", headers=H), timeout=180).read()
        out = f"/home/z/my-project/download/spacing-{slug}.pdf"
        open(out, "wb").write(pdf)
        print(f"{slug}: {rep['reportNumber']}  {len(pdf)//1024}KB -> {out}")
    except Exception as e:
        print(f"{slug}: PDF ERR {e}")
