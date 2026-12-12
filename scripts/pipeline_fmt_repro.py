#!/usr/bin/env python3
"""Round 4 reproduction: create the four Pipeline report types (DPT, MPT,
Weld Scan, UT thickness) with rich descriptive sections, download the PDFs
and render every page for visual inspection (black bar, fonts, titles,
figures)."""
import json, os, random, http.cookiejar, urllib.request, urllib.error

BASE = "http://localhost:3000"
OUT = "download/preview/pipeline"
os.makedirs(OUT, exist_ok=True)

RT1 = "RT1:" + json.dumps({"segs": [
    {"t": "Visual examination of the weld seam was carried out after grinding. "},
    {"t": "The surface was cleaned with a wire brush and solvent. ", "b": True},
    {"t": "\n"},
    {"t": "No surface defects were observed during the inspection. ", "h": "#FEF08A"},
    {"t": "Additional pass completed on the second section.", "c": "#2563EB"},
]})

PLAIN = ("The pipeline section 4-inch CS was inspected under process conditions. "
         "Surface preparation included degreasing and wire brushing before testing.\n\n"
         "All joints within the scope were examined and the findings are recorded "
         "in the inspection details section of this report.")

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
cid = next(c["id"] for c in b["items"] if "Tamilnadu" in c["name"])
st, b = admin.req("/api/plants")
plants = b.get("items") or b
pid = next(p["id"] for p in plants if p.get("clientId") == cid)

sfx = random.randint(1000, 9999)
def base_body(rt, num, desc):
    return {"reportType": rt, "clientId": cid, "plantId": pid,
            "reportNumber": num, "inspectionDate": "2026-11-28",
            "inspectionArea": "Unit 100", "pipelineDescription": "Formatting verification line",
            "pipelineIdentificationNumber": "LN-ID-FMT-1", "materialOfConstruction": "Carbon Steel",
            "applicableStandard": "ASME Sec-V Art.7", "standardEdition": "2023",
            "results": "No relevant indications found on the examined sections.",
            "conclusion": "Accept. The examined section is fit for continued service.",
            "inspectionDescription": desc,
            "siteObservationSummary": PLAIN}

# rich description for DPT (highlights), plain for others
created = {}
for rt, tag, desc in [
    ("PIPELINE_DPT", f"ATL-DPT-2026-D{sfx}7", RT1),
    ("PIPELINE_MPT", f"ATL-MPT-2026-M{sfx}5", PLAIN),
    ("PIPELINE_WELD_SCAN", f"ATL-WS-2026-W{sfx}1", PLAIN),
    ("PIPELINE_THICKNESS", f"ATL/PRE/2026/S{sfx}01", PLAIN),
]:
    st, b = admin.req("/api/pipeline-inspections", "POST", base_body(rt, tag, desc))
    assert st in (200, 201), (rt, st, b)
    created[rt] = b["id"]
    print(rt, "->", tag)

for rt, rid in created.items():
    short = {"PIPELINE_DPT": "dpt", "PIPELINE_MPT": "mpt", "PIPELINE_WELD_SCAN": "ws", "PIPELINE_THICKNESS": "ut"}[rt]
    tok = next((c.value for c in admin.jar if c.name == "ira_session_v2"), None)
    r = urllib.request.Request(f"{BASE}/api/pipeline-inspections/{rid}/pdf",
                               headers={"Authorization": f"Bearer {tok}"})
    payload = admin.op.open(r, timeout=300).read()
    assert payload[:4] == b"%PDF"
    open(f"{OUT}/{short}.pdf", "wb").write(payload)
    print(short, os.path.getsize(f"{OUT}/{short}.pdf"), "bytes")

print("OK")
