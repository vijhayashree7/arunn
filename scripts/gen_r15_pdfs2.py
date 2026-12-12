#!/usr/bin/env python3
"""Round 15 — regenerate verification PDFs (Draft MPT) + empty-times DPT test."""
import sqlite3, http.cookiejar, urllib.request, json, os

jar = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
op.open(urllib.request.Request('http://localhost:3000/api/auth', data=json.dumps({'email': 'admin@inspections.demo', 'password': 'admin123'}).encode(), headers={'Content-Type': 'application/json'}, method='POST'))
tok = next(c.value for c in jar if c.name == 'ira_session_v2')
db = sqlite3.connect('db/custom.db')


def fetch(url, out):
    pdf = op.open(urllib.request.Request(url, headers={'Authorization': f'Bearer {tok}'}), timeout=300).read()
    open(out, 'wb').write(pdf)
    return os.path.getsize(out)


# Draft MPT
rid, = db.execute("SELECT id FROM MetroInspection WHERE reportNumber='ATL/MTR-MPT/2026/101'").fetchone()
print('mmpt-draft:', fetch(f'http://localhost:3000/api/metro-inspections/{rid}/pdf', 'download/preview/r15/mmpt.pdf'))

# Temp DPT with EMPTY penetrant/developing times (auto-population check)
cols = [r[1] for r in db.execute('PRAGMA table_info(MetroInspection)')]
db.execute("DELETE FROM MetroPhoto WHERE metroInspectionId IN (SELECT id FROM MetroInspection WHERE reportNumber='TMP-DPT-TIME')")
db.execute("DELETE FROM MetroInspection WHERE reportNumber='TMP-DPT-TIME'")
src = db.execute("SELECT * FROM MetroInspection WHERE reportNumber='ATL/MTR-DPT/2026/001'").fetchone()
data = dict(zip(cols, src))
st = json.loads(data['formState'])
st['penetrantTime'] = ""
st['developingTime'] = ""
data.update({'id': 'tmp-dpt-time-1', 'reportNumber': 'TMP-DPT-TIME', 'status': 'Draft', 'pdfPath': None, 'formState': json.dumps(st)})
ks = list(data.keys())
db.execute(f"INSERT INTO MetroInspection ({','.join(ks)}) VALUES ({','.join('?' * len(ks))})", [data[k] for k in ks])
db.commit()
rid, = db.execute("SELECT id FROM MetroInspection WHERE reportNumber='TMP-DPT-TIME'").fetchone()
print('mdpt-empty:', fetch(f'http://localhost:3000/api/metro-inspections/{rid}/pdf', 'download/preview/r15/mdpt-empty.pdf'))
db.execute("DELETE FROM MetroPhoto WHERE metroInspectionId IN (SELECT id FROM MetroInspection WHERE reportNumber='TMP-DPT-TIME')")
db.execute("DELETE FROM MetroInspection WHERE reportNumber='TMP-DPT-TIME'")
db.commit()
print('temp row deleted')

# Regenerate all pipeline WS reports (gallery numbering + primary Figure 1)
for table, rt, tag in [('PipelineInspection', 'PIPELINE_WELD_SCAN', 'pws'),
                       ('PipelineInspection', 'VESSEL_WELD_SCAN', 'vws'),
                       ('PipelineInspection', 'TANK_WELD_SCAN', 'tws')]:
    rid, num = db.execute(f"SELECT id, reportNumber FROM {table} WHERE reportType=? ORDER BY (SELECT COUNT(*) FROM ReportPhoto WHERE pipelineInspectionId={table}.id) DESC LIMIT 1", (rt,)).fetchone()
    print(f'{tag}:', fetch(f'http://localhost:3000/api/pipeline-inspections/{rid}/pdf', f'download/preview/r15/{tag}.pdf'))
