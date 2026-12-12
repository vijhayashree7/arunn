#!/usr/bin/env python3
"""Round 15 — generate verification PDFs across report categories."""
import sqlite3, http.cookiejar, urllib.request, json, os

jar = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
op.open(urllib.request.Request('http://localhost:3000/api/auth', data=json.dumps({'email': 'admin@inspections.demo', 'password': 'admin123'}).encode(), headers={'Content-Type': 'application/json'}, method='POST'))
tok = next(c.value for c in jar if c.name == 'ira_session_v2')

db = sqlite3.connect('db/custom.db')
os.makedirs('download/preview/r15', exist_ok=True)


def fetch(url, out):
    pdf = op.open(urllib.request.Request(url, headers={'Authorization': f'Bearer {tok}'}), timeout=300).read()
    open(out, 'wb').write(pdf)
    return os.path.getsize(out)


def pick(table, rt, prefer_photos=True):
    rows = db.execute(f"SELECT id, reportNumber FROM {table} WHERE reportType=?", (rt,)).fetchall()
    best = None
    for rid, num in rows:
        n = 0
        if table == 'PipelineInspection':
            n = db.execute("SELECT COUNT(*) FROM ReportPhoto WHERE pipelineInspectionId=?", (rid,)).fetchone()[0] if db.execute("SELECT name FROM sqlite_master WHERE name='ReportPhoto'").fetchone() else 0
        if best is None or n > best[2]:
            best = (rid, num, n)
    return best


jobs = []
for table, rt, tag, api in [
    ('PipelineInspection', 'PIPELINE_WELD_SCAN', 'pws', 'pipeline'),
    ('PipelineInspection', 'VESSEL_WELD_SCAN', 'vws', 'pipeline'),
    ('PipelineInspection', 'TANK_WELD_SCAN', 'tws', 'pipeline'),
    ('PipelineInspection', 'PIPELINE_MPT', 'pmpt', 'pipeline'),
    ('PipelineInspection', 'VESSEL_UTM', 'vutm', 'pipeline'),
    ('MetroInspection', 'METRO_DPT', 'mdpt', 'metro'),
    ('MetroInspection', 'METRO_UT', 'mut', 'metro'),
    ('MetroInspection', 'METRO_MPT', 'mmpt', 'metro'),
    ('MetroInspection', 'METRO_WPQT', 'mwpqt', 'metro'),
]:
    got = pick(table, rt)
    if not got:
        print('skip', rt)
        continue
    rid, num, photos = got
    url = (f'http://localhost:3000/api/pipeline-inspections/{rid}/pdf' if api == 'pipeline'
           else f'http://localhost:3000/api/metro-inspections/{rid}/pdf')
    out = f'download/preview/r15/{tag}.pdf'
    try:
        size = fetch(url, out)
        print(f'{tag}: {num} photos={photos} -> {out} {size}B')
    except Exception as e:
        print(f'{tag}: FAILED {e}')
