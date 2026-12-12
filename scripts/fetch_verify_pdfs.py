#!/usr/bin/env python3
"""Download the verification PDFs and rasterize key pages."""
import json, http.cookiejar, urllib.request, subprocess, os

BASE = "http://localhost:3000"
OUT = "/tmp/verify"
jar = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
op.open(urllib.request.Request(BASE + "/api/auth",
    data=json.dumps({"email": "admin@inspections.demo", "password": "admin123"}).encode(),
    headers={"Content-Type": "application/json"}, method="POST"))
TOK = next((c.value for c in jar if c.name == "ira_session_v2"), None)

ids = json.load(open("/tmp/verify_ids.json"))
for key, rid in ids.items():
    r = urllib.request.Request(f"{BASE}/api/pipeline-inspections/{rid}/pdf",
                               headers={"Authorization": f"Bearer {TOK}"})
    payload = op.open(r, timeout=180).read()
    path = f"{OUT}/{key}.pdf"
    with open(path, "wb") as f:
        f.write(payload)
    pages = subprocess.run(["pdfinfo", path], capture_output=True, text=True).stdout
    npages = [l for l in pages.splitlines() if l.startswith("Pages:")]
    print(key, len(payload), npages)

os.makedirs("/tmp/render2", exist_ok=True)
subprocess.run(f"rm -f /tmp/render2/*.jpg && pdftoppm -r 55 -jpeg -jpegopt quality=55 {OUT}/vutm.pdf /tmp/render2/vutm",
               shell=True, check=True)
subprocess.run(f"pdftoppm -r 55 -jpeg -jpegopt quality=55 {OUT}/tutm.pdf /tmp/render2/tutm", shell=True, check=True)
subprocess.run(f"pdftoppm -r 55 -jpeg -jpegopt quality=55 {OUT}/pmpt.pdf /tmp/render2/pmpt", shell=True, check=True)
print(sorted(os.listdir("/tmp/render2")))
