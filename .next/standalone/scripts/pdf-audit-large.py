#!/usr/bin/env python3
"""PDF audit — large-report performance: a THICKNESS report with 100
measurement rows, and a DPT report with 6 photos. Times generation.
Synthetic reports are deleted afterwards (existing reports untouched)."""
import io, json, subprocess, time, urllib.request, urllib.error

BASE = "http://localhost:3000"
ADMIN = "cmvoyxxdn0000sx4ao65tzrsp"
picks = json.load(open("/tmp/pdf-audit-picks.json"))
REF = picks["PIPELINE_MPT"]  # reuse its client/plant for the synthetic reports
ok_all = [True]

def api(method, path, data=None, token=ADMIN):
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    req = urllib.request.Request(BASE + path,
        data=json.dumps(data).encode() if data is not None else None,
        headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            return r.status, json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:300]

def check(label, ok, extra=""):
    print(f"  {'✓' if ok else '✗'} {label}" + (f" [{extra}]" if extra and not ok else ""))
    ok_all[0] = ok_all[0] and ok

# ── 1. THICKNESS report with 100 measurement rows ──
st, rep = api("POST", "/api/pipeline-inspections", {
    "reportType": "PIPELINE_THICKNESS", "reportNumber": "AUDIT-LARGE-RT",
    "clientId": REF["id"] and None,  # placeholder replaced below
})
# need real client/plant ids — fetch from an existing report
st, cur = api("GET", f"/api/pipeline-inspections/{REF['id']}")
cl, pl = cur["clientId"], cur["plantId"]
st, rep = api("POST", "/api/pipeline-inspections", {
    "reportType": "PIPELINE_THICKNESS", "reportNumber": "AUDIT-LARGE-RT",
    "clientId": cl, "plantId": pl, "inspectionArea": "Audit stress test",
    "inspectionDate": "2026-11-21"})
assert st in (200, 201), rep
rid = rep["id"]
t0 = time.time()
n_ok = 0
for i in range(100):
    st, r = api("POST", f"/api/pipeline-inspections/{rid}/measurements", {
        "pipeSizeInch": "1/8", "pipeSchedule": "SCH 40",
        "pointNo": f"PT-{i+1:03d}",
        "northMm": 1.5 + (i % 10) / 100, "northStatus": "Measured",
        "eastMm": 1.55 + (i % 10) / 100, "eastStatus": "Measured",
        "southMm": 1.52, "southStatus": "Measured",
        "westMm": 1.49, "westStatus": "Measured",
    })
    if st in (200, 201): n_ok += 1
setup_t = time.time() - t0
check(f"100 measurement rows added ({setup_t:.1f}s)", n_ok == 100, f"ok={n_ok}")
req = urllib.request.Request(f"{BASE}/api/pipeline-inspections/{rid}/pdf",
                             headers={"Authorization": f"Bearer {ADMIN}"})
t0 = time.time(); body = urllib.request.urlopen(req, timeout=300).read(); gen_t = time.time() - t0
open("/tmp/pdf-audit/large-thickness.pdf", "wb").write(body)
info = subprocess.run(["pdfinfo", "/tmp/pdf-audit/large-thickness.pdf"], capture_output=True, text=True).stdout
pages = [l.split(":")[1].strip() for l in info.splitlines() if l.startswith("Pages")]
check(f"100-row PDF generated: {len(body)//1024}KB, {pages[0] if pages else '?'} pages in {gen_t:.2f}s",
      bool(pages) and gen_t < 15, f"{gen_t:.2f}s")

# ── 2. DPT report with 6 photos (~400KB JPEG each) ──
from PIL import Image
st, rep = api("POST", "/api/pipeline-inspections", {
    "reportType": "PIPELINE_DPT", "reportNumber": "AUDIT-LARGE-DPT",
    "clientId": cl, "plantId": pl, "inspectionArea": "Audit photo stress test",
    "inspectionDate": "2026-11-21"})
assert st in (200, 201), rep
did = rep["id"]
t0 = time.time(); up_ok = 0
for i in range(6):
    img = Image.new("RGB", (1600, 1200), (40 + i * 30, 90, 140))
    for x in range(0, 1600, 80):  # some structure so JPEG compresses realistically
        for y in range(0, 1200, 80):
            if (x // 80 + y // 80 + i) % 3 == 0:
                for px in range(x, min(x + 40, 1600)):
                    for py in range(y, min(y + 40, 1200)):
                        img.putpixel((px, py), (220, 180, 60))
    buf = io.BytesIO(); img.save(buf, "JPEG", quality=82); buf.seek(0)
    bound = "XbOuNdArYx"
    body_data = (f"--{bound}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"p{i}.jpg\"\r\n"
                 f"Content-Type: image/jpeg\r\n\r\n").encode() + buf.read() + \
                f"\r\n--{bound}\r\nContent-Disposition: form-data; name=\"caption\"\r\n\r\nPhoto {i+1}\r\n--{bound}--\r\n".encode()
    req = urllib.request.Request(f"{BASE}/api/pipeline-inspections/{did}/photos", data=body_data,
        headers={"Authorization": f"Bearer {ADMIN}", "Content-Type": f"multipart/form-data; boundary={bound}"},
        method="POST")
    try:
        urllib.request.urlopen(req, timeout=120)
        up_ok += 1
    except urllib.error.HTTPError as e:
        print("   upload err:", e.code, e.read()[:150])
print(f"  photos uploaded in {time.time()-t0:.1f}s ({up_ok}/6)")
req = urllib.request.Request(f"{BASE}/api/pipeline-inspections/{did}/pdf",
                             headers={"Authorization": f"Bearer {ADMIN}"})
t0 = time.time(); body = urllib.request.urlopen(req, timeout=300).read(); gen_t = time.time() - t0
open("/tmp/pdf-audit/large-dpt.pdf", "wb").write(body)
info = subprocess.run(["pdfinfo", "/tmp/pdf-audit/large-dpt.pdf"], capture_output=True, text=True).stdout
pages = [l.split(":")[1].strip() for l in info.splitlines() if l.startswith("Pages")]
check(f"6-photo PDF generated: {len(body)//1024}KB, {pages[0] if pages else '?'} pages in {gen_t:.2f}s",
      bool(pages) and gen_t < 15, f"{gen_t:.2f}s")

# ── cleanup synthetic reports ──
api("DELETE", f"/api/pipeline-inspections/{rid}")
api("DELETE", f"/api/pipeline-inspections/{did}")
print("  synthetic reports deleted")
print(f"\n═══ large-report {'PASS' if ok_all[0] else 'FAIL'} ═══")
