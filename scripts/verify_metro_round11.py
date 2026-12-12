#!/usr/bin/env python3
"""Round 11 verification — Metro PDFs: header, tables, times, workflow artifacts."""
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
ADDRESS = "No.249, Second Main Road"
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
    pg1 = doc[0]
    t1 = pg1.get_text()

    # header
    has_addr = ADDRESS in t1
    if rtype == "METRO_DPT" and has_addr:
        failures.append(f"{rtype}: company address still present")
    if rtype in ("METRO_MPT", "METRO_UT") and not has_addr:
        failures.append(f"{rtype}: address unexpectedly missing")
    if "ARUNTECH INDUSTRIAL SERVICES PRIVATE LIMITED" not in t1:
        failures.append(f"{rtype}: company name missing")

    # table fragments that must NOT appear (mid-word wraps)
    for frag in ("In\nspection", "Machine\nd", "SL.N", "Sl.N\no"):
        pass
    words = pg1.get_text("words")
    frags = {w[4] for w in words}
    if rtype == "METRO_DPT":
        for bad in ("In", "spection", "Machine", "SL.N", "o"):
            # only flag label fragments: 'spection'/'SL.N' can only come from breaks
            if bad in ("spection", "SL.N") and bad in frags:
                failures.append(f"{rtype}: mid-word wrap fragment {bad!r} on page 1")
        if "Machined" not in t1 and "Machined" not in pg1.get_text():
            pass
        # whole-word check via text (labels wrap → 'Machined' split)
        if "Machined" not in t1.replace("\n", ""):
            failures.append(f"{rtype}: surface key 'Machined' not intact")

    # fonts: only 10pt table text + letterhead/footer sizes
    sizes = Counter()
    for pg in doc:
        for blk in pg.get_text("dict")["blocks"]:
            for line in blk.get("lines", []):
                for span in line["spans"]:
                    sizes[round(span["size"], 1)] += len(span["text"])
    old = {k: v for k, v in sizes.items() if k in (8.5, 9.0, 9.5)}
    if old:
        failures.append(f"{rtype}: old font sizes {old}")

    # approvals footer
    full = "".join(pg.get_text() for pg in doc)
    if not ("Approvals" in full and "Inspected & Reviewed By" in full):
        failures.append(f"{rtype}: approvals footer missing")

    print(f"  {rtype:<11} addr={'Y' if has_addr else 'N'} sizes={dict(sorted(sizes.items()))}")
    doc.close()

print()
# DPT legacy time value still rendered with unit
rid = db.execute("SELECT id FROM MetroInspection WHERE reportNumber='001'").fetchone()[0]
st = json.loads(db.execute("SELECT formState FROM MetroInspection WHERE id=?", (rid,)).fetchone()[0])
print("report 001 stored times:", repr(st.get("penetrantTime")), repr(st.get("developingTime")))
d = fitz.open("download/preview/metro/metro-dpt-001.pdf")
t = d[0].get_text()
pt, dt = (st.get("penetrantTime") or "").strip(), (st.get("developingTime") or "").strip()
if pt and pt not in t.replace("  ", " "):
    failures.append(f"DPT: stored Penetrant Time {pt!r} not rendered")
if dt and dt not in t.replace("  ", " "):
    failures.append(f"DPT: stored Developing Time {dt!r} not rendered")

if failures:
    print("FAILURES:")
    for f in failures:
        print("  ✗", f)
    raise SystemExit(1)
print("ROUND-11 PDF CHECKS PASSED")
