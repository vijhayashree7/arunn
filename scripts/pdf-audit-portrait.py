#!/usr/bin/env python3
"""Portrait standardization audit: download all 16 types x 2 roles, verify
every PDF is valid AND portrait (A4 595.28 x 841.89 pts)."""
import json, subprocess, time, urllib.request, urllib.error, re

BASE = "http://localhost:3000"
ADMIN = "cmvoyxxdn0000sx4ao65tzrsp"
picks = json.load(open("/tmp/pdf-audit-picks.json"))
OUT = "/tmp/pdf-audit-portrait"
subprocess.run(["mkdir", "-p", OUT])
ok_all = [True]

def get(url, token):
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"} if token else {})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.status, dict(r.headers), r.read(), time.time() - t0
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read(), time.time() - t0

def page_size(path):
    out = subprocess.run(["pdfinfo", path], capture_output=True, text=True).stdout
    m = re.search(r"Page size:\s*([\d.]+) x ([\d.]+) pts", out)
    pages = [l.split(":")[1].strip() for l in out.splitlines() if l.startswith("Pages")]
    return (float(m.group(1)), float(m.group(2))) if m else None, pages[0] if pages else "?"

W, H = 595.28, 841.89
for t, p in picks.items():
    metro = t.startswith("METRO")
    url = f"{BASE}/api/{'metro-inspections' if metro else 'pipeline-inspections'}/{p['id']}/pdf"
    rec = {"type": t}
    for role, token in (("admin", ADMIN), ("employee", p["inspectorId"])):
        st, hdr, body, dt = get(url, token)
        ok, size, pages = False, None, "?"
        if st == 200:
            f = f"{OUT}/{t}-{role}.pdf"
            open(f, "wb").write(body)
            size, pages = page_size(f)
            ok = size and abs(size[0] - W) < 1 and abs(size[1] - H) < 1
        rec[role] = f"{st} {'PORTRAIT' if ok else (str(size) if size else 'INVALID')} {pages}p {dt:.2f}s"
        if st != 200 or not ok:
            ok_all[0] = False
    print(f"{t:<22} admin: {rec['admin']:<38} employee: {rec['employee']}")
print(f"\n═══ {'ALL PORTRAIT + VALID' if ok_all[0] else 'FAILURES PRESENT'} ═══")
