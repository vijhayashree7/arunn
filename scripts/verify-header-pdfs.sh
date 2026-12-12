#!/usr/bin/env bash
# Download one PDF per report type×category through the REAL API endpoint
# (admin session) into /tmp/pdftest/ — same path the user's browser uses.
set -u
cd /home/z/my-project
OUT=/tmp/pdftest
rm -rf "$OUT" && mkdir -p "$OUT"

# admin cookie (login writes the session cookie into the jar)
curl -s -c /tmp/cj.txt -X POST http://localhost:3000/api/auth \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@inspections.demo","password":"admin123"}' -o /dev/null

# id() helper: resolve a report id by (reportNumber, reportType)
vutm_id=$(python3 - <<'PY'
import sqlite3
con = sqlite3.connect('db/custom.db')
# the VESSEL_UTM draft that has photos + certificates linked
row = con.execute("""
  SELECT r.id FROM PipelineInspection r
  WHERE r.reportType='VESSEL_UTM' AND r.status='Draft'
    AND (SELECT COUNT(*) FROM ReportPhoto p WHERE p.pipelineInspectionId=r.id) > 0
    AND (SELECT COUNT(*) FROM InspectionCertificate c WHERE c.pipelineInspectionId=r.id) > 0
  LIMIT 1""").fetchone()
print(row[0])
con.close()
PY
)

declare -A REPORTS=(
  [PIPELINE_THICKNESS]="RT-RT-001"
  [PIPELINE_DPT]="123"
  [PIPELINE_MPT]="NUM-TEST-PMPT"
  [PIPELINE_WELD_SCAN]="NUM-TEST-PWS"
  [VESSEL_DPT]="1456"
  [VESSEL_MPT]="NUM-TEST-VMPT"
  [VESSEL_UTM]="$vutm_id"
  [VESSEL_WELD_SCAN]="NUM-TEST-VWS"
  [TANK_DPT]="NUM-TEST-TDPT"
  [TANK_MPT]="5423"
  [TANK_UTM]="TK-RT-001"
  [TANK_WELD_SCAN]="NUM-TEST-TWS"
)

for type in PIPELINE_THICKNESS PIPELINE_DPT PIPELINE_MPT PIPELINE_WELD_SCAN \
            VESSEL_DPT VESSEL_MPT VESSEL_UTM VESSEL_WELD_SCAN \
            TANK_DPT TANK_MPT TANK_UTM TANK_WELD_SCAN; do
  num="${REPORTS[$type]}"
  id=$(python3 - "$num" "$type" <<'PY'
import sqlite3, sys
con = sqlite3.connect('db/custom.db')
row = con.execute("SELECT id FROM PipelineInspection WHERE reportNumber=? AND reportType=? LIMIT 1", (sys.argv[1], sys.argv[2])).fetchone()
print(row[0] if row else "")
con.close()
PY
)
  code=$(curl -s -b /tmp/cj.txt -o "$OUT/$type.pdf" -w "%{http_code}" \
    "http://localhost:3000/api/pipeline-inspections/$id/pdf")
  size=$(stat -c %s "$OUT/$type.pdf" 2>/dev/null || echo 0)
  echo "$type ($num): HTTP $code, $size bytes"
done
echo "── all downloads done ──"
