#!/usr/bin/env python3
"""Generate ArunTech logo web assets from the user's uploaded image.

- public/aruntech-logo.png  : EXACT copy of the uploaded image (no edits).
- public/favicon.ico        : 16/32/48 multi-size ICO, square canvas.
- public/icon-192.png       : 192x192 PNG (Android/Chrome favicon).
- public/icon-512.png       : 512x512 PNG (PWA icon).
- public/apple-touch-icon.png : 180x180 PNG (iOS).

Square variants use CONTAIN fit (logo centered, aspect ratio preserved,
white letterbox matching the logo's own background) — never stretched,
never cropped.
"""
from PIL import Image
import shutil, os

SRC = "/home/z/my-project/upload/pasted_image_1795067066332.png"
PUB = "/home/z/my-project/public"

# 1) exact copy for all in-app branding
os.makedirs(PUB, exist_ok=True)
shutil.copy2(SRC, f"{PUB}/aruntech-logo.png")
src = Image.open(SRC)
print(f"aruntech-logo.png: exact copy, {src.size[0]}x{src.size[1]}, "
      f"{os.path.getsize(f'{PUB}/aruntech-logo.png')} bytes")

# detect the logo's own background colour from its corners (for seamless letterbox)
px = src.convert("RGB")
corners = [px.getpixel(p) for p in [(1,1),(src.size[0]-2,1),(1,src.size[1]-2),(src.size[0]-2,src.size[1]-2)]]
bg = corners[0]
uniform = all(c == bg for c in corners)
print(f"corner colour: {bg} | uniform: {uniform}")
letterbox = bg if uniform else (255, 255, 255)

def contain(img: Image.Image, side: int) -> Image.Image:
    """Fit the whole logo inside a square canvas, aspect preserved."""
    canvas = Image.new("RGB", (side, side), letterbox)
    scale = min(side / img.size[0], side / img.size[1])
    w, h = round(img.size[0] * scale), round(img.size[1] * scale)
    im = img.resize((w, h), Image.LANCZOS)
    canvas.paste(im, ((side - w) // 2, (side - h) // 2))
    return canvas

# 2) favicon.ico (multi-resolution)
ico_sizes = [(16,16),(32,32),(48,48)]
ico_imgs = [contain(src, s[0]) for s in ico_sizes]
ico_imgs[0].save(f"{PUB}/favicon.ico", format="ICO",
                 sizes=[(im.size[0], im.size[1]) for im in ico_imgs], append_images=ico_imgs[1:])
print(f"favicon.ico: {os.path.getsize(f'{PUB}/favicon.ico')} bytes (16/32/48)")

# 3) PNG icons
for side, name in [(192,"icon-192.png"), (512,"icon-512.png"), (180,"apple-touch-icon.png")]:
    contain(src, side).save(f"{PUB}/{name}", format="PNG", optimize=True)
    print(f"{name}: {side}x{side}, {os.path.getsize(f'{PUB}/{name}')} bytes")

print("DONE")
