#!/usr/bin/env python3
"""Generate labeled certificate images / PDFs and photo images for DPT PDF tests.
Assets go to /tmp/dpt-test/assets/. Each certificate is visually unique so the
rendered PDF pages can be verified at a glance."""
import os
from PIL import Image, ImageDraw, ImageFont

OUT = "/tmp/dpt-test/assets"
os.makedirs(OUT, exist_ok=True)

F = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
fb = ImageFont.truetype(F, 64)
fs = ImageFont.truetype(FR, 36)

# name, big-label, bg, border, extra-sub
CERTS = [
    ("eq1.png",  "EQ CERT 1",   "#dbe9ff", "#1c64d1", "Instrument Calibration"),
    ("eq2.png",  "EQ CERT 2",   "#dcf5dc", "#1e8a3c", "Instrument Calibration"),
    ("eq3.png",  "EQ CERT 3",   "#ffe9d6", "#c26a10", "Instrument Calibration"),
    ("eq4.pdf",  "EQ CERT 4-PDF","#f3dcff","#7a1fd1", "Two-page PDF certificate"),
    ("p1.png",   "NDT L2 CERT A", "#ffe1e1", "#c11c1c", "NDT Level 2"),
    ("p2.png",   "NDT L2 CERT B", "#fff9c9", "#a09309", "NDT Level 2"),
    ("p3.png",   "NDT L3 CERT C", "#e0f7fa", "#006e7f", "NDT Level 3"),
    ("p4.png",   "NDT L2 CERT D", "#f1f1f1", "#444444", "NDT Level 2"),
]

def draw_cert(label, bg, border, sub):
    im = Image.new("RGB", (900, 640), bg)
    d = ImageDraw.Draw(im)
    d.rectangle([10, 10, 889, 629], outline=border, width=8)
    d.rectangle([30, 30, 869, 609], outline=border, width=2)
    # fake logo circle + stamp + signature line to verify preservation
    d.ellipse([60, 60, 160, 160], outline=border, width=6)
    d.text((85, 95), "L", font=fb, fill=border)
    d.ellipse([700, 430, 840, 570], outline="#888", width=4)
    d.text((725, 480), "STAMP", font=ImageFont.truetype(FR, 28), fill="#666")
    w = d.textlength(label, font=fb)
    d.text(((900 - w) / 2, 250), label, font=fb, fill="#111")
    w2 = d.textlength(sub, font=fs)
    d.text(((900 - w2) / 2, 360), sub, font=fs, fill="#333")
    d.line([120, 560, 420, 560], fill="#333", width=3)
    d.text((130, 515), "Signature", font=ImageFont.truetype(FR, 26), fill="#555")
    return im

for name, label, bg, border, sub in CERTS:
    im = draw_cert(label, bg, border, sub)
    path = os.path.join(OUT, name)
    if name.endswith(".pdf"):
        im2 = draw_cert(label + " P.2", bg, border, "continued")
        im.save(path, "PDF", save_all=True, append_images=[im2], resolution=96)
    else:
        im.save(path, "PNG")

# landscape cert to verify aspect-ratio preservation next to portrait ones
im = draw_cert("EQ LANDSCAPE", "#e8e8ff", "#3b3b98", "landscape 1200x640")
im.resize((1200, 640)).save(os.path.join(OUT, "eq_land.png"))

# photos for the gallery
for i, col in enumerate(["#c9c9c9", "#b9d9b9", "#d9b9b9"], 1):
    ph = Image.new("RGB", (800, 500), col)
    d = ImageDraw.Draw(ph)
    d.rectangle([8, 8, 791, 491], outline="#555", width=4)
    d.text((320, 220), f"PHOTO {i}", font=ImageFont.truetype(F, 56), fill="#222")
    ph.save(os.path.join(OUT, f"photo{i}.jpg"), "JPEG")

print("assets:", sorted(os.listdir(OUT)))
