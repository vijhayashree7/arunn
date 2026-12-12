# Smoke-test fixtures for the VBT Word generator (temp only, never shipped).
import os
from PIL import Image, ImageDraw

BASE = "/home/z/my-project/scripts/tmp-vbt-smoke/fixtures"
os.makedirs(BASE, exist_ok=True)


def png(name, w, h, color, label=""):
    im = Image.new("RGB", (w, h), color)
    d = ImageDraw.Draw(im)
    d.rectangle([8, 8, w - 9, h - 9], outline=(40, 40, 40), width=3)
    if label:
        d.text((18, 18), label, fill=(20, 20, 20))
    im.save(os.path.join(BASE, name))
    return os.path.join(BASE, name)


paths = {}
paths["primary"] = png("primary.png", 640, 420, (225, 235, 245), "PRIMARY PHOTO")
paths["insp1"] = png("insp1.png", 520, 390, (240, 228, 214), "Inspection 1")
paths["insp2"] = png("insp2.png", 500, 620, (214, 235, 214), "Inspection 2")
paths["insp3"] = png("insp3.png", 760, 420, (232, 214, 235), "Inspection 3")
paths["insp4"] = png("insp4.png", 480, 480, (235, 230, 200), "Inspection 4")
paths["insp5"] = png("insp5.png", 560, 380, (205, 226, 240), "Inspection 5")
paths["insp6"] = png("insp6.png", 500, 500, (240, 205, 205), "Inspection 6")
paths["insp7"] = png("insp7.png", 620, 430, (210, 240, 228), "Inspection 7")
paths["drawing1"] = png("drawing1.png", 900, 520, (250, 248, 240), "Tank bottom sketch")
paths["cert_cal1"] = png("cert_cal1.png", 620, 800, (246, 242, 232), "Calibration cert A")
paths["cert_cal2"] = png("cert_cal2.png", 620, 800, (236, 246, 232), "Calibration cert B")
paths["cert_ins1"] = png("cert_ins1.png", 620, 800, (232, 236, 246), "Inspection cert")
paths["cert_eq1"] = png("cert_eq1.png", 620, 800, (246, 232, 246), "Equipment cert")
paths["sign"] = png("sign.png", 320, 110, (255, 255, 255), "K. Ravi")

# Two-page PDF drawing — exercises rasterizePdfPages (one slot per page).
from reportlab.pdfgen import canvas as rl_canvas

pdf_path = os.path.join(BASE, "drawing2.pdf")
c = rl_canvas.Canvas(pdf_path, pagesize=(842, 595))
for i in range(2):
    c.setFont("Helvetica", 24)
    c.drawString(60, 520, f"Tank Bottom Plate Layout — page {i + 1}")
    c.rect(50, 60, 742, 430)
    c.showPage()
c.save()

for key, p in paths.items():
    print(key, p, os.path.getsize(p))
print("drawing2", pdf_path, os.path.getsize(pdf_path))
