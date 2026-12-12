#!/usr/bin/env python3
"""Generate Metro DPT PDFs (real + 40-row stress copy) and render pages."""
import sqlite3, json, http.cookiejar, urllib.request, subprocess, os, shutil, sys

jar = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
op.open(urllib.request.Request('http://localhost:3000/api/auth', data=json.dumps({'email': 'admin@inspections.demo', 'password': 'admin123'}).encode(), headers={'Content-Type': 'application/json'}, method='POST'))
tok = next(c.value for c in jar if c.name == 'ira_session_v2')

db = sqlite3.connect('db/custom.db')
os.makedirs('download/preview/dpt', exist_ok=True)


def fetch_pdf(num, out):
    rid, = db.execute('SELECT id FROM MetroInspection WHERE reportNumber=? AND reportType="METRO_DPT"', (num,)).fetchone()
    pdf = op.open(urllib.request.Request(f'http://localhost:3000/api/metro-inspections/{rid}/pdf', headers={'Authorization': f'Bearer {tok}'}), timeout=300).read()
    open(out, 'wb').write(pdf)
    return out


# 1. Real report
out1 = fetch_pdf('ATL/MTR-DPT/2026/001', 'download/preview/dpt/dpt-001.pdf')

# 2. Stress copy: 40 rows, long descriptions
src = db.execute("SELECT id, formState FROM MetroInspection WHERE reportNumber='ATL/MTR-DPT/2026/001' AND reportType='METRO_DPT'").fetchone()
st = json.loads(src[1])
base = (st.get('rows') or [{}])[0]
rows = []
for i in range(40):
    r = dict(base)
    r.update({'strutId': f'S-{i+1:03d}', 'description': f'Weld seam inspection zone {i+1} near strut bracket assembly' if i % 5 == 0 else f'Zone {i+1}'})
    rows.append(r)
st['rows'] = rows
db.execute("INSERT INTO MetroInspection (id, reportNumber, reportType, formState, client, plant, location, inspectionDate, createdAt, updatedAt) VALUES ('tmp-dpt-stress-1', 'TMP-DPT-STRESS', 'METRO_DPT', ?, client, plant, location, inspectionDate, createdAt, updatedAt) ", (json.dumps(st),)) if False else None
# Copy the source row properly (all columns except id/reportNumber)
cols = [r[1] for r in db.execute('PRAGMA table_info(MetroInspection)')]
db.execute("DELETE FROM MetroPhoto WHERE metroInspectionId IN (SELECT id FROM MetroInspection WHERE reportNumber='TMP-DPT-STRESS')")
db.execute("DELETE FROM MetroInspection WHERE reportNumber='TMP-DPT-STRESS'")
row = db.execute('SELECT * FROM MetroInspection WHERE id=?', (src[0],)).fetchone()
data = dict(zip(cols, row))
data['id'] = 'tmp-dpt-stress-1'
data['reportNumber'] = 'TMP-DPT-STRESS'
data['formState'] = json.dumps(st)
k = list(data.keys())
db.execute(f"INSERT INTO MetroInspection ({','.join(k)}) VALUES ({','.join('?' * len(k))})", [data[kk] for kk in k])
db.commit()
out2 = fetch_pdf('TMP-DPT-STRESS', 'download/preview/dpt/dpt-stress.pdf')
print('generated', out1, out2, os.path.getsize(out1), os.path.getsize(out2))

# Render at 60 dpi
subprocess.run(['rm', '-rf', '/tmp/render'])
os.makedirs('/tmp/render', exist_ok=True)
for tag, path in [('p', out1), ('s', out2)]:
    subprocess.run(['pdftoppm', '-r', '60', '-jpeg', '-jpegopt', 'quality=60', path, f'/tmp/render/{tag}'], check=True)
print(sorted(os.listdir('/tmp/render')))
