#!/usr/bin/env python3
"""Audit every MPT report's PDF for duplicated Testing Timing fields and
count duplicate section headings."""
import json, http.cookiejar, urllib.request, subprocess, tempfile, os, sqlite3

BASE = "http://localhost:3000"
jar = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
op.open(urllib.request.Request(BASE + "/api/auth",
    data=json.dumps({"email": "admin@inspections.demo", "password": "admin123"}).encode(),
    headers={"Content-Type": "application/json"}, method="POST"))
tok = next((c.value for c in jar if c.name == "ira_session_v2"), None)

c = sqlite3.connect("db/custom.db")
rows = c.execute("""SELECT id, reportNumber, status FROM PipelineInspection
    WHERE reportType IN ('PIPELINE_MPT','VESSEL_MPT','TANK_MPT')
    ORDER BY createdAt DESC LIMIT 10""").fetchall()

for rid, num, status in rows:
    try:
        r = urllib.request.Request(f"{BASE}/api/pipeline-inspections/{rid}/pdf",
                                   headers={"Authorization": f"Bearer {tok}"})
        payload = op.open(r, timeout=180).read()
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
            f.write(payload); path = f.name
        txt = subprocess.run(["pdftotext", path, "-"], capture_output=True, text=True, timeout=90).stdout
        os.unlink(path)
        print(f"{num} [{status}]: DevTime x{txt.count('Development Time')} "
              f"Interp x{txt.count('Interpretation Time')} Light x{txt.count('Lighting Equipment')} "
              f"TimingHeading x{txt.count('Testing Timing')}")
    except Exception as e:
        print(num, status, "ERR", repr(e)[:90])
