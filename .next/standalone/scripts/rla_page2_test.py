#!/usr/bin/env python3
"""E2E test for the RLA page-2 sections (Result / Observation and Summary /
headings + remove/restore) against the running dev server.

1. login (admin)
2. load the kept example report (LIVE-01, Draft)
3. PUT formState: rich-text Result + Observation and Summary (RT1 runs with
   bold/italic/underline/colour/highlight/justify), all sections enabled
4. export PDF → verify headings order + rich text via pdftotext
5. PUT formState with some sections excluded → export → excluded headings
   must be ABSENT, included ones present
6. restore the excluded sections → export → present again (data preserved)
"""
import json, subprocess, urllib.request, urllib.error

BASE = "http://localhost:3000"
jar = []

def call(method, path, data=None, expect_json=True):
    hdrs = {"Authorization": "Bearer " + TOK}
    body = None
    if data is not None:
        body = json.dumps(data).encode(); hdrs["Content-Type"] = "application/json"
    req = urllib.request.Request(BASE + path, data=body, headers=hdrs, method=method)
    res = urllib.request.urlopen(req, timeout=240)
    payload = res.read()
    return json.loads(payload) if expect_json and payload else payload

# 1. login
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor())
import http.cookiejar
cj = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
res = opener.open(urllib.request.Request(BASE + "/api/auth",
    data=json.dumps({"email": "admin@inspections.demo", "password": "admin123"}).encode(),
    headers={"Content-Type": "application/json"}, method="POST"))
res.read()
TOK = next(c.value for c in cj if c.name == "ira_session_v2")
print("1. login OK")

# 2. load LIVE-01
items = call("GET", "/api/rla")["items"]
rid = next(r["id"] for r in items if r["reportNumber"] == "ATL/RLA/2026/LIVE-01")
print(f"2. loaded LIVE-01 ({rid})")

def rt(*segs):
    return "RT1:" + json.dumps({"segs": list(segs)})

RICH_RESULT = rt(
    {"t": "Result Summary: ", "b": True, "j": True},
    {"t": "The remaining wall thickness of the shell courses was compared with the minimum required thickness. ", "j": True},
    {"t": "Localized metal loss", "u": True, "c": "#DC2626", "j": True},
    {"t": " was observed near the supports, and ", "j": True},
    {"t": "no through-wall defects", "i": True, "h": "#FEF08A", "j": True},
    {"t": " were detected during the assessment.", "j": True},
    {"t": "\n", "j": True},
    {"t": "The equipment is RECOMMENDED FOR CONTINUED SERVICE", "b": True, "u": True, "c": "#166534", "j": True},
    {"t": " subject to the next inspection plan.", "j": True},
)
RICH_OBS = rt(
    {"t": "Observations: ", "b": True, "j": True},
    {"t": "External visual inspection showed protective coating in fair condition. UT readings were taken at all marked CML locations.", "j": True},
    {"t": "\n", "j": True},
    {"t": "Summary: ", "b": True, "j": True},
    {"t": "Corrosion rate within acceptable limits; no systematic thinning identified.", "j": True},
)

state = {
    "inspectedBy": {"name": "R. Kumar", "designation": "NDT Level II", "date": "2026-12-04", "signaturePath": None},
    "reviewedBy": {"name": "S. Sheerentaj", "designation": "QA Manager", "date": "2026-12-04", "signaturePath": None},
    "approvedBy": {"name": "A. Arun", "designation": "General Manager", "date": "2026-12-04", "signaturePath": None},
    "result": {"enabled": True, "value": RICH_RESULT},
    "observationSummary": {"enabled": True, "value": RICH_OBS},
    "remanentLifeSummary": {"enabled": True},
    "remanentLifeCalculation": {"enabled": True, "subs": {k: {"enabled": True} for k in [
        "shellLife", "dishEndLife", "nozzleLife", "allowableStress",
        "shellMinThickness", "dishEndMinThickness", "nozzleMinThickness"]}},
}

def export_and_text():
    pdf = call("GET", f"/api/rla/{rid}/pdf", expect_json=False)
    open("/tmp/rla-p2.pdf", "wb").write(pdf)
    pages = subprocess.run(["pdfinfo", "/tmp/rla-p2.pdf"], capture_output=True, text=True).stdout
    npages = int([l for l in pages.splitlines() if l.startswith("Pages:")][0].split()[1])
    txt = subprocess.run(["pdftotext", "/tmp/rla-p2.pdf", "-"], capture_output=True, text=True).stdout
    return npages, txt

# 3. save with everything enabled
call("PUT", f"/api/rla/{rid}", data={"formState": state})
npages, txt = export_and_text()
order = ["Result", "Result Summary:", "Observation and Summary", "Observations:",
         "Remanent Life Summary", "Remanent Life Calculation",
         "Shell Remanent Life Calculation", "Dish End Remanent Life Calculation",
         "Nozzle Remanent Life Calculation", "Allowable Stress Values",
         "Shell Minimum Required Thickness Calculation",
         "Dish End Minimum Required Thickness Calculation",
         "Nozzle Minimum Required Thickness Calculation"]
# Heading order is checked on the BODY pages only (pages 3+): the
# whole-document text interleaves the TOC entries (page 2) with the body
# headings, which would make a flat position comparison meaningless.
body_txt = "\n".join(txt.split("\f")[2:])  # body pages (after cover + TOC)
pos = [body_txt.find(s) for s in order]
ok3 = all(p >= 0 for p in pos) and pos == sorted(pos) and npages >= 2
print(f"3. all-enabled export: {npages} pages, headings order OK: {ok3}")
if not ok3:
    print("   positions:", list(zip(order, pos)))

# 4. exclude Observation and Summary + the whole calculation group
#    (main heading AND all seven subheadings — the subheadings share the
#    "… Remanent Life Calculation" wording, so only an empty group proves
#    the main heading itself is gone)
state["observationSummary"]["enabled"] = False
state["remanentLifeCalculation"]["enabled"] = False
for k in state["remanentLifeCalculation"]["subs"]:
    state["remanentLifeCalculation"]["subs"][k]["enabled"] = False
call("PUT", f"/api/rla/{rid}", data={"formState": state})
npages, txt = export_and_text()
absent_ok = ("Observation and Summary" not in txt) and ("Observations:" not in txt) \
            and ("Remanent Life Calculation" not in txt) \
            and ("Allowable Stress Values" not in txt)
present_ok = ("Result" in txt) and ("Result Summary:" in txt) \
             and ("Remanent Life Summary" in txt)
print(f"4. excluded export: {npages} pages; excluded absent: {absent_ok}; included present: {present_ok}")

# 5. restore everything — the excluded value must come back from saved data
state["observationSummary"]["enabled"] = True
state["remanentLifeCalculation"]["enabled"] = True
state["remanentLifeCalculation"]["subs"]["allowableStress"]["enabled"] = True
call("PUT", f"/api/rla/{rid}", data={"formState": state})
npages, txt = export_and_text()
restored_ok = ("Observation and Summary" in txt) and ("Observations:" in txt) and \
              ("Allowable Stress Values" in txt) and ("Remanent Life Calculation" in txt)
print(f"5. restored export: {npages} pages; restored content intact: {restored_ok}")

# 6. reopen from the API and verify the rich value round-trips
got = call("GET", f"/api/rla/{rid}")
fs = json.loads(got["formState"])
rt_ok = fs["result"]["value"].startswith("RT1:") and '"b":true' in fs["result"]["value"].replace(" ", "")
print(f"6. rich value persisted: {rt_ok}")

passed = ok3 and absent_ok and present_ok and restored_ok and rt_ok
print("\nRLA PAGE-2 TEST " + ("PASSED" if passed else "FAILED"))
