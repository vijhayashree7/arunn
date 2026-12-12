#!/usr/bin/env python3
"""Numeric verification of the Round-14 DPT fixes + MPT regression check."""
import http.cookiejar, urllib.request, json, sqlite3, fitz

jar = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
op.open(urllib.request.Request('http://localhost:3000/api/auth', data=json.dumps({'email': 'admin@inspections.demo', 'password': 'admin123'}).encode(), headers={'Content-Type': 'application/json'}, method='POST'))
tok = next(c.value for c in jar if c.name == 'ira_session_v2')
db = sqlite3.connect('db/custom.db')


def fetch(num, rtype):
    rid, = db.execute('SELECT id FROM MetroInspection WHERE reportNumber=? AND reportType=?', (num, rtype)).fetchone()
    return op.open(urllib.request.Request(f'http://localhost:3000/api/metro-inspections/{rid}/pdf', headers={'Authorization': f'Bearer {tok}'}), timeout=300).read()


MARGIN = 30
RIGHT_EDGE = 595.28 - MARGIN  # 565.28


def approvals_pages(pdf):
    d = fitz.open(stream=pdf, filetype='pdf')
    pages = []
    for i, p in enumerate(d):
        t = p.get_text()
        if 'Inspected & Reviewed By' in t and 'Approvals' in t:
            pages.append(i + 1)
    n = len(d)
    d.close()
    return pages, n


def sc_bounds(pdf):
    """Max right-x of vector drawings on page 1 (SC grid right edge)."""
    d = fitz.open(stream=pdf, filetype='pdf')
    p = d[0]
    maxx = 0
    for dr in p.get_drawings():
        r = dr['rect']
        maxx = max(maxx, r.x1)
    d.close()
    return maxx


for num in ['ATL/MTR-DPT/2026/001', '002', 'ATL/MTR-DPT/2026/102', 'ATL/MTR-DPT/2026/RC1']:
    pdf = fetch(num, 'METRO_DPT')
    pages, total = approvals_pages(pdf)
    mx = sc_bounds(pdf)
    ok_appr = pages == [1]
    ok_edge = abs(mx - RIGHT_EDGE) < 1.0
    print(f'DPT {num!r}: pages={total} approvals on={pages} (want [1]) sc_right_edge={mx:.2f} (want {RIGHT_EDGE:.2f}) -> approvals {"OK" if ok_appr else "FAIL"}, edge {"OK" if ok_edge else "FAIL"}')

# MPT regression: approvals must NOT be on page 1 (old flow: after conclusion)
pdf = fetch('ATL/MTR-MPT/2026/001', 'METRO_MPT')
pages, total = approvals_pages(pdf)
print(f'MPT 001: pages={total} approvals on={pages} (old flow preserved, not forced to 1) -> {"OK" if 1 not in pages else "CHECK"}')

# WPQT / UT regression: unchanged flows
for num, rt in [('ATL/MTR-UT/2026/001', 'METRO_UT'), ('ATL/MTR-WPQT/2026/001', 'METRO_WPQT')]:
    try:
        pdf = fetch(num, rt)
        pages, total = approvals_pages(pdf)
        print(f'{rt} 001: pages={total} approvals on={pages}')
    except Exception as e:
        print(rt, 'fetch failed:', e)

# Cleanup stress row
db.execute("DELETE FROM MetroPhoto WHERE metroInspectionId IN (SELECT id FROM MetroInspection WHERE reportNumber='TMP-DPT-STRESS')")
db.execute("DELETE FROM MetroInspection WHERE reportNumber='TMP-DPT-STRESS'")
db.commit()
print('stress row deleted; remaining:', db.execute("SELECT COUNT(*) FROM MetroInspection WHERE reportNumber='TMP-DPT-STRESS'").fetchone()[0])
