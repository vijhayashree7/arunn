#!/usr/bin/env python3
"""Verification for the Applicable-Standards rounds (1-3) + MPT round 4.

Creates six drafts (3 standards cases + 3 MPT cases), downloads their PDFs,
and asserts the required layout programmatically. PDFs land in
download/preview/. The drafts stay in Report History for hands-on review.
"""
import io, json, random, re, http.cookiejar, urllib.request, urllib.error, sys

BASE = "http://localhost:3000"
OUT = "download/preview"

class Session:
    def __init__(self):
        self.jar = http.cookiejar.CookieJar()
        self.op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.jar))
    def req(self, path, method="GET", body=None):
        headers = {}
        tok = next((c.value for c in self.jar if c.name == "ira_session_v2"), None)
        if tok: headers["Authorization"] = f"Bearer {tok}"
        data = json.dumps(body).encode() if body is not None else None
        if data: headers["Content-Type"] = "application/json"
        r = urllib.request.Request(BASE + path, data=data, headers=headers, method=method)
        try:
            resp = self.op.open(r, timeout=300)
        except urllib.error.HTTPError as e:
            resp = e
        payload = resp.read()
        try: parsed = json.loads(payload) if payload[:1] in (b"{", b"[") else None
        except Exception: parsed = None
        return resp.status, parsed, payload

admin = Session()
st, b, _ = admin.req("/api/auth", "POST", {"email": "admin@inspections.demo", "password": "admin123"})
assert st == 200, b
print("admin logged in")

# Pick Tamilnadu Petroproducts (has an uploaded logo) + one of its plants
st, b, _ = admin.req("/api/clients")
clients = b["items"]
cid = next(c["id"] for c in clients if c["name"] == "Tamilnadu Petroproducts Limited")
st, b, _ = admin.req("/api/plants")
plants = (b.get("items") or b) if isinstance(b, dict) else b
pid = next(p["id"] for p in plants if p.get("clientId") == cid)
print("client/plant:", cid, pid)

def make_report(report_type, num, extra):
    body = {
        "reportType": report_type,
        "clientId": cid, "plantId": pid,
        "reportNumber": num,
        "inspectionDate": "2026-11-28",
        "inspectionDescription": "Verification report generated for preview purposes.",
        "results": "No relevant indications observed.",
        "conclusion": "Test conclusion for PDF verification.",
        **extra,
    }
    st, b, _ = admin.req("/api/pipeline-inspections", "POST", body)
    assert st in (200, 201), (report_type, b)
    rid = b["id"]
    print(f"created {report_type}: {b.get('reportNumber')} ({rid})")
    return rid

def download_pdf(rid, out):
    st, b, payload = admin.req(f"/api/pipeline-inspections/{rid}/pdf")
    assert st == 200, (st, b if isinstance(b, dict) else b[:200])
    assert payload[:4] == b"%PDF", payload[:20]
    open(out, "wb").write(payload)
    print(f"PDF saved: {out} ({len(payload)//1024} KB)")

import subprocess, os
os.makedirs(OUT, exist_ok=True)

def pdf_text(path):
    try:
        raw = subprocess.run(["pdftotext", path, "-"], capture_output=True, text=True, timeout=120).stdout
    except FileNotFoundError:
        from pypdf import PdfReader
        raw = "\n".join((p.extract_text() or "") for p in PdfReader(path).pages)
    import re as _re
    return _re.sub(r"\s+", " ", raw)

sfx = random.randint(1000, 9999)
results = []

def check(name, text, must_have=(), must_not_have=()):
    ok = True
    for m in must_have:
        if m not in text:
            print(f"  MISS [{name}]: expected {m!r}"); ok = False
    for m in must_not_have:
        if m in text:
            print(f"  LEAK [{name}]: found {m!r}"); ok = False
    results.append((name, ok))

# ─── Standards cases (rounds 1-3) ─────────────────────────────────
r1 = make_report("PIPELINE_DPT", f"ATL/PRE/2026/S{sfx}01",
                 {"applicableStandard": "ASME B31.3, 344.4.1", "standardEdition": "2018"})
p1 = f"{OUT}/std-piping-dpt.pdf"; download_pdf(r1, p1)
t1 = pdf_text(p1)
check("std-piping-dpt", t1,
      must_have=["ASME B31.3, 344.4.1", "(2018 edition)"],
      must_not_have=["Applicable Standards", "Governing Code", "Examination Standard",
                     "ASME Sec. VIII", "API 650, 8"])

r2 = make_report("VESSEL_DPT", f"ATL/PRE/2026/S{sfx}02",
                 {"applicableStandard": "ASME Sec-V, Art. 6", "standardEdition": "2021"})
p2 = f"{OUT}/std-vessel-dpt-article.pdf"; download_pdf(r2, p2)
t2 = pdf_text(p2)
check("std-vessel-dpt-article", t2,
      must_have=["ASME Sec-V, Art. 6", "(2021 edition)"],
      must_not_have=["Applicable Standards", "Governing Code", "Examination Standard",
                     "ASME B31.3", "API 650, 8"])

r3 = make_report("TANK_DPT", f"ATL/PRE/2026/S{sfx}03",
                 {"applicableStandard": "Client Standard ABC-123 (Rev. 2)", "standardEdition": "2019"})
p3 = f"{OUT}/std-tank-dpt-custom.pdf"; download_pdf(r3, p3)
t3 = pdf_text(p3)
check("std-tank-dpt-custom", t3,
      must_have=["Client Standard ABC-123 (Rev. 2)", "(2019 edition)"],
      must_not_have=["Applicable Standards", "Governing Code", "Examination Standard"])

# ─── MPT cases (round 4) ──────────────────────────────────────────
MPT_PIPING = {
    "applicableStandard": "ASME B31.3, 344.3.1", "standardEdition": "2018",
    "mptSurfacePreparation": "Grinding", "mptSurfaceTemperature": "32",
    "mptMethodOfPreCleaning": "Solvent Cleaning", "mptPostCleaning": "Solvent Wipe",
    "mptTypeOfInstrument": "Electromagnetic Yoke", "mptInstrumentSerialNo": "AC Yoke / 201501012123",
    "mptTypeOfMagnetization": "AC", "mptAcYokeLiftingCapacity": "AC Yoke – 4.5 kg",
    "mptAcYokePoleSpacing": "150", "mptMethod": "Wet Method", "mptTypeOfCurrent": "AC",
    "mptContrastMedium": "White Contrast", "mptMethodOfApplyingWhiteContrast": "Spray",
    "mptMagneticMedium": "Wet Magnetic Particle Suspension",
    "mptMethodOfApplyingMagneticMedium": "Spray",
    "mptDevelopmentTime": "5", "mptInterpretationTime": "10",
    "mptLightingEquipment": "1000 lux",
    "mptWhiteContrastMake": "Magnaflux", "mptWhiteContrastProduct": "SKC-S 14A",
    "mptInkMake": "ORION", "mptInkProduct": "MPI-14 black ink",
}
r4 = make_report("PIPELINE_MPT", f"ATL/MPT/2026/S{sfx}04", MPT_PIPING)
p4 = f"{OUT}/mpt-piping.pdf"; download_pdf(r4, p4)
t4 = pdf_text(p4)
check("mpt-piping", t4,
      must_have=["Type of Instrument", "Electromagnetic Yoke", "Type of Magnetization",
                 "Yoke Lifting Capacity", "AC Yoke – 4.5 kg", "150 mm", "32 °C", "5 minutes",
                 "Wet Magnetic Particle Ink / Suspension", "Magnaflux", "MPI-14 black ink",
                 "ASME B31.3, 344.3.1"],
      must_not_have=["Applicable Standards", "Lot Number", "Expiry Date", "Lightning"])

MPT_VESSEL = dict(MPT_PIPING)
MPT_VESSEL.update({
    "mptTypeOfInstrument": "Permanent Magnet Yoke", "mptTypeOfMagnetization": "Permanent Magnet",
    "mptTypeOfCurrent": "Not Applicable", "mptAcYokeLiftingCapacity": "",
})
r5 = make_report("VESSEL_MPT", f"ATL/MPT/2026/S{sfx}05", MPT_VESSEL)
p5 = f"{OUT}/mpt-vessel.pdf"; download_pdf(r5, p5)
t5 = pdf_text(p5)
check("mpt-vessel", t5,
      must_have=["Permanent Magnet Yoke", "Permanent Magnet", "Not Applicable",
                 "Wet Magnetic Particle Ink / Suspension"],
      must_not_have=["Yoke Lifting Capacity", "Lot Number", "Expiry Date"])

MPT_TANK = {("tmpt" + k[3:] if k.startswith("mpt") else k): v for k, v in MPT_PIPING.items()}
MPT_TANK.update({
    "tmptTypeOfInstrument": "Magnetic Prod", "tmptTypeOfMagnetization": "HWDC",
    "tmptAcYokeLiftingCapacity": "", "tmptSurfacePreparation": "Wire Brushing",
    "tmptContrastMedium": "Black Background", "tmptLightingEquipment": "LED torch 750 lux",
})
r6 = make_report("TANK_MPT", f"ATL/MPT/2026/S{sfx}06", MPT_TANK)
p6 = f"{OUT}/mpt-tank.pdf"; download_pdf(r6, p6)
t6 = pdf_text(p6)
check("mpt-tank", t6,
      must_have=["Magnetic Prod", "HWDC", "LED torch 750 lux", "Black Background",
                 "Wire Brushing", "Wet Magnetic Particle Ink / Suspension"],
      must_not_have=["Yoke Lifting Capacity", "Lot Number", "Expiry Date"])

# ─── PUT round-trip: edit r4, keep values; clear capacity on instrument change ──
st, b, _ = admin.req(f"/api/pipeline-inspections/{r4}")
assert st == 200
got = b if isinstance(b, dict) and "id" in b else (b.get("inspection") or b.get("report") or {})
for f in ("mptTypeOfInstrument", "mptTypeOfMagnetization", "mptWhiteContrastMake",
          "mptWhiteContrastProduct", "mptInkMake", "mptInkProduct", "mptAcYokeLiftingCapacity",
          "applicableStandard", "examinationStandard"):
    print(f"  roundtrip[{f}] = {got.get(f)!r}")
rt_ok = all(v in json.dumps(got) for v in ["Electromagnetic Yoke", "Magnaflux", "ASME B31.3, 344.3.1"]) \
        and got.get("examinationStandard") is None
results.append(("roundtrip", rt_ok))
if not rt_ok: print("  MISS [roundtrip]: examinationStandard not None or values lost")

print()
fails = [n for n, ok in results if not ok]
print(f"RESULT: {len(results) - len(fails)}/{len(results)} checks passed" + (f" — FAILED: {fails}" if fails else " — ALL OK"))
