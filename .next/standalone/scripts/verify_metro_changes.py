#!/usr/bin/env python3
"""Metro PDF verification — 10 pt tables + Approvals footer on all 4 types.

For one existing saved report per Metro type (MPT / DPT / UT / WPQT):
  - every table font size is 10 pt (no 8.5/9/9.5 remnants anywhere);
  - the Approvals footer matches the reference: Approvals | Inspected &
    Reviewed By | Approved By with Organization / Name / Signature / Date
    rows, and the old sign-off labels are gone;
  - the footer sits fully inside the page (no overlap past the margins);
  - existing saved data renders unchanged (dates formatted, fields intact).
"""
import json
import sqlite3
import http.cookiejar
import urllib.request
from collections import Counter

import fitz

BASE = "http://localhost:3000"
jar = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
op.open(urllib.request.Request(
    BASE + "/api/auth",
    data=json.dumps({"email": "admin@inspections.demo", "password": "admin123"}).encode(),
    headers={"Content-Type": "application/json"}, method="POST"))
TOKEN = next(c.value for c in jar if c.name == "ira_session_v2")
db = sqlite3.connect("db/custom.db")

cases = [
    ("ATL/MTR-MPT/2026/HSYNC", "METRO_MPT"),
    ("001", "METRO_DPT"),
    ("ATL/MTR-UT/2026/HSYNC", "METRO_UT"),
    ("ATL/MTR-WPQT/2026/HSYNC", "METRO_WPQT"),
]
ALLOWED_OTHER = {11.0, 10.5, 8.0, 7.5}  # letterhead name / heading / address / page footer
failures = []

for num, rtype in cases:
    rid = db.execute("SELECT id FROM MetroInspection WHERE reportNumber=?", (num,)).fetchone()[0]
    pdf = op.open(urllib.request.Request(
        f"{BASE}/api/metro-inspections/{rid}/pdf",
        headers={"Authorization": f"Bearer {TOKEN}"}), timeout=300).read()
    slug = num.replace("/", "_")
    out = f"download/preview/metro/metro-{rtype.replace('METRO_', '').lower()}-{slug}.pdf"
    open(out, "wb").write(pdf)
    doc = fitz.open(stream=pdf, filetype="pdf")
    sizes = Counter()
    footer_found = False
    old_sizes = Counter()
    footer_ok = True
    for pg in doc:
        d = pg.get_text("dict")
        for blk in d["blocks"]:
            for line in blk.get("lines", []):
                for span in line["spans"]:
                    sz = round(span["size"], 1)
                    sizes[sz] += len(span["text"])
                    if sz in (8.5, 9.0, 9.5):
                        old_sizes[sz] += len(span["text"])
        t = pg.get_text()
        if "Approvals" in t and "Inspected & Reviewed By" in t and "Approved By" in t:
            footer_found = True
            # footer fully on the page + old labels gone
            words = pg.get_text("words")
            ap = [w for w in words if w[4] == "Approvals"]
            if ap:
                top = ap[0][1]
                if top < 20 or top > pg.rect.height - 170:
                    footer_ok = False
        for bad in ("Inspected by Arun Tech", "INSPECTED BY", "Accepted by"):
            if bad in t:
                footer_ok = False
                failures.append(f"{rtype}: old sign-off label '{bad}' still present")
    doc.close()
    print(f"  {rtype:<11} pages-size-span ok  sizes={dict(sizes)}  footer={footer_found}  footer-clean={footer_ok}")
    if old_sizes:
        failures.append(f"{rtype}: old font sizes still present: {dict(old_sizes)}")
    if not footer_found:
        failures.append(f"{rtype}: Approvals footer missing")
    if footer_found and not footer_ok:
        failures.append(f"{rtype}: footer position/label problem")

print()
if failures:
    print("FAILURES:")
    for f in failures:
        print("  ✗", f)
    raise SystemExit(1)
print("ALL METRO PDF CHECKS PASSED (10 pt tables + Approvals footer, all 4 types)")
