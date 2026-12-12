#!/usr/bin/env bash
# Round 32 verification (v2): payloads built with python so the row JSON
# is a proper JSON *string* (the API stores rows as stringified JSON).
set -e
cd /home/z/my-project
C=cmvw1lelc0006q29l6khqrugw; P=cmvw1leld0008q29londobokh; I=cmwn7bt8a0018q9imfm7bnq7b
CK="curl -s -b /tmp/r26-cookies.txt"

mk() { python3 -c "
import json, sys
rows = json.loads(sys.argv[2])
body = {
  'reportNumber': sys.argv[3], 'clientId': '$C', 'plantId': '$P',
  'inspectorId': '$I', 'reportType': sys.argv[4],
}
if len(sys.argv) > 5: body['vesselOrientation'] = sys.argv[5]
if sys.argv[4] == 'TANK_UTM':
    body['tutmPlateRows'] = json.dumps(rows); body['tutmWallLossInReport'] = True
else:
    body['vutmShellRows'] = json.dumps(rows)
open(sys.argv[1], 'w').write(json.dumps(body))
" "$1" "$2" "$3" "$4" ${5:+$5}; }

ROWS_H='[{"moc":"Carbon Steel","componentType":"Shell","componentId":"S-1","nominalThickness":"12","size":"24 in.","schedule":"SCH 40","c12":["10.2","10.1"],"c3":["10.4"],"c6":["10.0"],"c9":["10.3"],"min":"10.0"}]'
ROWS_V='[{"moc":"Carbon Steel","componentType":"Shell","componentId":"V-1","nominalThickness":"14","size":"30 in.","schedule":"SCH 40S","direction":"North","readings":["11.1","11.2"],"min":"11.1"},{"moc":"Carbon Steel","componentType":"Nozzle","componentId":"N-1","nominalThickness":"10","size":"6 in.","schedule":"SCH 40S","direction":"West","readings":["9.5"],"min":"9.5"}]'
ROWS_T='[{"moc":"Carbon Steel","componentType":"Course-1","componentId":"Plate-1","nominalThickness":"16","c12":["14.8"],"c3":["14.9"],"c6":["14.7"],"c9":["15.0"]}]'

mk /tmp/r32-p1.json "$ROWS_H" "R32-VH-2" VESSEL_UTM HORIZONTAL
mk /tmp/r32-p2.json "$ROWS_V" "R32-VV-2" VESSEL_UTM VERTICAL
mk /tmp/r32-p3.json "$ROWS_T" "R32-TK-2" TANK_UTM

ID1=$($CK -X POST http://localhost:3000/api/pipeline-inspections -H "Content-Type: application/json" -d @/tmp/r32-p1.json | python3 -c "import json,sys;print(json.load(sys.stdin)['id'])")
ID2=$($CK -X POST http://localhost:3000/api/pipeline-inspections -H "Content-Type: application/json" -d @/tmp/r32-p2.json | python3 -c "import json,sys;print(json.load(sys.stdin)['id'])")
ID3=$($CK -X POST http://localhost:3000/api/pipeline-inspections -H "Content-Type: application/json" -d @/tmp/r32-p3.json | python3 -c "import json,sys;print(json.load(sys.stdin)['id'])")
echo "$ID1 $ID2 $ID3" > /tmp/r32-ids.txt
echo "VH=$ID1 VV=$ID2 TK=$ID3"

for pair in "VH:$ID1" "VV:$ID2" "TK:$ID3"; do
  n=${pair%%:*}; id=${pair##*:}
  $CK "http://localhost:3000/api/pipeline-inspections/$id/pdf" -o /tmp/r32-$n.pdf -w "$n pdf: %{http_code}\n"
done
echo "═══ stored VH rows (round-trip):"
$CK "http://localhost:3000/api/pipeline-inspections/$ID1" | python3 -c "import json,sys; d=json.load(sys.stdin); print(d.get('vutmShellRows'))"
echo "═══ stored VV rows (legacy direction rows → clock):"
$CK "http://localhost:3000/api/pipeline-inspections/$ID2" | python3 -c "import json,sys; d=json.load(sys.stdin); print(d.get('vutmShellRows'))"
echo "═══ stored TK rows + flag:"
$CK "http://localhost:3000/api/pipeline-inspections/$ID3" | python3 -c "import json,sys; d=json.load(sys.stdin); print(d.get('tutmPlateRows'), d.get('tutmWallLossInReport'))"
