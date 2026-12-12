#!/usr/bin/env python3
"""PDF audit — baseline: generate+download PDF for every type x 2 roles,
with permission probes. Records status, time, size, validity, pages."""
import json, subprocess, time, urllib.request, urllib.error

BASE = "http://localhost:3000"
ADMIN = "cmvoyxxdn0000sx4ao65tzrsp"           # admin@inspections.demo
EMP2 = "cmwlzixkh001vrfivim9d9fql"            # employee (may not own the pick)
picks = json.load(open("/tmp/pdf-audit-picks.json"))
OUT = "/tmp/pdf-audit"
subprocess.run(["mkdir", "-p", OUT])
rows = []

def get(url, token):
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"} if token else {})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            body = r.read()
            return r.status, dict(r.headers), body, time.time() - t0
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read(), time.time() - t0

def pdfinfo(path):
    try:
        out = subprocess.run(["pdfinfo", path], capture_output=True, text=True).stdout
        pages = [l.split(":")[1].strip() for l in out.splitlines() if l.startswith("Pages")]
        ver = [l.split(":")[1].strip() for l in out.splitlines() if l.startswith("PDF version")]
        ok = bool(pages)
        return ok, pages[0] if pages else "?", ver[0] if ver else "?"
    except Exception:
        return False, "?", "?"

for t, p in picks.items():
    metro = t.startswith("METRO")
    url = f"{BASE}/api/{'metro-inspections' if metro else 'pipeline-inspections'}/{p['id']}/pdf"
    rec = {"type": t, "report": p["reportNumber"], "status": p["status"], "photos": p["photos"]}

    # admin download
    st, hdr, body, dt = get(url, ADMIN)
    rec["admin"] = dict(code=st, s=f"{len(body)/1024:.0f}KB", t=f"{dt:.2f}s",
                        ct=hdr.get("Content-Type", "?"))
    if st == 200:
        f = f"{OUT}/{t}-admin.pdf"
        open(f, "wb").write(body)
        ok, pages, ver = pdfinfo(f)
        rec["admin"].update(ok=ok, pages=pages, ver=ver)
        if not ok:
            rec["admin"]["err"] = open(f, "rb").read()[:200].decode("utf-8", "replace")

    # owning employee download
    emp = p["inspectorId"]
    st, hdr, body, dt = get(url, emp)
    rec["employee"] = dict(code=st, s=f"{len(body)/1024:.0f}KB", t=f"{dt:.2f}s")
    if st == 200:
        f = f"{OUT}/{t}-employee.pdf"
        open(f, "wb").write(body)
        ok, pages, ver = pdfinfo(f)
        rec["employee"].update(ok=ok, pages=pages)

    # other employee → expect 403
    if emp != EMP2:
        st2, _, body2, _ = get(url, EMP2)
        rec["other_emp"] = st2
    # no token → expect 401
    st3, _, _, _ = get(url, None)
    rec["no_auth"] = st3
    rows.append(rec)
    print(f"{t:<22} admin={rec['admin']['code']} {rec['admin'].get('s','-'):>7} {rec['admin'].get('t','-'):>6}"
          f" pages={rec['admin'].get('pages','-'):>3} ok={rec['admin'].get('ok','-')}"
          f" | emp={rec['employee']['code']} {rec['employee'].get('t','-'):>6}"
          f" | other403={rec.get('other_emp','-')} noauth401={rec['no_auth']}")

json.dump(rows, open(f"{OUT}/baseline.json", "w"), indent=1)
print("saved", f"{OUT}/baseline.json")
