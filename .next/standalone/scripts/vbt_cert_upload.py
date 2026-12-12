"""Upload a portrait calibration certificate (with caption) to the Draft
report VBT-MEDIA-TEST-05 for the browser preview check."""
import io
import json
import urllib.request
import uuid
import http.cookiejar
import os

BASE = "http://localhost:3000"
RID = "cmxcw4tr8002xl5ac5e6xjj7a"  # VBT-MEDIA-TEST-05 (Draft)

cj = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
r = op.open(urllib.request.Request(
    BASE + "/api/auth",
    data=json.dumps({"email": "admin@inspections.demo", "password": "admin123"}).encode(),
    headers={"Content-Type": "application/json"}, method="POST"))
r.read()
TOK = next(c.value for c in cj if c.name == "ira_session_v2")

os.system("pip list 2>/dev/null | grep -qi pillow || pip install pillow -q")
from PIL import Image, ImageDraw

img = Image.new("RGB", (620, 800), (70, 110, 200))
d = ImageDraw.Draw(img)
d.text((60, 80), "CALIBRATION CERTIFICATE", fill=(255, 255, 255))
buf = io.BytesIO()
img.save(buf, "JPEG")
jpg = buf.getvalue()


def multipart(fields, files):
    bound = uuid.uuid4().hex
    out = io.BytesIO()
    for k, v in fields.items():
        out.write(f'--{bound}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    for k, (fname, ctype, blob) in files.items():
        out.write(f'--{bound}\r\nContent-Disposition: form-data; name="{k}"; filename="{fname}"\r\nContent-Type: {ctype}\r\n\r\n'.encode())
        out.write(blob)
        out.write(b"\r\n")
    out.write(f"--{bound}--\r\n".encode())
    return out.getvalue(), f"multipart/form-data; boundary={bound}"


body, ctype = multipart(
    {"caption": "Pressure Gauge Calibration Certificate", "category": "CERTIFICATE"},
    {"file": ("gauge-cert.jpg", "image/jpeg", jpg)})
req = urllib.request.Request(
    BASE + f"/api/vbt/{RID}/photos", data=body,
    headers={"Content-Type": ctype, "Authorization": "Bearer " + TOK},
    method="POST")
resp = json.loads(op.open(req).read())
print("certificate uploaded:", resp["fileName"], resp["id"])
