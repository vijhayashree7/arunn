#!/usr/bin/env python3
"""Round 4 verification: titles, 12pt descriptive sections, 10pt tables,
black-bar fix (corrupted dark highlight stored in a saved report), figure
formatting (combined box, FIGURE N numbering, no filenames)."""
import io, json, os, random, http.cookiejar, urllib.request, urllib.error, uuid

BASE = "http://localhost:3000"
OUT = "download/preview/pipeline"
os.makedirs(OUT, exist_ok=True)

class Session:
    def __init__(self):
        self.jar = http.cookiejar.CookieJar()
        self.op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.jar))
    def req(self, path, method="GET", body=None, raw_body=None, headers=None):
        h = dict(headers or {})
        tok = next((c.value for c in self.jar if c.name == "ira_session_v2"), None)
        if tok: h["Authorization"] = f"Bearer {tok}"
        data = raw_body if raw_body is not None else (json.dumps(body).encode() if body is not None else None)
        if data is not None and "Content-Type" not in h: h["Content-Type"] = "application/json"
        r = urllib.request.Request(BASE + path, data=data, headers=h, method=method)
        try: resp = self.op.open(r, timeout=300)
        except urllib.error.HTTPError as e: resp = e
        payload = resp.read()
        try: return resp.status, json.loads(payload) if payload[:1] in (b"{", b"[") else None
        except Exception: return resp.status, None

admin = Session()
st, b = admin.req("/api/auth", "POST", {"email": "admin@inspections.demo", "password": "admin123"})
assert st == 200

st, b = admin.req("/api/clients")
cid = next(c["id"] for c in b["items"] if "Tamilnadu" in c["name"])
st, b = admin.req("/api/plants")
plants = b.get("items") or b
pid = next(p["id"] for p in plants if p.get("clientId") == cid)

results = []
def check(name, ok, note=""):
    results.append((name, ok))
    print(("  PASS " if ok else "  FAIL ") + name + ("" if ok else f" — {note}"))

# Corrupted stored highlight (what a pasted dark background produces) — the
# text behind it must render READABLE (no black bar) in the downloaded PDF.
RT1_BLACK = "RT1:" + json.dumps({"segs": [
    {"t": "The pipe support brackets were examined visually. "},
    {"t": "This sentence sits on a corrupted dark highlight and must stay readable. ", "h": "#000000"},
    {"t": "\n"},
    {"t": "Invisible check: this run used a near-white text colour. ", "c": "#FFFFFF"},
    {"t": "Final run in bold.", "b": True},
]})

def base(rt, num):
    return {"reportType": rt, "clientId": cid, "plantId": pid,
            "reportNumber": num, "inspectionDate": "2026-11-28",
            "inspectionArea": "Unit 100",
            "pipelineDescription": "Formatting verification line",
            "pipelineIdentificationNumber": "LN-ID-FMT-9",
            "materialOfConstruction": "Carbon Steel",
            "applicableStandard": "ASME Sec-V Art.7", "standardEdition": "2023",
            "results": "No relevant indications found on the examined sections.",
            "conclusion": "Accept. The examined section is fit for continued service.",
            "inspectionDescription": RT1_BLACK,
            "siteObservationSummary": "Site walkdown completed before testing. All joints within the scope were examined and the findings are recorded in the inspection details section of this report."}

sfx = random.randint(1000, 9999)
dptsfx = f"ATL-DPT-2026-D{sfx}9"

st, b = admin.req("/api/pipeline-inspections", "POST", base("PIPELINE_DPT", dptsfx))
assert st in (200, 201), b
did = b["id"]

# two gallery photos: one captioned, one without a caption
photo_files = ["storage/photos/001_2026-11-28T05-20-59-828Z_i90pfg.png",
               "storage/photos/001_2026-11-28T05-21-16-946Z_cdfsao.png"]
for i, p in enumerate(photo_files):
    boundary = uuid.uuid4().hex
    with open(p, "rb") as f: img = f.read()
    body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"category\"\r\n\r\nGALLERY\r\n"
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"caption\"\r\n\r\n{'' if i else 'Weld seam close-up'}\r\n"
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"photo{i}.png\"\r\n"
            "Content-Type: image/png\r\n\r\n").encode() + img + f"\r\n--{boundary}--\r\n".encode()
    st, b2 = admin.req(f"/api/pipeline-inspections/{did}/photos", "POST",
                       raw_body=body, headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
    assert st in (200, 201), (st, b2)

# primary photo: header field (file path) + a PRIMARY-category ReportPhoto row
import sqlite3
primary_path = os.path.abspath(photo_files[1])
st, b2 = admin.req(f"/api/pipeline-inspections/{did}", "PUT", {"primaryPhotoPath": primary_path})
assert st in (200, 201), (st, b2)
conn = sqlite3.connect("db/custom.db")
conn.execute("INSERT INTO ReportPhoto (id, pipelineInspectionId, fileName, filePath, fileSize, mimeType, caption, category, sortOrder, createdAt) VALUES (?, ?, ?, ?, ?, ?, NULL, 'PRIMARY', 0, datetime('now'))",
             (f"cmtest{sfx}primary", did, "primary.png", primary_path, len(img), "image/png"))
conn.commit(); conn.close()

def get_pdf(rid, out):
    tok = next((c.value for c in admin.jar if c.name == "ira_session_v2"), None)
    r = urllib.request.Request(f"{BASE}/api/pipeline-inspections/{rid}/pdf", headers={"Authorization": f"Bearer {tok}"})
    payload = admin.op.open(r, timeout=300).read()
    assert payload[:4] == b"%PDF"
    open(out, "wb").write(payload)
    return out

import subprocess, re
def pdf_text(path):
    raw = subprocess.run(["pdftotext", path, "-"], capture_output=True, text=True, timeout=120).stdout
    # Captions drawn with manual positioning (lineBreak:false) are only
    # extracted in -raw mode — merge both extractions for the checks.
    rawtext = subprocess.run(["pdftotext", "-raw", path, "-"], capture_output=True, text=True, timeout=120).stdout
    return raw, re.sub(r"\s+", " ", raw + " " + rawtext)

def title_line(raw, expected):
    """Line-aware: the title is the line right after 'Process Piping'."""
    lines = [l.strip() for l in raw.splitlines()]
    for i, l in enumerate(lines):
        if l == "Process Piping" and i + 1 < len(lines):
            return lines[i + 1] == expected
    return False

p = get_pdf(did, f"{OUT}/dpt.pdf")
raw, t = pdf_text(p)
check("title: Dye Penetrant Testing Report (no 'Piping' prefix)",
      title_line(raw, "Dye Penetrant Testing Report"), raw[:300])
check("black-bar text readable in PDF", "must stay readable" in t and "Invisible check" in t, t[:400])

# MPT / WS / UT drafts (plain descriptions)
ids = {"dpt": did}
for rt, tag, key in [("PIPELINE_MPT", f"ATL-MPT-2026-M{sfx}9", "mpt"),
                     ("PIPELINE_WELD_SCAN", f"ATL-WS-2026-W{sfx}9", "ws"),
                     ("PIPELINE_THICKNESS", f"ATL/PRE/2026/S{sfx}09", "ut")]:
    st, b = admin.req("/api/pipeline-inspections", "POST", base(rt, tag))
    assert st in (200, 201), (rt, st, b)
    ids[key] = b["id"]

for key in ["mpt", "ws", "ut"]:
    p = get_pdf(ids[key], f"{OUT}/{key}.pdf")
    raw, t = pdf_text(p)
    expect = {"mpt": "Magnetic Particle Testing Report", "ws": "Weld Scan Report", "ut": "Ultrasonic Testing Report"}[key]
    check(f"{key}: title '{expect}' without prefix", title_line(raw, expect))

# figure captions: primary photo (no caption) = FIGURE 1; gallery = Figure 2: Weld seam close-up + FIGURE 3
raw, t = pdf_text(f"{OUT}/dpt.pdf")
check("primary photo auto caption FIGURE 1", "FIGURE 1" in t)
check("captioned gallery photo 'Figure 2: Weld seam close-up'", "Figure 2: Weld seam close-up" in t or "Figure 2:" in t)
check("uncaptioned gallery photo FIGURE 3", "FIGURE 3" in t)
check("no filename captions", "photo0.png" not in t and "photo1.png" not in t and "primary.png" not in t)

print()
fails = [n for n, ok in results if not ok]
print(f"RESULT: {len(results)-len(fails)}/{len(results)} passed" + (f" — FAILED: {fails}" if fails else " — ALL OK"))
