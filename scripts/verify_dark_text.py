#!/usr/bin/env python3
"""Verify darker content text in exported PDFs (pdfkit emits `scn` ops)."""
import json, http.cookiejar, urllib.request, subprocess, re, zlib, tempfile, sqlite3

BASE = "http://localhost:3000"
jar = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
op.open(urllib.request.Request(BASE + "/api/auth",
    data=json.dumps({"email": "admin@inspections.demo", "password": "admin123"}).encode(),
    headers={"Content-Type": "application/json"}, method="POST"))
TOK = next((c.value for c in jar if c.name == "ira_session_v2"), None)

c = sqlite3.connect("/home/z/my-project/db/custom.db")
TARGETS = [("TANK_MPT", "2637"), ("PIPELINE_THICKNESS", "67")]
HAYSTACK = ""
for rtype, num in TARGETS:
    rid = c.execute("SELECT id FROM PipelineInspection WHERE reportType=? AND reportNumber=?",
                    (rtype, num)).fetchone()[0]
    pdf = op.open(urllib.request.Request(
        f"{BASE}/api/pipeline-inspections/{rid}/pdf",
        headers={"Authorization": f"Bearer {TOK}"}), timeout=180).read()
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
        f.write(pdf); path = f.name
    raw = open(path, "rb").read()
    for m in re.finditer(rb"stream\r?\n(.*?)endstream", raw, re.DOTALL):
        try:
            HAYSTACK += zlib.decompress(m.group(1)).decode("latin-1")
        except Exception:
            pass

def count(pat):
    return len(re.findall(pat, HAYSTACK))

checks = [
    ("#2b2b2b NEW content colour", r"0\.16862\d* 0\.16862\d* 0\.16862\d* scn"),
    ("#333 leftover (0.2 0.2 0.2)", r"0\.2 0\.2 0\.2 scn"),
    ("#374151 leftover (TOC entries)", r"0\.21568\d* 0\.21568\d* 0\.21568\d* scn"),
    ("#444 leftover (signature)", r"0\.26666\d* 0\.26666\d* 0\.26666\d* scn"),
    ("#6b7280 leftover (empty note)", r"0\.41960\d* 0\.44705\d* 0\.50196\d* scn"),
    ("#1f2937 headings/headers kept", r"0\.12156\d* 0\.16078\d* 0\.21568\d* scn"),
    ("#000 body kept", r"0 0 0 scn"),
    ("red status kept (#a00)", r"0\.6666\d* 0 0 scn"),
]
for label, pat in checks:
    print(f"{label}: {count(pat)}")
