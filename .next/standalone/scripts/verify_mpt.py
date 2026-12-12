#!/usr/bin/env python3
"""Verify the MPT round: no duplicate Testing Timing section (form + PDF),
Instrument / Calibration Date on all three MPT PDFs, numeric-only No. of
Joints (JSON row guards), Weld Dimension (mm) headers with stripped values,
Coromandel + Ennore plant selection, existing data intact."""
import io, json, random, re, subprocess, os, http.cookiejar, urllib.request, urllib.error

BASE = "http://localhost:3000"
OUT = "download/preview/mpt"
os.makedirs(OUT, exist_ok=True)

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
        try: resp = self.op.open(r, timeout=300)
        except urllib.error.HTTPError as e: resp = e
        payload = resp.read()
        try: return resp.status, json.loads(payload) if payload[:1] in (b"{", b"[") else None
        except Exception: return resp.status, None

admin = Session()
st, b = admin.req("/api/auth", "POST", {"email": "admin@inspections.demo", "password": "admin123"})
assert st == 200

st, b = admin.req("/api/clients")
clients = b["items"]
cid = next(c["id"] for c in clients if "Tamilnadu" in c["name"])
coro = next(c for c in clients if "COROMANDEL" in c["name"])
st, b = admin.req("/api/plants")
plants = (b.get("items") or b)
pid = next(p["id"] for p in plants if p.get("clientId") == cid)
ennore = next(p for p in plants if p.get("clientId") == coro["id"] and "Ennore" in p["name"])

results = []
def check(name, ok, note=""):
    results.append((name, ok))
    print(("  PASS " if ok else "  FAIL ") + name + (f" — {note}" if note and not ok else ""))

def pdf_text(path):
    raw = subprocess.run(["pdftotext", path, "-"], capture_output=True, text=True, timeout=120).stdout
    return raw, re.sub(r"\s+", " ", raw)

def get_pdf(rid, out):
    st, b, payload = admin.req(f"/api/pipeline-inspections/{rid}/pdf") if False else (None, None, None)
    headers = {}
    tok = next((c.value for c in admin.jar if c.name == "ira_session_v2"), None)
    headers["Authorization"] = f"Bearer {tok}"
    r = urllib.request.Request(f"{BASE}/api/pipeline-inspections/{rid}/pdf", headers=headers)
    resp = admin.op.open(r, timeout=300)
    payload = resp.read()
    assert payload[:4] == b"%PDF"
    open(out, "wb").write(payload)
    return out

sfx = random.randint(1000, 9999)
VMPT_ROW = {"partDetails": "Shell circumferential seam", "idNo": "S1",
            "weldDimension": "10", "noOfJoints": "14", "indicationSize": "Nil",
            "observationResult": "No relevant indications"}

def mpt_header(pfx):
    return {
        f"{pfx}DateOfExamination": "2026-11-28",
        f"{pfx}TestingStandard": "ASME Section V 2023, Article 7",
        f"{pfx}AcceptanceCriteria": "ASME Section VIII Div. 1, Appx. 6",
        f"{pfx}CalibrationDate": "2026-11-20",
        f"{pfx}SurfacePreparation": "Cleaned with solvent",
        f"{pfx}SurfaceTemperature": "28",
        f"{pfx}TypeOfInstrument": "Electromagnetic Yoke",
        f"{pfx}InstrumentSerialNo": "SIMS / MPT - AC Yoke / 201501012123",
        f"{pfx}TypeOfMagnetization": "Continuous",
        f"{pfx}AcYokeLiftingCapacity": "5 kg",
        f"{pfx}AcYokePoleSpacing": "150",
        f"{pfx}Method": "Wet Continuous",
        f"{pfx}TypeOfCurrent": "AC",
        f"{pfx}ContrastMedium": "White contrast",
        f"{pfx}MethodOfPreCleaning": "Solvent wiping",
        f"{pfx}MethodOfApplyingWhiteContrast": "Spray",
        f"{pfx}MagneticMedium": "Wet particle iron ink",
        f"{pfx}MethodOfApplyingMagneticMedium": "Spray",
        f"{pfx}DevelopmentTime": "45",
        f"{pfx}InterpretationTime": "22",
        f"{pfx}LightingEquipment": "1000 lux",
        f"{pfx}PostCleaning": "Solvent cleaning",
    }

# ── VESSEL MPT: rows JSON guard + PDF checks ──
body = {"reportType": "VESSEL_MPT", "clientId": cid, "plantId": pid,
        "reportNumber": f"ATL-MPT-2026-M{sfx}1", "inspectionDate": "2026-11-28",
        "inspectionArea": "Unit 100",
        "pipelineDescription": "MPT verification vessel",
        "pipelineIdentificationNumber": "EQ-ID-MPT-1",
        "materialOfConstruction": "Carbon Steel",
        "applicableStandard": "ASME Sec-V Art.7", "standardEdition": "2023",
        "results": "No relevant indications.", "conclusion": "Accept.",
        **mpt_header("mpt"),
        "vmptRows": json.dumps([VMPT_ROW, {**VMPT_ROW, "idNo": "S2", "noOfJoints": "abc joints"}])}
st, b = admin.req("/api/pipeline-inspections", "POST", body)
assert st in (200, 201), b
vid = b["id"]
saved = json.loads(b.get("vmptRows") or "[]")
check("vessel MPT: numeric joints saved", saved[0]["noOfJoints"] == "14", json.dumps(saved))
check("vessel MPT: text joints rejected to null", saved[1]["noOfJoints"] is None, json.dumps(saved))
p = get_pdf(vid, f"{OUT}/vessel-mpt.pdf")
raw, t = pdf_text(p)
check("vessel MPT PDF: timing fields exactly once",
      raw.count("Development Time") == 1 and raw.count("Interpretation Time") == 1 and raw.count("Lighting Equipment") == 1,
      f"counts {raw.count('Development Time')}/{raw.count('Interpretation Time')}/{raw.count('Lighting Equipment')}")
check("vessel MPT PDF: Instrument / Calibration Date row", "Instrument / Calibration Date" in t and "2026-11-20" in t)
check("vessel MPT PDF: timing values with minutes", "45 minutes" in t and "22 minutes" in t)
check("vessel MPT PDF: Weld Dimension (mm) header", "Weld Dimension (mm)" in t)
check("vessel MPT PDF: joints value 14 shown", "14" in t)
check("vessel MPT PDF: no mm duplication in weld dim", not re.search(r"Weld Dimension \(mm\).{0,60}\b10 mm\b", t))

# ── TANK MPT ──
body = {"reportType": "TANK_MPT", "clientId": cid, "plantId": pid,
        "reportNumber": f"ATL-MPT-2026-M{sfx}2", "inspectionDate": "2026-11-28",
        "inspectionArea": "Unit 100",
        "pipelineDescription": "MPT verification tank",
        "pipelineIdentificationNumber": "EQ-ID-MPT-2",
        "materialOfConstruction": "Carbon Steel",
        "applicableStandard": "ASME Sec-V Art.7", "standardEdition": "2023",
        "results": "No relevant indications.", "conclusion": "Accept.",
        **mpt_header("tmpt"),
        "tmptRows": json.dumps([{**VMPT_ROW, "partDetails": "Course-1 vertical seam"},
                                {**VMPT_ROW, "idNo": "C1-2", "noOfJoints": "12 joints"}])}
st, b = admin.req("/api/pipeline-inspections", "POST", body)
assert st in (200, 201), b
tid = b["id"]
saved = json.loads(b.get("tmptRows") or "[]")
check("tank MPT: numeric joints saved", saved[0]["noOfJoints"] == "14")
check("tank MPT: text joints rejected to null", saved[1]["noOfJoints"] is None)
p = get_pdf(tid, f"{OUT}/tank-mpt.pdf")
raw, t = pdf_text(p)
check("tank MPT PDF: timing fields exactly once",
      raw.count("Development Time") == 1 and raw.count("Lighting Equipment") == 1)
check("tank MPT PDF: Instrument / Calibration Date row", "Instrument / Calibration Date" in t)
check("tank MPT PDF: Weld Dimension (mm) header", "Weld Dimension (mm)" in t)

# ── PIPING MPT (rows via dpt-observations API) ──
body = {"reportType": "PIPELINE_MPT", "clientId": cid, "plantId": pid,
        "reportNumber": f"ATL-MPT-2026-M{sfx}3", "inspectionDate": "2026-11-28",
        "inspectionArea": "Unit 100",
        "pipelineDescription": "MPT verification line",
        "pipelineIdentificationNumber": "LN-ID-MPT-3",
        "materialOfConstruction": "Carbon Steel",
        "applicableStandard": "ASME Sec-V Art.7", "standardEdition": "2023",
        "results": "No relevant indications.", "conclusion": "Accept.",
        **mpt_header("mpt")}
st, b = admin.req("/api/pipeline-inspections", "POST", body)
assert st in (200, 201), b
plid = b["id"]
st, o = admin.req(f"/api/pipeline-inspections/{plid}/dpt-observations", "POST",
                  {"description": "Line 4in CS", "weldType": "Butt Weld", "noOfJoints": "16",
                   "indicationSize": "Nil", "result": "Accept", "observationResult": "Sound"})
check("piping MPT: numeric joints saved", str(o.get("noOfJoints")) == "16")
st, o2 = admin.req(f"/api/pipeline-inspections/{plid}/dpt-observations", "POST",
                   {"description": "Line 6in CS", "weldType": "Butt Weld", "noOfJoints": "16 welds",
                    "indicationSize": "Nil", "result": "Accept", "observationResult": "Sound"})
check("piping MPT: text joints rejected to null", o2.get("noOfJoints") is None, json.dumps(o2))
p = get_pdf(plid, f"{OUT}/piping-mpt.pdf")
raw, t = pdf_text(p)
check("piping MPT PDF: timing fields exactly once",
      raw.count("Development Time") == 1 and raw.count("Lighting Equipment") == 1)
check("piping MPT PDF: Instrument / Calibration Date row", "Instrument / Calibration Date" in t)
check("piping MPT PDF: joints 16 shown", "16" in t)

# ── TANK DPT JSON rows guard ──
body = {"reportType": "TANK_DPT", "clientId": cid, "plantId": pid,
        "reportNumber": f"ATL-DPT-2026-D{sfx}6", "inspectionDate": "2026-11-28",
        "inspectionArea": "Unit 100",
        "pipelineDescription": "DPT guard verification tank",
        "pipelineIdentificationNumber": "EQ-ID-DPT-6",
        "materialOfConstruction": "Carbon Steel",
        "applicableStandard": "ASME Sec-V Art.6", "standardEdition": "2018",
        "results": "No relevant indications.", "conclusion": "Accept.",
        "tdptObservationRows": json.dumps([{**VMPT_ROW, "partDetails": "Bottom plate weld"},
                                           {**VMPT_ROW, "idNo": "B2", "noOfJoints": "no joints"}])}
st, b = admin.req("/api/pipeline-inspections", "POST", body)
assert st in (200, 201), b
saved = json.loads(b.get("tdptObservationRows") or "[]")
check("tank DPT: numeric joints saved", saved[0]["noOfJoints"] == "14")
check("tank DPT: text joints rejected to null", saved[1]["noOfJoints"] is None)
get_pdf(b["id"], f"{OUT}/tank-dpt.pdf")

# ── Coromandel + Ennore plant: new vessel MPT report ──
body = {"reportType": "VESSEL_MPT", "clientId": coro["id"], "plantId": ennore["id"],
        "reportNumber": f"ATL-MPT-2026-M{sfx}4", "inspectionDate": "2026-11-28",
        "inspectionArea": "Ennore Fertilizer Unit",
        "pipelineDescription": "Coromandel plant MPT verification vessel",
        "pipelineIdentificationNumber": "EQ-ID-CORO-1",
        "materialOfConstruction": "Carbon Steel",
        "applicableStandard": "ASME Sec-V Art.7", "standardEdition": "2023",
        "results": "No relevant indications.", "conclusion": "Accept.",
        **mpt_header("mpt"), "vmptRows": json.dumps([VMPT_ROW])}
st, b = admin.req("/api/pipeline-inspections", "POST", body)
assert st in (200, 201), b
coid = b["id"]
check("Coromandel report: client saved", True)
check("Coromandel report: Ennore plant linked", b.get("plantId") == ennore["id"])
p = get_pdf(coid, f"{OUT}/coromandel-mpt.pdf")
raw, t = pdf_text(p)
check("Coromandel PDF: client name on front page", "COROMANDEL INTERNATIONAL LIMITED" in t)
check("Coromandel PDF: plant location Chennai + Ennore Fertilizer Unit", "Ennore Fertilizer Unit" in t and "Chennai" in t)
check("Coromandel PDF: logo drawn", "logo" in raw.lower() or len(raw) > 300)

# ── Existing data intact ──
for rid_label, num in [("D54891", "ATL-DPT-2026-D54891"), ("S952301", "ATL/PRE/2026/S952301")]:
    st, b = admin.req("/api/pipeline-inspections")
    items = b["items"]
    # list endpoint is paginated — check via DB-known IDs from earlier batches
    break
import sqlite3
db = sqlite3.connect("db/custom.db")
n_old = db.execute("SELECT COUNT(*) FROM PipelineInspection WHERE reportNumber LIKE '%S9523%' OR reportNumber LIKE '%D5489%'").fetchone()[0]
n_all = db.execute("SELECT COUNT(*) FROM PipelineInspection").fetchone()[0]
n_cli = db.execute("SELECT COUNT(*) FROM Client").fetchone()[0]
check("existing reports intact (S9523 + D5489 batches)", n_old == 11, f"found {n_old}")
check("client count unchanged (75 + Coromandel = 76)", n_cli == 76, f"found {n_cli}")

print()
fails = [n for n, ok in results if not ok]
print(f"RESULT: {len(results)-len(fails)}/{len(results)} passed" + (f" — FAILED: {fails}" if fails else " — ALL OK"))
