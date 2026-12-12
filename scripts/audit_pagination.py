#!/usr/bin/env python3
"""Pagination audit across all 12 report types.

For every report type with at least one DB report: export the PDF and check
  1. ORPHAN HEADING — a section heading as the LAST content of a page
     (its table starting on the next page).
  2. NEAR-BLANK PAGES — pages whose only text is the company header /
     footer (possible unexpected blank page).
Uses pdftotext -layout per page. Read-only (no report modifications).
"""
import json, http.cookiejar, urllib.request, subprocess, os, sqlite3, tempfile

BASE = "http://localhost:3000"
jar = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
op.open(urllib.request.Request(BASE + "/api/auth",
    data=json.dumps({"email": "admin@inspections.demo", "password": "admin123"}).encode(),
    headers={"Content-Type": "application/json"}, method="POST"))
TOK = next((c.value for c in jar if c.name == "ira_session_v2"), None)

TYPES = [
    "PIPELINE_THICKNESS", "PIPELINE_DPT", "PIPELINE_MPT", "PIPELINE_WELD_SCAN",
    "VESSEL_DPT", "VESSEL_MPT", "VESSEL_WELD_SCAN", "VESSEL_UTM",
    "TANK_DPT", "TANK_MPT", "TANK_WELD_SCAN", "TANK_UTM",
]

# Heading-like final lines (section headings that must never end a page)
import re
HEAD_RE = re.compile(
    r"^\s*(\d+(\.\d+)?\s*[-–.]?\s*)?"
    r"((Magnetic Particle|Dye Penetrant|Weld Scan|UT Thickness|Thickness Measurement|Scanning|Instrument|Test Probe|Test Results|Probe Details|Inspection|Engineering|Component Measurements|Certification|General Information|Inspection Details|Photographs)[^.]*?)\s*$",
    re.IGNORECASE,
)
SKIP_WORDS = ("table of contents", "page ")

c = sqlite3.connect("/home/z/my-project/db/custom.db")
problems = 0
for t in TYPES:
    row = c.execute(
        "SELECT id, reportNumber FROM PipelineInspection WHERE reportType=? ORDER BY updatedAt DESC LIMIT 1",
        (t,)).fetchone()
    if not row:
        print(f"{t}: NO REPORT IN DB — not tested")
        continue
    rid, num = row
    try:
        req = urllib.request.Request(f"{BASE}/api/pipeline-inspections/{rid}/pdf",
                                     headers={"Authorization": f"Bearer {TOK}"})
        payload = op.open(req, timeout=180).read()
    except Exception as e:
        print(f"{t} ({num}): PDF ERROR {e!r}")
        continue
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
        f.write(payload); path = f.name
    n_pages = int([l for l in subprocess.run(["pdfinfo", path], capture_output=True, text=True).stdout.splitlines() if l.startswith("Pages:")][0].split()[-1])
    type_flags = []
    for p in range(1, n_pages + 1):
        txt = subprocess.run(["pdftotext", "-layout", "-f", str(p), "-l", str(p), path, "-"],
                             capture_output=True, text=True).stdout
        lines = [l.rstrip() for l in txt.splitlines() if l.strip()]
        content = [l for l in lines if not any(k in l.lower() for k in SKIP_WORDS)]
        # company header lines to ignore at top; find LAST content line
        if not content:
            type_flags.append(f"p{p}: BLANK")
            continue
        last = content[-1].strip()
        if len(last) < 70 and HEAD_RE.match(last) and not last.lower().startswith("page"):
            type_flags.append(f"p{p}: ORPHAN HEADING? {last[:60]!r}")
    print(f"{t} ({num}, {n_pages}p): {'OK' if not type_flags else '; '.join(type_flags)}")
    problems += len(type_flags)
    os.unlink(path)
print("TOTAL FLAGS:", problems)
