#!/usr/bin/env python3
"""Round 12 verification — Metro PDFs: header address x4, pinned approvals
footer, no overlap, tables. (Multi-image upload is tested in the browser.)"""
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

ADDR = "No.249, 2nd Main Road, East Avenue, Korattur, Chennai - 600080"
OLD_ADDR = "Second Main Road"
PAGE_H = 841.89
MARGIN = 30.0
FOOTER_TOP = PAGE_H - MARGIN - 142  # 669.89 — approvals heading sits here
failures = []

cases = [
    ("ATL/MTR-MPT/2026/HSYNC", "METRO_MPT"),
    ("001", "METRO_DPT"),
    ("ATL/MTR-UT/2026/HSYNC", "METRO_UT"),
    ("ATL/MTR-WPQT/2026/HSYNC", "METRO_WPQT"),
]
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

    if ADDR not in t1.replace("\n", " "):
        failures.append(f"{rtype}: new company address missing on page 1")
    if OLD_ADDR in "".join(p.get_text() for p in doc):
        failures.append(f"{rtype}: old address text still present")
    if "ARUNTECH INDUSTRIAL SERVICES PRIVATE LIMITED" not in t1:
        failures.append(f"{rtype}: company name missing")

    # approvals footer: on the LAST page, heading at the pinned position,
    # complete block, nothing below it except the Date row, nothing above it
    last = doc[-1]
    words = last.get_text("words")
    ap = [w for w in words if w[4] == "Approvals"]
    if not ap:
        failures.append(f"{rtype}: approvals heading not found on the last page")
    else:
        ay = ap[0][1]
        if rtype == "METRO_DPT" and abs(ay - (FOOTER_TOP + 5)) > 6:
            failures.append(f"{rtype}: approvals heading at y={ay:.1f}, expected ~{FOOTER_TOP + 5:.1f}")
        # complete block: all six labels present on the same page
        for lbl in ("Inspected", "Approved", "Organization", "Name", "Signature", "Date"):
            if not any(w[4] == lbl for w in words):
                failures.append(f"{rtype}: approvals row '{lbl}' missing on the last page")
        # no overlap: content words (excluding the footer block itself) must
        # end above footerTop - 8
        content_bottom = max((w[3] for w in words if w[1] < ay - 10), default=0)
        if content_bottom > FOOTER_TOP - 8:
            failures.append(f"{rtype}: content reaches y={content_bottom:.1f}, footer starts {FOOTER_TOP:.1f} (overlap)")
        # footer must not spill past the bottom margin
        date_words = [w for w in words if w[4] == "Date" and w[1] > ay]
        if date_words and date_words[0][3] > PAGE_H - MARGIN + 2:
            failures.append(f"{rtype}: footer Date row beyond the bottom margin")

    # fonts: 10pt tables + letterhead/footer sizes only
    sizes = Counter()
    for pg in doc:
        for blk in pg.get_text("dict")["blocks"]:
            for line in blk.get("lines", []):
                for span in line["spans"]:
                    sizes[round(span["size"], 1)] += len(span["text"])
    old = {k: v for k, v in sizes.items() if k in (8.5, 9.0, 9.5)}
    if old:
        failures.append(f"{rtype}: old font sizes {old}")

    n_pages = len(doc)
    print(f"  {rtype:<11} addr=Y pages={n_pages} approvalsY={ap[0][1]:.1f}" if ap else f"  {rtype} FAILED")
    doc.close()

# stored times render (legacy "10 MIN")
d = fitz.open("download/preview/metro/metro-dpt-001.pdf")
t = d[0].get_text().replace("  ", " ")
if "10 MIN" not in t:
    failures.append("DPT: legacy '10 MIN' value not rendered")
if failures:
    print("FAILURES:")
    for f in failures:
        print("  ✗", f)
    raise SystemExit(1)
print("ROUND-12 PDF CHECKS PASSED")
