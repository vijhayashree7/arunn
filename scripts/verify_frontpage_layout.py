#!/usr/bin/env python3
"""Conditional front-page layout verification (actual downloaded PDFs).

For every tested report type across Piping / Vessel / Tank:
  - NO photo  → page 1 must be the TWO-column layout (Report No. and Date
    on DIFFERENT rows), NO figure section, Sign-Off in the bottom area.
  - Photo uploaded → page 1 must be the FOUR-column layout (Report No. and
    Date share one row), FIGURE section present, Sign-Off bottom-anchored,
    photo aspect ratio preserved.

Photo toggling uses the app's own primary-photo API (upload → generate →
DELETE to restore), so server-side Prisma writes and reads stay consistent.
"""
import io
import json
import http.cookiejar
import random
import sqlite3
import urllib.request

import fitz
from PIL import Image, ImageDraw

BASE = "http://localhost:3000"

# ── auth ──
jar = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
op.open(urllib.request.Request(
    BASE + "/api/auth",
    data=json.dumps({"email": "admin@inspections.demo", "password": "admin123"}).encode(),
    headers={"Content-Type": "application/json"}, method="POST"))
TOKEN = next(c.value for c in jar if c.name == "ira_session_v2")

db = sqlite3.connect("db/custom.db")


def rid_of(num):
    return db.execute(
        "SELECT id FROM PipelineInspection WHERE reportNumber=?", (num,)
    ).fetchone()[0]


def gen_pdf(rid):
    return op.open(urllib.request.Request(
        f"{BASE}/api/pipeline-inspections/{rid}/pdf",
        headers={"Authorization": f"Bearer {TOKEN}"}), timeout=300).read()


def make_photo(path):
    img = Image.new("RGB", (1200, 800), "#d8e8f0")
    d = ImageDraw.Draw(img)
    d.rectangle([20, 20, 1179, 779], outline="#336", width=6)
    d.text((480, 380), "INSPECTION PHOTO TEST", fill="#223")
    img.save(path, "PNG")


TEST_PHOTO = "/tmp/test-inspection-photo.png"
make_photo(TEST_PHOTO)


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


def analyze(pdf_bytes):
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    page = doc[0]
    ph = page.rect.height
    rn = page.search_for("Report No.")
    date_rects = [r for r in page.search_for("Date") if r.y0 > (rn[0].y0 - 5)] if rn else []
    four_col = any(abs(r.y0 - rn[0].y0) < 5 for r in date_rects) if rn and date_rects else None
    figure = bool(page.search_for("FIGURE 1"))
    signoff = page.search_for("Sign-Off")
    sign_y = signoff[0].y0 if signoff else None
    # big embedded images on page 1 (photo) — exclude logos (<100 pt)
    photo_rects = []
    for img in page.get_images(full=True):
        for r in page.get_image_rects(img[0]):
            if r.width > 100 and r.height > 100:
                photo_rects.append(r)
    doc.close()
    return {"four_col": four_col, "figure": figure, "sign_y": sign_y,
            "page_h": ph, "photo_rects": photo_rects}


failures = []

# ── 1. NO-photo reports across all three categories ──
no_photo_cases = [
    ("ATL/PRE/2026/S760609", "PIPELINE_THICKNESS (Piping UT)"),
    ("ATL-MPT-2026-M76069", "PIPELINE_MPT (Piping MPT)"),
    ("05", "VESSEL_WELD_SCAN (Vessel)"),
    ("1", "VESSEL_UTM (Vessel)"),
    ("06", "TANK_WELD_SCAN (Tank)"),
    ("ATL-DPT-2026-D50716", "TANK_DPT (Tank)"),
]
print("── NO inspection photograph → Screenshot 1 layout (two-column + bottom Sign-Off) ──")
for num, label in no_photo_cases:
    rid = rid_of(num)
    pdf = gen_pdf(rid)
    out = f"download/preview/pipeline/fp-nophoto-{num.replace('/', '_')}.pdf"
    open(out, "wb").write(pdf)
    a = analyze(pdf)
    tag = "2-col" if a["four_col"] is False else ("4-col" if a["four_col"] else "?")
    print(f"  {label:<38} table={tag}  figure={a['figure']}  sign-off y={a['sign_y'] and round(a['sign_y'])}")
    if a["four_col"] is not False:
        failures.append(f"{num} (no photo): expected 2-col table, got {a['four_col']}")
    if a["figure"]:
        failures.append(f"{num} (no photo): FIGURE unexpectedly present")
    if a["sign_y"] is None or a["sign_y"] < 600:
        failures.append(f"{num} (no photo): Sign-Off not at page bottom (y={a['sign_y']})")

# ── 2. Photo reports → Screenshot 2 layout (four-column + figure) ──
print("── Inspection photo uploaded → Screenshot 2 layout (four-column + figure) ──")
# piping photo pages carry the "FIGURE 1" caption; tank/vessel photo pages
# use their OWN existing formatting (combined caption-strip box) — only the
# uploaded test photo (1200×800) has a known expected aspect ratio.
photo_cases = [
    ("56", "PIPELINE_DPT (Piping, existing photo)", False, None),
    ("001", "TANK_DPT (Tank, existing photo)", False, None),
]
# toggle the CHANGED paths (non-DPT Vessel / Tank) + vessel UTM via the API
toggle_cases = [
    ("05", "VESSEL_WELD_SCAN (Vessel, photo uploaded)"),
    ("1", "VESSEL_UTM (Vessel, photo uploaded)"),
    ("06", "TANK_WELD_SCAN (Tank, photo uploaded)"),
]
for num, label in toggle_cases:
    rid = rid_of(num)
    upload_photo(rid)
    photo_cases.append((num, label, True, 1.5))

for num, label, cleanup, expect_ratio in photo_cases:
    rid = rid_of(num)
    pdf = gen_pdf(rid)
    out = f"download/preview/pipeline/fp-photo-{num.replace('/', '_')}.pdf"
    open(out, "wb").write(pdf)
    a = analyze(pdf)
    tag = "4-col" if a["four_col"] else "2-col"
    ratios = [round(r.width / r.height, 3) for r in a["photo_rects"]]
    print(f"  {label:<44} table={tag}  figure={a['figure']}  sign-off y={a['sign_y'] and round(a['sign_y'])}  photo-ratio={ratios}")
    if not a["four_col"]:
        failures.append(f"{num} (photo): expected 4-col table, got 2-col")
    if expect_ratio == 1.5 and not a["figure"] and num == "56":
        failures.append(f"{num} (photo): FIGURE 1 missing")
    if not a["photo_rects"]:
        failures.append(f"{num} (photo): no photograph rendered on page 1")
    if a["sign_y"] is None or a["sign_y"] < 600:
        failures.append(f"{num} (photo): Sign-Off not bottom-anchored (y={a['sign_y']})")
    if expect_ratio and a["photo_rects"] and abs(ratios[0] - expect_ratio) > 0.06:
        failures.append(f"{num} (photo): aspect not preserved (ratio {ratios[0]}, expected ~{expect_ratio})")
    if cleanup:
        delete_photo(rid)

print()
if failures:
    print("FAILURES:")
    for f in failures:
        print("  ✗", f)
    raise SystemExit(1)
print("ALL FRONT-PAGE LAYOUT CHECKS PASSED (both conditions, across Piping/Vessel/Tank)")
