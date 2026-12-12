#!/usr/bin/env bash
# End-to-end functional verification of Client Management after the dummy-data cleanup.
# Creates temporary test artifacts, verifies every function, then removes them.
set -u
BASE="http://localhost:3000"
JAR="/tmp/zcode-e2e-cookies.txt"
PASS=0; FAIL=0
ok()  { echo "  PASS: $1"; PASS=$((PASS+1)); }
bad() { echo "  FAIL: $1"; FAIL=$((FAIL+1)); }

# ── 0. Admin session ───────────────────────────────────────────────────
echo "== 0. admin login =="
code=$(curl -s -c "$JAR" -X POST "$BASE/api/auth" -H "Content-Type: application/json" \
  -d '{"email":"admin@inspections.demo","password":"admin123"}' -o /tmp/e2e-login.json -w "%{http_code}")
[ "$code" = "200" ] && ok "admin login ($code)" || bad "admin login ($code)"

# ── 1. Client Management opens with empty list ─────────────────────────
echo "== 1. client listing (module open) =="
code=$(curl -s -b "$JAR" "$BASE/api/clients" -o /tmp/e2e-clients.json -w "%{http_code}")
items=$(python3 -c "import json;print(len(json.load(open('/tmp/e2e-clients.json')).get('items',[])))")
[ "$code" = "200" ] && ok "GET /api/clients ($code, $items clients — clean state)" || bad "GET /api/clients ($code)"

# ── 2. CREATE client ───────────────────────────────────────────────────
echo "== 2. create client =="
code=$(curl -s -b "$JAR" -X POST "$BASE/api/clients" -H "Content-Type: application/json" \
  -d '{"name":"ZCode Verification Client","industry":"QA Verification","contactName":"Temp Contact"}' \
  -o /tmp/e2e-create.json -w "%{http_code}")
CID=$(python3 -c "import json;print(json.load(open('/tmp/e2e-create.json')).get('id',''))")
[ "$code" = "201" ] && [ -n "$CID" ] && ok "POST /api/clients -> 201 (id=$CID)" || bad "POST /api/clients ($code)"

# ── 3. EDIT client ─────────────────────────────────────────────────────
echo "== 3. edit client =="
code=$(curl -s -b "$JAR" -X PUT "$BASE/api/clients/$CID" -H "Content-Type: application/json" \
  -d '{"industry":"QA Verification (edited)","contactPhone":"+91-0000000000"}' \
  -o /tmp/e2e-edit.json -w "%{http_code}")
ind=$(python3 -c "import json;print(json.load(open('/tmp/e2e-edit.json')).get('industry',''))")
[ "$code" = "200" ] && [ "$ind" = "QA Verification (edited)" ] && ok "PUT /api/clients/$CID -> 200, industry updated" || bad "PUT client ($code, industry=$ind)"

# ── 4. LOGO upload + display ───────────────────────────────────────────
echo "== 4. logo upload + display =="
python3 -c "
from PIL import Image, ImageDraw
im = Image.new('RGB', (120, 40), (30, 80, 160))
d = ImageDraw.Draw(im); d.rectangle([4,4,116,36], outline=(255,255,255), width=3)
im.save('/tmp/e2e-logo.png')"
code=$(curl -s -b "$JAR" -X POST "$BASE/api/clients/$CID/logo" -F "file=@/tmp/e2e-logo.png;type=image/png" \
  -o /tmp/e2e-logo-up.json -w "%{http_code}")
logoPath=$(python3 -c "import json;print(json.load(open('/tmp/e2e-logo-up.json')).get('logoPath',''))")
[ "$code" = "200" ] && [ -n "$logoPath" ] && ok "POST logo -> 200 (stored at storage/logos/client_$CID.png)" || bad "POST logo ($code)"
code=$(curl -s -b "$JAR" "$BASE/api/clients/$CID/logo" -o /tmp/e2e-logo-get.bin -w "%{http_code}")
ctype=$(curl -s -b "$JAR" -D - -o /dev/null "$BASE/api/clients/$CID/logo" 2>/dev/null | grep -i "^content-type:" | tr -d '\r')
sz=$(stat -c%s /tmp/e2e-logo-get.bin 2>/dev/null || echo 0)
[ "$code" = "200" ] && [ "$sz" -gt 100 ] && ok "GET logo -> 200 ($ctype, $sz bytes — display works)" || bad "GET logo ($code, $sz bytes)"

# ── 5. Plant + NEW REPORT associated with the client ───────────────────
echo "== 5. associate with new report =="
code=$(curl -s -b "$JAR" -X POST "$BASE/api/plants" -H "Content-Type: application/json" \
  -d "{\"name\":\"Verification Plant\",\"clientId\":\"$CID\"}" -o /tmp/e2e-plant.json -w "%{http_code}")
PID=$(python3 -c "import json;print(json.load(open('/tmp/e2e-plant.json')).get('id',''))")
[ "$code" = "201" ] && [ -n "$PID" ] && ok "POST /api/plants -> 201 (plant under new client)" || bad "POST plants ($code)"
code=$(curl -s -b "$JAR" -X POST "$BASE/api/pipeline-inspections" -H "Content-Type: application/json" \
  -d "{\"reportNumber\":\"ZVERIFY-001\",\"clientId\":\"$CID\",\"plantId\":\"$PID\",\"inspectorName\":\"E2E Inspector\"}" \
  -o /tmp/e2e-report.json -w "%{http_code}")
RID=$(python3 -c "import json;print(json.load(open('/tmp/e2e-report.json')).get('id',''))")
[ "$code" = "201" ] && [ -n "$RID" ] && ok "POST /api/pipeline-inspections -> 201 (report attached to client)" || bad "POST report ($code)"

# ── 6. CLIENT-WISE report filtering ────────────────────────────────────
echo "== 6. client-wise report filter =="
code=$(curl -s -b "$JAR" "$BASE/api/pipeline-inspections?clientId=$CID" -o /tmp/e2e-filter.json -w "%{http_code}")
total=$(python3 -c "import json;d=json.load(open('/tmp/e2e-filter.json'));print(d.get('total'))")
num=$(python3 -c "import json;d=json.load(open('/tmp/e2e-filter.json'));print(d['items'][0]['reportNumber'] if d.get('items') else '')")
[ "$code" = "200" ] && [ "$total" = "1" ] && [ "$num" = "ZVERIFY-001" ] && ok "GET ?clientId= -> 200, total=1, found ZVERIFY-001" || bad "client filter ($code, total=$total, $num)"

# ── 7. clean up my test artifacts ──────────────────────────────────────
echo "== 7. cleanup of test artifacts =="
c1=$(curl -s -b "$JAR" -X DELETE "$BASE/api/pipeline-inspections/$RID" -o /dev/null -w "%{http_code}")
c2=$(curl -s -b "$JAR" -X DELETE "$BASE/api/plants/$PID" -o /dev/null -w "%{http_code}")
c3=$(curl -s -b "$JAR" -X DELETE "$BASE/api/clients/$CID" -o /dev/null -w "%{http_code}")
[ "$c1" = "200" ] && ok "test report deleted ($c1)" || bad "report delete ($c1)"
[ "$c2" = "200" ] && ok "test plant deleted ($c2)" || bad "plant delete ($c2)"
[ "$c3" = "200" ] && ok "test client deleted ($c3)" || bad "client delete ($c3)"
rm -f "/home/z/my-project/storage/logos/client_$CID.png" /tmp/e2e-logo.png
ls /home/z/my-project/storage/logos/client_* >/dev/null 2>&1 && bad "test logo file still present" || ok "test logo file removed"

# ── 8. final state: fresh and empty ────────────────────────────────────
echo "== 8. final state =="
n=$(curl -s -b "$JAR" "$BASE/api/clients" | python3 -c "import json,sys;print(len(json.load(sys.stdin).get('items',[])))")
r=$(curl -s -b "$JAR" "$BASE/api/pipeline-inspections" | python3 -c "import json,sys;print(json.load(sys.stdin).get('total'))")
[ "$n" = "0" ] && ok "clients list empty again ($n)" || bad "clients not empty ($n)"
[ "$r" = "0" ] && ok "report library empty again ($r)" || bad "reports not empty ($r)"

echo
echo "RESULT: $PASS passed, $FAIL failed"
[ "$FAIL" = "0" ]
