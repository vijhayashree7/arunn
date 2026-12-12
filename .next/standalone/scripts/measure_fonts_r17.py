#!/usr/bin/env python3
"""Round 17 baseline — generate one PDF per report type and tally font
span sizes (pt) with sample text per size, to plan the standardization."""
import sqlite3
import http.cookiejar
import urllib.request
import json
from collections import Counter, defaultdict

import fitz

BASE = "http://localhost:3000"
OUT = "download/preview/r17"

jar = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
op.open(urllib.request.Request(
    BASE + "/api/auth",
    data=json.dumps({"email": "admin@inspections.demo", "password": "admin123"}).encode(),
    headers={"Content-Type": "application/json"}, method="POST"))
tok = next(c.value for c in jar if c.name == "ira_session_v2")
db = sqlite3.connect("db/custom.db")


def gen(url, out):
    pdf = op.open(urllib.request.Request(url, headers={"Authorization": f"Bearer {tok}"}),
                  timeout=300).read()
    open(out, "wb").write(pdf)
    return out


def tally(path):
    d = fitz.open(path)
    sizes = Counter()
    sample = defaultdict(set)
    for pg in d:
        for blk in pg.get_text("dict")["blocks"]:
            for line in blk.get("lines", []):
                for sp in line["spans"]:
                    s = round(sp["size"], 1)
                    sizes[s] += len(sp["text"].strip())
                    if len(sample[s]) < 3 and sp["text"].strip():
                        sample[s].add(sp["text"].strip()[:28])
    d.close()
    return sizes, sample


cases = []
for table, api, prefix in [("PipelineInspection", "pipeline-inspections", "p"),
                           ("MetroInspection", "metro-inspections", "m")]:
    for (rt,) in db.execute(f"SELECT DISTINCT reportType FROM {table}"):
        row = db.execute(
            f"SELECT id, reportNumber FROM {table} WHERE reportType=? "
            "ORDER BY (SELECT COUNT(*) FROM ReportPhoto WHERE "
            f"pipelineInspectionId={table}.id) DESC LIMIT 1", (rt,)).fetchone() \
            if table == "PipelineInspection" else \
            db.execute(f"SELECT id, reportNumber FROM {table} WHERE reportType=? "
                       "AND status!='Approved' LIMIT 1", (rt,)).fetchone()
        if row:
            cases.append((table, rt, row[0], row[1], api, prefix))

for table, rt, rid, num, api, prefix in cases:
    slug = num.replace("/", "_")[:34]
    out = f"{OUT}/{prefix}-{rt.replace('_', '-').lower()}-{slug}.pdf"
    try:
        gen(f"{BASE}/api/{api}/{rid}/pdf", out)
        sizes, sample = tally(out)
        dist = ", ".join(f"{s}pt×{c}" for s, c in sorted(sizes.items()))
        print(f"\n== {rt} ({num})")
        print(f"   {dist}")
        for s in sorted(sample):
            print(f"   {s:>5} : {sorted(sample[s])[:3]}")
    except Exception as e:
        print(f"\n== {rt} ({num}) FAILED: {e}")
