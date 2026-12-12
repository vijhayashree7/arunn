#!/usr/bin/env python3
"""Delete the verification test reports created by create_verify_reports.py."""
import json, http.cookiejar, urllib.request

BASE = "http://localhost:3000"
jar = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
op.open(urllib.request.Request(BASE + "/api/auth",
    data=json.dumps({"email": "admin@inspections.demo", "password": "admin123"}).encode(),
    headers={"Content-Type": "application/json"}, method="POST"))
TOK = next((c.value for c in jar if c.name == "ira_session_v2"), None)

ids = json.load(open("/tmp/verify_ids.json"))
for key, rid in ids.items():
    try:
        r = urllib.request.Request(f"{BASE}/api/pipeline-inspections/{rid}",
                                   method="DELETE",
                                   headers={"Authorization": f"Bearer {TOK}",
                                            "Content-Type": "application/json"})
        res = op.open(r, timeout=60)
        print(key, rid, res.status, res.read()[:60])
    except Exception as e:
        print(key, rid, "ERR", repr(e)[:120])
