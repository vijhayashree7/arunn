#!/usr/bin/env python3
"""Refresh the persisted (frozen) PDF of an Approved pipeline report.

The download route serves the frozen bytes for approved reports, so a
report approved before the 12pt font standardization keeps rendering the
old small scale forever. This script regenerates the PDF through the
application's own generation path (the API route -> gen-worker) and
rewrites the persisted file in place; report data, status and pdfPath
are unchanged.
"""
import sqlite3
import json
import os
import http.cookiejar
import urllib.request

jar = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
resp = op.open(urllib.request.Request(
    "http://localhost:3000/api/auth",
    data=json.dumps({"email": "admin@inspections.demo", "password": "admin123"}).encode(),
    headers={"Content-Type": "application/json"}, method="POST"))
tok = next(c.value for c in jar if c.name == "ira_session_v2")

db = sqlite3.connect("db/custom.db")
rows = db.execute(
    "SELECT id, reportNumber, reportType, pdfPath FROM PipelineInspection "
    "WHERE status='Approved' AND pdfPath IS NOT NULL AND pdfPath != ''"
).fetchall()

for rid, num, typ, path in rows:
    old = open(path, "rb").read()
    open(path + ".bak", "wb").write(old)
    # temporarily detach the persisted PDF so the route regenerates
    db.execute("UPDATE PipelineInspection SET pdfPath='' WHERE id=?", (rid,))
    db.commit()
    try:
        pdf = op.open(urllib.request.Request(
            f"http://localhost:3000/api/pipeline-inspections/{rid}/pdf",
            headers={"Authorization": f"Bearer {tok}"}), timeout=600).read()
    finally:
        # write fresh bytes to the SAME persisted path and restore the link
        if len(pdf) > 1000:
            open(path, "wb").write(pdf)
            print(f"{typ} {num}: refreshed {len(pdf)} bytes -> {path}")
        else:
            print(f"{typ} {num}: generation returned {len(pdf)} bytes — keeping .bak")
        db.execute("UPDATE PipelineInspection SET pdfPath=? WHERE id=?", (path, rid))
        db.commit()
db.close()
