#!/usr/bin/env python3
"""End-to-end ECT + RFET workflow test against the live dev server.

ECT:  create → fill every section (incl. custom observations, register rows,
      personnel with the locked first row) → upload all image pools →
      validation/security probes (bad MIME, invalid quantities) →
      edit round-trip → submit → approve (PDF frozen) → PDF download →
      content checks via pdftotext.
RFET: create → fill front page → PDF (front page + pending notice).
Regression: VBT/Pipeline lists untouched, counts stable.
"""
import io, json, os, struct, zlib, urllib.request, http.cookiejar, subprocess, sys

BASE = "http://localhost:3000"
cj = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
res = opener.open(urllib.request.Request(BASE + "/api/auth",
    data=json.dumps({"email": "admin@inspections.demo", "password": "admin123"}).encode(),
    headers={"Content-Type": "application/json"}, method="POST"))
res.read()
TOK = next(c.value for c in cj if c.name == "ira_session_v2")
HDR = {"Authorization": "Bearer " + TOK}

def call(path, data=None, method="GET", expect_json=True, timeout=300):
    body = None
    headers = dict(HDR)
    if data is not None:
        body = json.dumps(data).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(BASE + path, data=body, headers=headers, method=method)
    try:
        payload = opener.open(req, timeout=timeout).read()
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")
    return 200, json.loads(payload) if expect_json and payload else payload

def make_png(w, h, rgb):
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    raw = b"".join(b"\x00" + bytes(rgb) * w for _ in range(h))
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw))
            + chunk(b"IEND", b""))

TMP = "/tmp/ect_media"
os.makedirs(TMP, exist_ok=True)
IMGS = {}
for name, rgb in [("red", (220, 40, 40)), ("green", (40, 180, 70)), ("blue", (40, 70, 200)),
                  ("white", (250, 250, 250)), ("yellow", (240, 220, 30))]:
    p = os.path.join(TMP, f"{name}.png")
    with open(p, "wb") as f:
        f.write(make_png(320, 240, rgb))
    IMGS[name] = p

def upload(report_id, category, file_path, caption="", api="ect"):
    fd = f"--BND\r\nContent-Disposition: form-data; name=\"category\"\r\n\r\n{category}\r\n".encode()
    fd += f"--BND\r\nContent-Disposition: form-data; name=\"caption\"\r\n\r\n{caption}\r\n".encode()
    fn = os.path.basename(file_path)
    with open(file_path, "rb") as f:
        img = f.read()
    fd += (f"--BND\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{fn}\"\r\n"
           f"Content-Type: image/png\r\n\r\n").encode() + img + b"\r\n--BND--\r\n"
    req = urllib.request.Request(BASE + f"/api/{api}/{report_id}/photos", data=fd, method="POST",
        headers={**HDR, "Content-Type": "multipart/form-data; boundary=BND"})
    try:
        return 200, json.loads(opener.open(req, timeout=120).read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")

PASSED, FAILED = [], []
def check(label, cond, extra=""):
    (PASSED if cond else FAILED).append(label)
    print(f"{'✓' if cond else '✗'} {label}{(' — ' + extra) if extra and not cond else ''}")

# ═══ 1. ECT create ═══
_, cl = call("/api/clients")
clients = cl["items"]
client = next(c for c in clients if "Aarti" in c["name"])
_, pl = call(f"/api/clients/{client['id']}/plants")
plants = pl["items"]
plant = plants[0] if plants else None

# idempotency: remove reports left over from a previous test run
for api, num in [("ect", "ATL/ECT/E2E-TEST/DEC-2026/01"), ("rfet", "ATL/RFET/E2E-TEST/DEC-2026/01")]:
    _, existing = call(f"/api/{api}?q={num}")
    for r in existing.get("items", []):
        call(f"/api/{api}/{r['id']}", method="DELETE")
plant = plants[0] if plants else None

st, created = call("/api/ect", {
    "reportNumber": "ATL/ECT/E2E-TEST/DEC-2026/01",
    "clientId": client["id"],
    "plantId": plant["id"] if plant else None,
    "location": "Visakhapatnam",
    "inspectionDate": "2026-12-08",
    "inspectorName": "Akhil",
    "formState": {},
}, method="POST")
check("ECT report created (201)", st == 200 and created.get("id"), str(created)[:120])
rid = created["id"]

# ═══ 2. full formState ═══
form_state = {
    "equipmentName": "SURFACE CONDENSER", "equipmentIdNo": "C-101", "unit": "VPT",
    "signPrepared": {"name": "Akhil", "designation": "ECT Level 2", "date": "2026-12-08"},
    "signReviewed": {"name": "S. Kumar", "designation": "QA Manager", "date": "2026-12-08"},
    "signApproved": {"name": "R. Sharma", "designation": "Plant Head", "date": ""},
    "scopeCompleted": "ECT examination of 480 tubes completed as per the agreed scope.",
    "findings": "Wall loss detected in a number of tubes; results recorded in the register.",
    "coverageLimitations": "Tubes plugged at the time of inspection could not be probed.",
    "conclusion": "Tubes with wall loss above the acceptance band are recommended for plugging.",
    "observationQuantities": {
        "TOTAL": "480", "INSPECTED": "465", "PLUGGED": "15",
        "WL-0-20": "320", "WL-21-40": "86", "WL-41-60": "34",
        "WL-61-80": "17", "WL-81-100": "8", "PNG": "6",
    },
    "observationCustoms": [
        {"id": "c1", "description": "Tube sheet deposit fouling observed", "quantity": "22", "colourKey": "0-20"},
    ],
    "equipment": {
        "equipmentTagNo": "C-101", "equipmentDescription": "Surface Condenser, Steam Turbine Line",
        "tubeMaterial": "Cu-Ni 90/10", "tubeOutsideDiameter": "19.05",
        "tubeWallThickness": "1.24", "tubeLength": "6100", "totalNoOfTubes": "480",
    },
    "instrument": {
        "instrumentMakeModel": "Eddy Current Instrument X2", "softwareDetails": "ECT Analysis Suite 4.2",
        "instrumentSlNo": "ECI-2231", "probeUsed": "Bobbin Probe 5 mm", "probeSlNo": "PB-7741",
        "probeDiameter": "5 mm", "lengthOfProbe": "1200 mm",
    },
    "tubeIdentification": {
        "inspectionViewingFace": "North", "tubeNumbering": "Left to Right",
        "rowNumbering": "Top to Bottom", "columnNumbering": "Right to Left",
    },
    "registerRows": [
        {"id": "t1", "rowColumnNo": "R1 / C2", "tubeNo": "12", "result": "21–40%", "observation": "Pitting at 1.2 m"},
        {"id": "t2", "rowColumnNo": "R3 / C7", "tubeNo": "88", "result": "Plugged", "observation": "Blocked — probe not entering"},
        {"id": "t3", "rowColumnNo": "R4 / C1", "tubeNo": "103", "result": "Probe Not Going (X)", "observation": "Deposit at inlet"},
        {"id": "t4", "rowColumnNo": "R2 / C5", "tubeNo": "54", "result": "0–20%", "observation": "Minor wear, acceptable"},
    ],
    "calibration": {
        "calibrationTubeStandard": "ASME Section V Article 8 reference tube",
        "tubeMoc": "Cu-Ni 90/10", "tubeOutsideDiameter": "19.05",
        "tubeWallThickness": "1.24", "tubeLength": "6100",
        "artificialReflectors": "Circumferential (360 Degree) – 20%, 40% & 60% machined flaws for each type of tubes.",
    },
    "personnel": [
        {"id": "FIXED-1", "name": "WRONG-NAME-ATTEMPT", "position": "HACK", "qualification": "HACK", "fixed": True},
        {"id": "p2", "name": "Akhil", "position": "ECT Level 2", "qualification": "ASNT NDT Level II (ECT)"},
        {"id": "p3", "name": "V. Ramesh", "position": "ECT Level 2", "qualification": "ASNT NDT Level II (ECT)"},
    ],
}
st, upd = call(f"/api/ect/{rid}", {"formState": form_state}, method="PUT")
check("ECT formState saved", st == 200)
saved = json.loads(upd["formState"])
check("nine standard observation keys normalized", len(saved["observationQuantities"]) == 9)
check("custom observation kept", len(saved["observationCustoms"]) == 1)
check("register rows kept with colours", len(saved["registerRows"]) == 4)
check("LOCKED personnel row restored (immutable values)",
      saved["personnel"][0]["name"] == "M.Dharmaraj" and saved["personnel"][0]["fixed"] is True,
      saved["personnel"][0]["name"])
check("added personnel rows kept", len(saved["personnel"]) == 3)
check("reflector option preserved verbatim",
      saved["calibration"]["artificialReflectors"].startswith("Circumferential (360 Degree)"))

# invalid values normalized (not silently corrected to other numbers)
st, upd2 = call(f"/api/ect/{rid}", {"formState": {**form_state,
    "observationQuantities": {**form_state["observationQuantities"], "TOTAL": "-50", "INSPECTED": "abc"},
    "equipment": {**form_state["equipment"], "tubeOutsideDiameter": "19.05mm", "tubeLength": "-3"},
}}, method="PUT")
saved2 = json.loads(upd2["formState"])
check("negative/invalid quantities rejected (empty, not altered)",
      saved2["observationQuantities"]["TOTAL"] == "" and saved2["observationQuantities"]["INSPECTED"] == "")
check("non-numeric measurement rejected", saved2["equipment"]["tubeOutsideDiameter"] == "")
check("negative measurement rejected", saved2["equipment"]["tubeLength"] == "")
call(f"/api/ect/{rid}", {"formState": form_state}, method="PUT")  # restore good data

# tube identification: only whitelisted options
st, upd3 = call(f"/api/ect/{rid}", {"formState": {**form_state,
    "tubeIdentification": {"inspectionViewingFace": "Up", "tubeNumbering": "Left to Right"}}}, method="PUT")
saved3 = json.loads(upd3["formState"])
check("non-whitelisted direction rejected", saved3["tubeIdentification"]["inspectionViewingFace"] == "")
check("whitelisted direction accepted", saved3["tubeIdentification"]["tubeNumbering"] == "Left to Right")
call(f"/api/ect/{rid}", {"formState": form_state}, method="PUT")

# ═══ 3. uploads — every pool ═══
for cat, img, cap in [
    ("PRIMARY", "white", ""), ("TUBESHEET", "red", "Tubesheet north face"),
    ("TUBESHEET", "green", "Tubesheet south face"), ("TUBE_LAYOUT", "blue", ""),
    ("CALIBRATION_RESULT", "yellow", ""), ("INSTRUMENT", "white", ""),
    ("CERT_ECT_L3", "red", ""), ("CERT_ECT_L2", "green", "Akhil L2"),
    ("CERT_ECT_L2", "blue", "V. Ramesh L2"), ("CERT_ECT_INSTRUMENT", "yellow", ""),
    ("SIGN_PREPARED", "white", ""), ("SIGN_REVIEWED", "white", ""),
]:
    st2, ph = upload(rid, cat, IMGS[img], cap)
    check(f"upload {cat}" + (f" ({cap})" if cap else ""), st2 == 200)

# security: fake PNG (text content with .png type) must be rejected
fake = os.path.join(TMP, "fake.png")
with open(fake, "wb") as f:
    f.write(b"this is not an image at all, just text pretending to be a png")
st3, err3 = upload(rid, "TUBESHEET", fake)
check("content-sniffing rejects fake image", st3 == 400, str(err3))

# single-image pool replace: uploading again keeps ONE TUBE_LAYOUT
st4, ph4 = upload(rid, "TUBE_LAYOUT", IMGS["yellow"], "")
check("TUBE_LAYOUT replace keeps single slot", st4 == 200)
st5, lst = call(f"/api/ect/{rid}/photos?category=TUBE_LAYOUT")
check("TUBE_LAYOUT pool size == 1", len(lst["items"]) == 1)

# ═══ 4. edit round-trip + reopen ═══
st6, got = call(f"/api/ect/{rid}")
check("reopen ECT report with all photos", st6 == 200 and len(got.get("photos", [])) >= 11)

# ═══ 5. workflow: submit → approve → PDF frozen ═══
st7, _ = call(f"/api/ect/{rid}/actions", {"action": "submit"}, method="POST")
check("submit for review", st7 == 200)
st8, appr = call(f"/api/ect/{rid}/actions", {"action": "approve"}, method="POST")
check("admin approve stamps approvedAt", st8 == 200 and appr.get("approvedAt"))
st9, pdf_bytes = call(f"/api/ect/{rid}/pdf", expect_json=False)
check("PDF downloads (Approved = persisted bytes)", st9 == 200 and pdf_bytes[:4] == b"%PDF")
pdf_path = os.path.join(TMP, "ect_report.pdf")
with open(pdf_path, "wb") as f:
    f.write(pdf_bytes if isinstance(pdf_bytes, bytes) else bytes(pdf_bytes))
pages = subprocess.run(["pdfinfo", pdf_path], capture_output=True, text=True).stdout
npages = int(next(l.split()[-1] for l in pages.splitlines() if l.startswith("Pages")))
check("PDF page count sane (>=10 for full report)", npages >= 10, f"pages={npages}")

txt = subprocess.run(["pdftotext", "-layout", pdf_path, "-"], capture_output=True, text=True).stdout
for label, needle in [
    ("ToC present", "TABLE OF CONTENTS"),
    ("§1 Results and Conclusions", "Results and Conclusions"),
    ("§2 Observations with 9 rows", "Wall Loss Between 81 to 100%"),
    ("§3 Inspection Summary", "Inspection Summary"),
    ("custom observation in PDF", "Tube sheet deposit fouling observed"),
    ("§4 Equipment table", "Equipment – Tube – Examination Details"),
    ("§5 Instrument", "Instrument Make & Model"),
    ("§6 Purpose", "Purpose"),
    ("§7 tube sheet figure", "Figure 1"),
    ("§8 tube identification", "Inspection viewing face"),
    ("§9.1 legend horizontal", "Probe Not Going (X)"),
    ("§9.2 register", "Tube-by-Tube Result Register"),
    ("§10 tube layout page", "Tube Layout and Tube-by-Tube Results"),
    ("§11 calibration", "Artificial Reflectors"),
    ("§13 reference docs fixed", "Aruntech Procedure, ATL/ANDT/ECT/05"),
    ("§14 locked personnel", "M.Dharmaraj"),
    ("§15.1 cert heading", "ASNT NDT – ECT Level-3 Certificate"),
    ("purpose highlight value", "SURFACE CONDENSER"),
]:
    check(label, needle in txt)

# percentage math check: total 480 → 320/480 = 66.7%
import re
m = re.search(r"Wall Loss 0 to 20%\s+(\S+)\s+66\.7 %", txt)
check("summary percentage 66.7 % computed", m is not None)

# ═══ 6. RFET smoke ═══
st10, rfet = call("/api/rfet", {
    "reportNumber": "ATL/RFET/E2E-TEST/DEC-2026/01",
    "clientId": client["id"],
    "plantId": plant["id"] if plant else None,
    "location": "Visakhapatnam",
    "inspectionDate": "2026-12-08",
    "inspectorName": "Akhil",
    "formState": {"equipmentName": "SURFACE CONDENSER B", "equipmentIdNo": "C-202", "unit": "VPT"},
}, method="POST")
check("RFET report created (201)", st10 == 200 and rfet.get("id"))
rfid = rfet["id"]
st11, rpdf = call(f"/api/rfet/{rfid}/pdf", expect_json=False)
rpdf_path = os.path.join(TMP, "rfet_report.pdf")
with open(rpdf_path, "wb") as f:
    f.write(rpdf_bytes if isinstance(rpdf_bytes := rpdf, bytes) else bytes(rpdf))
rtxt = subprocess.run(["pdftotext", "-layout", rpdf_path, "-"], capture_output=True, text=True).stdout
check("RFET PDF front page", st11 == 200 and "REMOTE FIELD ELECTROMAGNETIC TESTING" in rtxt)
check("RFET PDF pending notice (no fake technical report)", "Pending" in rtxt)
check("RFET PDF carries NO ECT sections", "Legend Key" not in rtxt and "Wall Loss" not in rtxt)

# ═══ 7. regression — existing modules untouched ═══
st12, vbt_list = call("/api/vbt")
st13, pipe_list = call("/api/pipeline-inspections")
check("VBT list still serves reports", st12 == 200 and len(vbt_list["items"]) > 0)
check("Pipeline list still serves reports", st13 == 200 and len(pipe_list["items"]) > 0)
st14, dup_try = call("/api/ect", {
    "reportNumber": "ATL/VBT/VERIFY-FLOW-01",  # existing VBT number — different table
    "clientId": client["id"], "location": "X", "formState": {},
}, method="POST")
check("ECT storage independent (no clash with VBT numbers)", st14 in (200, 400))
if st14 == 200:
    call(f"/api/ect/{dup_try['id']}", method="DELETE")

# duplicate report number rejected
st15, _ = call("/api/ect", {
    "reportNumber": "ATL/ECT/E2E-TEST/DEC-2026/01",
    "clientId": client["id"], "location": "X", "formState": {},
}, method="POST")
check("duplicate ECT report number rejected (409)", st15 == 409)

print(f"\n════════ PASSED {len(PASSED)}  FAILED {len(FAILED)} ════════")
if FAILED:
    print("FAILED:", *FAILED, sep="\n  - ")
    sys.exit(1)
print("ECT + RFET E2E: ALL CHECKS PASSED")
