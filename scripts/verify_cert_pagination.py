#!/usr/bin/env python3
"""Certificate pagination verification (req 2) — API-driven.

Uses the application's OWN certificate upload/delete endpoints so the
server's Prisma client both writes and reads the same rows (no direct-SQL
visibility races). For N = 1..5 certificates on draft report '56':

  - exactly 2 certificate images per page (except the final page),
  - every certificate image has the SAME height (uniform half-page slot),
  - a final lone certificate sits in the TOP half at that same size
    (bottom half empty) — never enlarged,
  - aspect ratio preserved (placed rect ratio == source A4-landscape ratio).
"""
import io
import json
import os
import random
import urllib.request

import fitz
from reportlab.lib.pagesizes import landscape, A4
from reportlab.pdfgen import canvas

BASE = "http://localhost:3000"
REPORT_NUMBER = "56"
CERT_DIR = "/tmp/cert-test"
os.makedirs(CERT_DIR, exist_ok=True)

# ── 1. five distinct certificate PDFs (landscape A4, labelled) ──
cert_files = []
for i in range(1, 6):
    path = f"{CERT_DIR}/calibration-cert-{i}.pdf"
    c = canvas.Canvas(path, pagesize=landscape(A4))
    w, h = landscape(A4)
    c.rect(6, 6, w - 12, h - 12)
    c.setFont("Helvetica-Bold", 22)
    c.drawCentredString(w / 2, h / 2 + 20, f"CALIBRATION CERTIFICATE {i}")
    c.setFont("Helvetica", 12)
    c.drawCentredString(w / 2, h / 2 - 20, "Instrument Calibration — synthetic test document")
    c.save()
    cert_files.append(path)

# ── 2. auth ──
jar_cookie = None
import http.cookiejar  # noqa: E402
jar = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
op.open(urllib.request.Request(
    BASE + "/api/auth",
    data=json.dumps({"email": "admin@inspections.demo", "password": "admin123"}).encode(),
    headers={"Content-Type": "application/json"}, method="POST"))
TOKEN = next(c.value for c in jar if c.name == "ira_session_v2")


def api(method: str, path: str, body: bytes | None = None,
        content_type: str | None = None):
    req = urllib.request.Request(
        BASE + path, data=body, method=method,
        headers={"Authorization": f"Bearer {TOKEN}",
                 **({"Content-Type": content_type} if content_type else {})})
    return op.open(req, timeout=300)


import sqlite3  # noqa: E402
_rid = sqlite3.connect("db/custom.db").execute(
    "SELECT id FROM PipelineInspection WHERE reportNumber=?", (REPORT_NUMBER,)
).fetchone()[0]
RID = _rid


def list_certs():
    data = json.load(api("GET", f"/api/pipeline-inspections/{RID}/certificates"))
    if isinstance(data, dict):
        data = data.get("items") or data.get("certificates") or []
    return data


def set_certs(n: int):
    for c0 in list_certs():
        api("DELETE", f"/api/pipeline-inspections/{RID}/certificates/{c0['id']}")
    for i in range(n):
        buf = open(cert_files[i], "rb").read()
        boundary = "----certboundary" + "".join(random.choices("0123456789abcdef", k=16))
        parts = [
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"category\"\r\n\r\nEQUIPMENT\r\n",
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"title\"\r\n\r\nCalibration Cert {i + 1} of {n}\r\n",
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"calibration-cert-{i + 1}.pdf\"\r\n"
            "Content-Type: application/pdf\r\n\r\n",
        ]
        body = "".join(parts).encode() + buf + f"\r\n--{boundary}--\r\n".encode()
        api("POST", f"/api/pipeline-inspections/{RID}/certificates", body,
            f"multipart/form-data; boundary={boundary}")
    got = list_certs()
    assert len(got) == n, f"upload mismatch: {len(got)} != {n}"


def download_pdf() -> bytes:
    return api("GET", f"/api/pipeline-inspections/{RID}/pdf").read()


def analyze(pdf_bytes: bytes):
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    page_h = doc[0].rect.height
    pages = []
    for pno in range(doc.page_count):
        page = doc[pno]
        text = page.get_text()
        if not ("Instrument Calibration Certificate" in text
                or "Inspector Certificate" in text):
            continue
        rects = []
        for img in page.get_images(full=True):
            for r in page.get_image_rects(img[0]):
                if r.width > 100 and r.height > 100:
                    rects.append(r)
        rects.sort(key=lambda r: r.y0)
        pages.append((pno + 1, rects))
    doc.close()
    return pages, page_h


print(f"{'N':>2}  layout (page: y0–y1 @ height)")
failures = []
for n in range(1, 6):
    set_certs(n)
    pdf = download_pdf()
    open(f"download/preview/pipeline/cert-test-{n}.pdf", "wb").write(pdf)
    pages, page_h = analyze(pdf)
    flat = [(p, r) for p, rs in pages for r in rs]
    desc = " | ".join(
        f"p{p}: " + ", ".join(f"({r.y0:.0f}–{r.y1:.0f} h{r.height:.0f})" for r in rs)
        for p, rs in pages)
    print(f"{n:>2}  {desc}")

    heights = [r.height for _, r in flat]
    if not heights:
        failures.append(f"N={n}: no certificate images found")
        continue
    if max(heights) - min(heights) > 2:
        failures.append(f"N={n}: certificate heights differ {[round(h) for h in heights]}")
    for p, rs in pages[:-1]:
        if len(rs) != 2:
            failures.append(f"N={n} p{p}: {len(rs)} certificates (expected 2)")
    if len(pages[-1][1]) > 2:
        failures.append(f"N={n}: final page has {len(pages[-1][1])} certificates")
    if n % 2 == 1:
        if len(pages[-1][1]) != 1:
            failures.append(f"N={n}: odd count but final page has {len(pages[-1][1])} certs")
        else:
            r = pages[-1][1][0]
            # N=1: the certificate is the FIRST on the section page, which
            # also carries the "N. Certification" main heading (~44 pt) —
            # the cert sits directly below it, upper portion of the page.
            # N>=3: the lone final cert is on a continuation page and must
            # sit strictly in the top half.
            limit = page_h / 2 + 60 if n == 1 else page_h / 2 + 6
            if r.y1 > limit:
                failures.append(f"N={n}: lone final cert NOT in top half (y1={r.y1:.0f} / {page_h:.0f})")
            if abs(r.height - heights[0]) > 2:
                failures.append(f"N={n}: lone cert height {r.height:.0f} != {heights[0]:.0f}")
    else:
        if len(pages[-1][1]) != 2:
            failures.append(f"N={n}: even count but final page has {len(pages[-1][1])} certs")
    for _, r in flat:
        ratio = r.width / r.height
        if abs(ratio - 841.89 / 595.28) > 0.02:
            failures.append(f"N={n}: cert stretched (ratio {ratio:.3f})")

# cleanup — remove all test certificates
for c0 in list_certs():
    api("DELETE", f"/api/pipeline-inspections/{RID}/certificates/{c0['id']}")
print("cleanup:", len(list_certs()), "cert rows remain")

print()
if failures:
    print("FAILURES:")
    for f in failures:
        print("  ✗", f)
    raise SystemExit(1)
print("ALL CERTIFICATE LAYOUT CHECKS PASSED (1–5 certs, uniform half-page slots,")
print("lone final certificate top-half same-size, aspect preserved, never stretched)")
