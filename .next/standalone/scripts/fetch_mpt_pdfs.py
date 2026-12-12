#!/usr/bin/env python3
"""Download one PDF per MPT report type (read-only) into /tmp/mpt_audit/."""
import json, http.cookiejar, urllib.request, os, sqlite3, sys

BASE = "http://localhost:3000"
OUT = "/tmp/mpt_audit"
os.makedirs(OUT, exist_ok=True)

jar = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
op.open(urllib.request.Request(BASE + "/api/auth",
    data=json.dumps({"email": "admin@inspections.demo", "password": "admin123"}).encode(),
    headers={"Content-Type": "application/json"}, method="POST"))
tok = next((c.value for c in jar if c.name == "ira_session_v2"), None)
print("auth ok", bool(tok))

def fetch(url):
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {tok}"})
    return op.open(req, timeout=180).read()

# pick a recent report per type (header/table alignment renders regardless)
c = sqlite3.connect("/home/z/my-project/db/custom.db")
picks = []
for t in ("PIPELINE_MPT", "VESSEL_MPT", "TANK_MPT"):
    rows = c.execute(
        "SELECT id, reportNumber FROM PipelineInspection "
        "WHERE reportType=? ORDER BY updatedAt DESC LIMIT 3", (t,)).fetchall()
    picks.append((t, rows))
print(picks)

for t, rows in picks:
    for rid, num in rows[:1]:
        try:
            payload = fetch(f"{BASE}/api/pipeline-inspections/{rid}/pdf")
            path = f"{OUT}/{t}.pdf"
            with open(path, "wb") as f:
                f.write(payload)
            print(t, num, len(payload), "->", path)
        except Exception as e:
            print(t, num, "ERR", repr(e)[:120])

# metro MPT: pick the one with largest formState
rows = c.execute(
    "SELECT id, reportNumber, LENGTH(formState) FROM MetroInspection "
    "WHERE reportType='METRO_MPT' ORDER BY LENGTH(formState) DESC LIMIT 3").fetchall()
print("metro", rows)
if rows:
    rid, num, sz = rows[0]
    try:
        payload = fetch(f"{BASE}/api/metro-inspections/{rid}/pdf")
        path = f"{OUT}/METRO_MPT.pdf"
        with open(path, "wb") as f:
            f.write(payload)
        print("METRO_MPT", num, len(payload), "->", path)
    except Exception as e:
        print("METRO_MPT", num, "ERR", repr(e)[:120])
