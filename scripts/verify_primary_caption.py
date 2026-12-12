#!/usr/bin/env python3
"""Primary photo caption verification — actual downloaded PDFs.

States tested per report (Piping / Vessel / Tank):
  - freshly uploaded (stored default caption "Primary inspection photo")
    → front page shows NO caption text at all, never "FIGURE 1"
  - user caption set (verbatim, incl. special characters)
    → front page shows EXACTLY that caption, no figure label
  - photo aspect ratio still preserved (fit, never stretched)
  - other galleries' automatic numbering untouched:
      piping DPT gallery still numbers from FIGURE 2 (primary consumes 1),
      tank/vessel DPT gallery still numbers from FIGURE 1 (own scheme)
"""
import json
import random
import sqlite3
import http.cookiejar
import urllib.request

import fitz
from PIL import Image, ImageDraw

BASE = "http://localhost:3000"
jar = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
op.open(urllib.request.Request(
    BASE + "/api/auth",
    data=json.dumps({"email": "admin@inspections.demo", "password": "admin123"}).encode(),
    headers={"Content-Type": "application/json"}, method="POST"))
TOKEN = next(c.value for c in jar if c.name == "ira_session_v2")
db = sqlite3.connect("db/custom.db")


def rid_of(num):
    return db.execute("SELECT id FROM PipelineInspection WHERE reportNumber=?", (num,)).fetchone()[0]


def gen_pdf(rid):
    return op.open(urllib.request.Request(
        f"{BASE}/api/pipeline-inspections/{rid}/pdf",
        headers={"Authorization": f"Bearer {TOKEN}"}), timeout=300).read()


def make_photo(path):
    img = Image.new("RGB", (1200, 800), "#d8e8f0")
    d = ImageDraw.Draw(img)
    d.rectangle([20, 20, 1179, 779], outline="#336", width=6)
    img.save(path, "PNG")


def upload_photo(rid):
    buf = open(TEST_PHOTO, "rb").read()
    b = "----photob" + "".join(random.choices("0123456789abcdef", k=16))
    body = (
        f"--{b}\r\nContent-Disposition: form-data; name=\"file\"; "
        f"filename=\"test-inspection-photo.png\"\r\nContent-Type: image/png\r\n\r\n"
    ).encode() + buf + f"\r\n--{b}--\r\n".encode()
    op.open(urllib.request.Request(
        f"{BASE}/api/pipeline-inspections/{rid}/primary-photo", data=body,
        method="POST",
        headers={"Authorization": f"Bearer {TOKEN}",
                 "Content-Type": f"multipart/form-data; boundary={b}"}), timeout=120)


def delete_photo(rid):
    op.open(urllib.request.Request(
        f"{BASE}/api/pipeline-inspections/{rid}/primary-photo", method="DELETE",
        headers={"Authorization": f"Bearer {TOKEN}"}), timeout=120)


def set_first_primary_caption(rid, caption):
    row = db.execute(
        "SELECT id FROM ReportPhoto WHERE pipelineInspectionId=? AND category='PRIMARY' "
        "ORDER BY createdAt LIMIT 1", (rid,)).fetchone()
    assert row, "no PRIMARY photo row"
    db.execute("UPDATE ReportPhoto SET caption=? WHERE id=?", (caption, row[0]))
    db.commit()


def page1_info(pdf_bytes):
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    p1 = doc[0]
    text1 = p1.get_text()
    rects = [r for img in p1.get_images(full=True) for r in p1.get_image_rects(img[0])
             if r.width > 100 and r.height > 100]
    ratio = round(rects[0].width / rects[0].height, 3) if rects else None
    whole = "".join(pg.get_text() for pg in doc)
    doc.close()
    return text1, ratio, whole


TEST_PHOTO = "/tmp/test-inspection-photo.png"
make_photo(TEST_PHOTO)
failures = []

print("── freshly uploaded primary photo → blank caption, no FIGURE label ──")
blank_cases = [
    ("05", "VESSEL_WELD_SCAN (Vessel)"),
    ("1", "VESSEL_UTM (Vessel)"),
    ("06", "TANK_WELD_SCAN (Tank)"),
]
for num, label in blank_cases:
    rid = rid_of(num)
    upload_photo(rid)  # endpoint stores the hardcoded default caption
    pdf = gen_pdf(rid)
    open(f"download/preview/pipeline/cap-blank-{num}.pdf", "wb").write(pdf)
    t1, ratio, _ = page1_info(pdf)
    has_auto = ("FIGURE 1" in t1) or ("Figure 1" in t1) or ("Primary inspection photo" in t1)
    print(f"  {label:<28} auto/default caption on page1={has_auto}  photo-ratio={ratio}")
    if has_auto:
        failures.append(f"{num} blank: auto caption/default still on page 1")
    if ratio is None or abs(ratio - 1.5) > 0.06:
        failures.append(f"{num} blank: photo aspect not preserved ({ratio})")

print("── user caption entered → caption verbatim, no figure label ──")
cap_cases = [
    ("05", "VESSEL_WELD_SCAN (Vessel)", "Weld seam near elbow — upstream side (QC-118)"),
    ("1", "VESSEL_UTM (Vessel)", "Shell plate TH-04, 300 °C service line"),
    ("06", "TANK_WELD_SCAN (Tank)", "Bottom annular plate, weld B3"),
]
for num, label, cap in cap_cases:
    rid = rid_of(num)
    set_first_primary_caption(rid, cap)
    pdf = gen_pdf(rid)
    open(f"download/preview/pipeline/cap-entered-{num}.pdf", "wb").write(pdf)
    t1, ratio, _ = page1_info(pdf)
    flat = " ".join(t1.split())
    shown = cap in flat
    has_auto = ("FIGURE 1" in t1) or ("Figure 1" in t1)
    print(f"  {label:<28} caption shown verbatim={shown}  figure label={has_auto}  photo-ratio={ratio}")
    if not shown:
        failures.append(f"{num} captioned: user caption missing from page 1")
    if has_auto:
        failures.append(f"{num} captioned: figure label still on page 1")
    if ratio is None or abs(ratio - 1.5) > 0.06:
        failures.append(f"{num} captioned: photo aspect not preserved ({ratio})")

print("── existing photo reports: no auto figure label on the front page ──")
for num, label in [("56", "PIPELINE_DPT (Piping)"), ("001", "TANK_DPT (Tank)")]:
    rid = rid_of(num)
    pdf = gen_pdf(rid)
    open(f"download/preview/pipeline/cap-existing-{num}.pdf", "wb").write(pdf)
    t1, ratio, _ = page1_info(pdf)
    has_auto = ("FIGURE 1" in t1) or ("Figure 1" in t1)
    print(f"  {label:<28} figure label on front page={has_auto}  photo-ratio={ratio}")
    if has_auto:
        failures.append(f"{num} existing: FIGURE label still on front page")

print("── other galleries: automatic numbering unchanged ──")
rid = rid_of("09")  # PIPELINE_DPT, 12 gallery photos
_, _, whole = page1_info(gen_pdf(rid))
g1 = "FIGURE 2" in whole or "Figure 2" in whole
print(f"  PIPELINE_DPT '09' gallery numbered from FIGURE 2: {g1}")
if not g1:
    failures.append("piping DPT gallery numbering changed (FIGURE 2 missing)")
rid = rid_of("001")  # TANK_DPT gallery, own numbering from FIGURE 1
_, _, whole = page1_info(gen_pdf(rid))
g2 = "Figure 1" in whole or "FIGURE 1" in whole
front_page1 = "FIGURE 1" in fitz.open(stream=open(
    f"download/preview/pipeline/cap-existing-001.pdf", "rb").read(), filetype="pdf")[0].get_text()
print(f"  TANK_DPT '001' gallery still numbered (Figure 1 on photo pages): {g2}  (front page clean: {not front_page1})")
if not g2:
    failures.append("tank/vessel DPT gallery numbering changed (Figure 1 missing on photo pages)")

print("── restore test reports (delete uploaded test photos) ──")
for num, label, cap in cap_cases:
    delete_photo(rid_of(num))
    db.execute("UPDATE ReportPhoto SET caption='Primary inspection photo' WHERE category='PRIMARY' AND pipelineInspectionId=?", (rid_of(num),))
db.commit()
print("  pointers cleared, captions restored")

print()
if failures:
    print("FAILURES:")
    for f in failures:
        print("  ✗", f)
    raise SystemExit(1)
print("ALL PRIMARY-PHOTO CAPTION CHECKS PASSED")
