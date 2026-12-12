#!/usr/bin/env python3
"""Render the 12 downloaded report PDFs and build compact verification sheets:
  Sheet 1: header strips (top of page) for pages 1-5 of TANK_MPT (5423)
           stacked — proves the header is identical on front / ToC / body /
           photo / certificate pages.
  Sheet 2: header strips of pages 1-3 for the 4 PIPING reports (columns).
  Sheet 3: header strips of pages 1-3 for VESSEL + remaining TANK reports.
  Sheet 4: full ToC pages of 3 representative reports side by side.
  Sheet 5: full photo page + certificate page of 5423 (2-up) — header vs
           content overlap check.
Also prints per-PDF text checks (company name / title on every page).
"""
import subprocess, os, glob
from PIL import Image

SRC = "/tmp/pdftest"
RENDER = "/tmp/pdftest/render"
os.makedirs(RENDER, exist_ok=True)

PDFS = ["PIPELINE_THICKNESS", "PIPELINE_DPT", "PIPELINE_MPT", "PIPELINE_WELD_SCAN",
        "VESSEL_DPT", "VESSEL_MPT", "VESSEL_UTM", "VESSEL_WELD_SCAN",
        "TANK_DPT", "TANK_MPT", "TANK_UTM", "TANK_WELD_SCAN"]

def render(name, first=None, last=None, dpi=60):
    """Render a PDF to JPEGs in a FRESH directory (avoid mixing ranges)."""
    out = f"{RENDER}/{name}-{first or 1}-{last or 'end'}"
    os.makedirs(out, exist_ok=True)
    cmd = ["pdftoppm", "-r", str(dpi), "-jpeg", "-jpegopt", "quality=70"]
    if first: cmd += ["-f", str(first)]
    if last: cmd += ["-l", str(last)]
    cmd += [f"{SRC}/{name}.pdf", f"{out}/p"]
    subprocess.run(cmd, check=True)
    return sorted(glob.glob(f"{out}/p-*.jpg"))

def npages(name):
    r = subprocess.run(["pdfinfo", f"{SRC}/{name}.pdf"], capture_output=True, text=True)
    for line in r.stdout.splitlines():
        if line.startswith("Pages:"):
            return int(line.split()[-1])
    return 0

def stack(images, out, pad=6, bg=(220, 220, 220)):
    """Stack images vertically, aligned left, with labels-free padding."""
    w = max(im.width for im in images)
    h = sum(im.height for im in images) + pad * (len(images) - 1)
    sheet = Image.new("RGB", (w, h), bg)
    y = 0
    for im in images:
        sheet.paste(im, (0, y))
        y += im.height + pad
    sheet.save(out, quality=72)
    print(f"sheet: {out}  {sheet.size}")

def side(images, out, pad=8, bg=(220, 220, 220)):
    w = sum(im.width for im in images) + pad * (len(images) - 1)
    h = max(im.height for im in images)
    sheet = Image.new("RGB", (w, h), bg)
    x = 0
    for im in images:
        sheet.paste(im, (x, 0))
        x += im.width + pad
    sheet.save(out, quality=72)
    print(f"sheet: {out}  {sheet.size}")

def vstack_save(images, out, pad=6, bg=(220, 220, 220)):
    w = max(im.width for im in images)
    h = sum(im.height for im in images) + pad * (len(images) - 1)
    sheet = Image.new("RGB", (w, h), bg)
    y = 0
    for im in images:
        sheet.paste(im, (0, y))
        y += im.height + pad
    sheet.save(out, quality=72)
    return out

def crop_top(img_path, px):
    im = Image.open(img_path)
    return im.crop((0, 0, im.width, min(px, im.height)))

# ── Sheet 1: 5423 header strips, pages 1-5 ──────────────────────────────
n = npages("TANK_MPT")
print(f"TANK_MPT pages: {n}")
pages = render("TANK_MPT", 1, min(5, n))
strips = [crop_top(p, 105) for p in pages]
stack(strips, f"{RENDER}/sheet1_5423_headers.jpg")

# ── Sheet 2: PIPING reports header strips pages 1-3 (4 columns) ─────────
cols = []
for name in ["PIPELINE_THICKNESS", "PIPELINE_DPT", "PIPELINE_MPT", "PIPELINE_WELD_SCAN"]:
    n = npages(name)
    ps = render(name, 1, min(3, n))
    col = [crop_top(p, 105) for p in ps]
    while len(col) < 3:
        col.append(Image.new("RGB", (col[0].width, col[0].height), (245, 245, 245)))
    cols.append(Image.open(vstack_save(col, f"{RENDER}/tmpcol_{name}.jpg")))
side(cols, f"{RENDER}/sheet2_piping_headers.jpg")

# ── Sheet 3: VESSEL + TANK remaining, header strips pages 1-3 ───────────
cols = []
for name in ["VESSEL_UTM", "VESSEL_DPT", "VESSEL_MPT", "TANK_UTM"]:
    n = npages(name)
    ps = render(name, 1, min(3, n))
    col = [crop_top(p, 105) for p in ps]
    while len(col) < 3:
        col.append(Image.new("RGB", (col[0].width, col[0].height), (245, 245, 245)))
    vstack_save(col, f"{RENDER}/tmpcol_{name}.jpg")
    cols.append(Image.open(f"{RENDER}/tmpcol_{name}.jpg"))
side(cols, f"{RENDER}/sheet3_vessel_tank_headers.jpg")

# ── Sheet 4: full ToC pages (page 2) of 3 representative reports ────────
toc_imgs = []
for name in ["TANK_MPT", "VESSEL_UTM", "PIPELINE_THICKNESS"]:
    ps = render(name, 2, 2)
    if ps:
        toc_imgs.append(Image.open(ps[0]))
side(toc_imgs, f"{RENDER}/sheet4_toc_pages.jpg")

# ── Sheet 5: 5423 photo page + certificate page (2-up) ──────────────────
n = npages("TANK_MPT")
if n >= 5:
    ps = render("TANK_MPT", n - 1, n)
    imgs = [Image.open(p) for p in ps]
    side(imgs, f"{RENDER}/sheet5_5423_photo_cert.jpg")

# ── Programmatic text checks ────────────────────────────────────────────
print("\n── text checks ──")
for name in PDFS:
    r = subprocess.run(["pdftotext", f"{SRC}/{name}.pdf", "-"], capture_output=True, text=True)
    text = r.stdout
    pages = text.split("\f")
    n = len([p for p in pages if p.strip()])
    company = sum(1 for p in pages if "ARUN TECH INDUSTRIAL SERVICES" in p)
    toc = "TABLE OF CONTENTS" in pages[1] if len(pages) > 1 else False
    print(f"{name}: pages={n} company-on={company}/{n} toc-page2={toc}")
