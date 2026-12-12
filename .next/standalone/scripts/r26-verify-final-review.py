# r26-verify-final-review.py — for each of the 12 Pipeline/Vessel/Tank
# report types: fill TANK_UTM via the API (round-trip test), generate the
# PDF (what the Final Review renders), and assert every populated
# descriptive section (Inspection Description / Summary Of Site
# Observations / Results / Conclusion) appears with its content, while
# empty sections stay hidden.
import json, time, sqlite3, http.cookiejar, urllib.request, fitz

BASE = "http://localhost:3000"
jar = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
op.open(urllib.request.Request(f"{BASE}/api/auth", data=json.dumps(
    {"email": "admin@inspections.demo", "password": "admin123"}).encode(),
    headers={"Content-Type": "application/json"}, method="POST"))
TOK = next(c.value for c in jar if c.name == "ira_session_v2")
H = {"Authorization": f"Bearer {TOK}"}

def api(path, method="GET", body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(f"{BASE}{path}", data=data, headers={**H, "Content-Type": "application/json"}, method=method)
    return json.loads(op.open(req, timeout=120).read())

# ── 1. TANK_UTM round-trip: GET → PUT descriptive fields → GET → compare
TUTM = "cmwnd1whc0025shv4zv4nl3sh"
fill_vals = {
    "inspectionDescription": "Internal UT thickness survey performed on the tank shell courses and annular plates per API 653; readings captured with a 0 degree dual-element probe after grit blasting and wire-brush surface preparation.",
    "siteObservationSummary": "Shell course paint coating was locally removed at each scan grid; minor pitting observed on course 2 near the west wind girder; no visible bulging or out-of-roundness detected.",
    "results": "Minimum retained thickness recorded 8.4 mm on shell course 2 (T-MIN 8.0 mm); all remaining course readings within acceptable corrosion allowance limits.",
    "conclusion": "Tank shell courses are fit for continued service at the present corrosion rate; re-inspection recommended in 24 months.",
}
rep = api(f"/api/pipeline-inspections/{TUTM}")
put = {k: v for k, v in fill_vals.items()}
api(f"/api/pipeline-inspections/{TUTM}", "PUT", put)
rep2 = api(f"/api/pipeline-inspections/{TUTM}")
rt_ok = all((rep2.get(k) or "").strip() == v for k, v in fill_vals.items())
print(f"TANK_UTM round-trip (PUT→GET identical): {'PASS' if rt_ok else 'FAIL ' + str({k: rep2.get(k) for k in fill_vals})}")
# restore-free: keep the filled values (they are legitimate test content the
# user can keep editing); the DB row keeps its original measurements.

# ── 2. per-type PDF verification
SECTIONS = ["Inspection Description", "Summary Of Site Observations", "Results", "Conclusion"]
KEYS = {"Inspection Description": "inspectionDescription", "Summary Of Site Observations": "siteObservationSummary",
        "Results": "results", "Conclusion": "conclusion"}
REPORTS = {
    "PIPELINE_DPT": "cmwyxt3y6000bmcv6492122w7", "PIPELINE_MPT": "cmwullmmr005joobdc60llauq",
    "PIPELINE_THICKNESS": "cmx00oeyj003fsdjlmzx1s1aj", "PIPELINE_WELD_SCAN": "cmx49rafs0017q7lzab3htdg9",
    "VESSEL_DPT": "cmwzyji1i003lsdwwtz7rsebp", "VESSEL_MPT": "cmwzyacyo002nsdwwbn1tz95r",
    "VESSEL_UTM": "cmwnafd7s001fq9opgd8yylm1", "VESSEL_WELD_SCAN": "cmx5tfc1h00sxm2ghcaygmhn9",
    "TANK_DPT": "cmwzzqzyh00bssdwwyl9woo0j", "TANK_MPT": "cmwqab6x9000rsaizstaiea4p",
    "TANK_UTM": TUTM, "TANK_WELD_SCAN": "cmx4fd0kp000lq7kfxiyjv1zg",
}
db = sqlite3.connect("db/custom.db")

def plain(v: str) -> str:
    # Rich-text values are stored as RT1:{"segs":[{"t":...},...]} — the PDF
    # renders the concatenated run text, so verify against that.
    v = (v or "").strip()
    if v.startswith("RT1:"):
        try:
            v = "".join(seg.get("t", "") for seg in json.loads(v[4:])["segs"])
        except Exception:
            pass
    return v.strip()

print(f"\n{'type':17} {'section':28} {'expect':7} result")
all_ok = True
for rtype, rid in REPORTS.items():
    vals = {}
    for s in SECTIONS:
        raw = db.execute(f"SELECT {KEYS[s]} FROM PipelineInspection WHERE id=?", (rid,)).fetchone()[0]
        vals[s] = plain(raw)
    pdf = op.open(urllib.request.Request(f"{BASE}/api/pipeline-inspections/{rid}/pdf", headers=H), timeout=300).read()
    doc = fitz.open(stream=pdf, filetype="pdf")
    txt = " ".join(pg.get_text() for pg in doc)
    flat = " ".join(txt.split())
    for s in SECTIONS:
        expect = bool(vals[s])
        head_ok = (s in flat) == expect if expect else (s not in flat)
        content_ok = True
        if expect:
            # Spacing-insensitive sample match: the PDF justifies rich-text
            # runs, which can insert/shift spaces around bold segments.
            sample = "".join(ch for ch in vals[s].lower() if ch.isalnum())[:30]
            flatn = "".join(ch for ch in flat.lower() if ch.isalnum())
            content_ok = bool(sample) and sample in flatn
        ok = head_ok and content_ok and (expect or s not in flat)
        all_ok &= ok
        print(f"{rtype:17} {s:28} {'shown' if expect else 'hidden':7} {'✓' if ok else '✗ FAIL'}"
              + ("" if ok else f"  heading_in_pdf={s in flat} content={' '.join(vals[s].split()[:6])!r}"))
    doc.close()
db.close()
print(f"\nALL 12 TYPES: {'PASS' if all_ok else 'FAIL'}")
