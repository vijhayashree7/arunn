#!/usr/bin/env python3
"""Create distinct test JPEGs for the hardness layout verification."""
from PIL import Image, ImageDraw
import os

out = "/tmp/hardness-assets"
os.makedirs(out, exist_ok=True)

colors = ["#c0392b", "#2980b9", "#27ae60", "#f39c12", "#8e44ad", "#16a085",
          "#d35400", "#2c3e50", "#7f8c8d", "#e74c3c"]

# 8 method photos, mixed orientations like real uploads
sizes = [(800, 600), (600, 800), (800, 600), (600, 800), (800, 600), (800, 600), (600, 800), (800, 600)]
for i, (w, h) in enumerate(sizes):
    im = Image.new("RGB", (w, h), colors[i % len(colors)])
    d = ImageDraw.Draw(im)
    d.rectangle([20, 20, w - 20, h - 20], outline="white", width=6)
    d.text((w // 2 - 90, h // 2 - 30), f"METHOD PHOTO {i + 1}", fill="white")
    im.save(f"{out}/method_{i + 1}.jpg", quality=85)

# 3 calibration certificates — A4-landscape-ish scans
for i in range(3):
    im = Image.new("RGB", (1200, 850), "#f5f0e1")
    d = ImageDraw.Draw(im)
    d.rectangle([30, 30, 1170, 820], outline="#333", width=4)
    d.text((480, 80), f"CALIBRATION CERTIFICATE {i + 1}", fill="#222")
    d.text((480, 140), "HARDNESS TESTER  TH-170", fill="#444")
    im.save(f"{out}/cert_{i + 1}.jpg", quality=85)

print("assets written:", sorted(os.listdir(out)))
