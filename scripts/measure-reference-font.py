#!/usr/bin/env python3
"""Measure the reference screenshot: column-grid scale + text glyph heights.

The screenshot shows a full A4 page (595pt wide) of the DPT report. The
results-table column widths are known in pt (from the generator), so the
vertical grid lines give the px->pt scale; glyph band heights then give
the rendered font size in pt.
"""
from PIL import Image
import numpy as np

IMG = "/home/z/my-project/upload/pasted_image_1796107844738.png"

# Generator column widths (pt) for the DPT EXAMINATION RESULTS table
COLS_PT = [38, 88, 58, 28, 96, 56, 40, 62, 69]

im = Image.open(IMG).convert("L")
a = np.asarray(im, dtype=np.uint8)
H, W = a.shape
print("image:", W, "x", H)

# 1. page bounds: the page is the bright region; scan mid-height for the
#    leftmost/rightmost columns that are white-ish for a long run
row = a[H // 2]
white = row > 235
xs = np.where(white)[0]
page_l, page_r = int(xs.min()), int(xs.max())
print("page px bounds:", page_l, page_r, "width:", page_r - page_l)
scale = (page_r - page_l) / 595.0
print(f"scale: {scale:.3f} px/pt")

# 2. find the results-table header band: search the lower half for a wide
#    horizontal dark line (table top border)
dark = a < 128
rowdark = dark[:, page_l:page_r].mean(axis=1)
candidates = [y for y in range(int(H * 0.55), int(H * 0.75)) if rowdark[y] > 0.85]
print("full-width dark rows (borders):", candidates[:12])

# take the band pair that contains the column grid (>= 8 vertical lines)
best = None
for i in range(len(candidates) - 1):
    y0, y1 = candidates[i] + 2, candidates[i + 1] - 2
    if not (14 < (y1 - y0) / scale < 30):
        continue
    band = dark[y0:y1, :]
    coldark = band.mean(axis=0)
    lines = [x for x in range(page_l, page_r) if coldark[x] > 0.5]
    groups = []
    for x in lines:
        if groups and x - groups[-1][-1] <= 2:
            groups[-1].append(x)
        else:
            groups.append([x])
    centers = [sum(g) / len(g) for g in groups]
    if len(centers) >= 8:
        best = (y0, y1, centers)
        break
if not best:
    raise SystemExit("no column grid band found")
band_top, band_bot, centers = best
print("header band:", band_top, band_bot, "lines:", len(centers))

# 3. vertical grid lines were detected above -> column boundaries
widths_px = [centers[i + 1] - centers[i] for i in range(len(centers) - 1)]
print("col widths px:", [round(w) for w in widths_px])
if len(widths_px) == len(COLS_PT):
    scales = [widths_px[i] / COLS_PT[i] for i in range(len(COLS_PT))]
    print("per-col scale:", [round(s, 3) for s in scales])
    scale = sum(scales) / len(scales)
    print(f"grid scale: {scale:.3f} px/pt")

# 4. glyph heights inside the header band and the first value row
def glyph_h(y0, y1, x0, x1, thresh=128):
    reg = dark[y0:y1, x0:x1]
    rows = np.where(reg.any(axis=1))[0]
    if len(rows) == 0:
        return 0
    return int(rows.max() - rows.min() + 1)

# header text: scan cells 2..6 for the tallest glyph band
hdr_h = 0
for i in range(1, 6):
    x0 = int(centers[i]) + 4
    x1 = int(centers[i + 1]) - 4
    hdr_h = max(hdr_h, glyph_h(band_top + 3, band_bot - 2, x0, x1))
print("header glyph band px:", hdr_h, "-> pt:", round(hdr_h / scale, 1))

# value row below the header (row1: '1' + 'Accepted')
if band_bot:
    vbot = None
    for y in candidates:
        if y > band_bot + 8:
            vbot = y
            break
    if vbot:
        val_h = 0
        for i in range(1, 6):
            x0 = int(centers[i]) + 4
            x1 = int(centers[i + 1]) - 4
            val_h = max(val_h, glyph_h(band_bot + 2, vbot - 1, x0, x1))
        print("value glyph band px:", val_h, "-> pt:", round(val_h / scale, 1))
        # cap-height factor ~0.72, digits/uppercase ~0.72-0.75 em
        print(f"approx font pt (cap 0.72): header {hdr_h / scale / 0.72:.1f}, value {val_h / scale / 0.72:.1f}")
