#!/bin/bash
# Generate the first-page PDF for EVERY existing pipeline-family report and
# verify the front-page corrections programmatically (metadata line gone,
# Report No. + Date present in the table, Title Case title, sign-off present).
set -u
cd /home/z/my-project
TOKEN="cmvoyxxdn0000sx4ao65tzrsp"   # admin (Priya Admin) session token
OUT=/tmp/render/allpdfs
rm -rf "$OUT" && mkdir -p "$OUT"

# id|reportNumber
REPORTS=(
  "cmwn5rycy0007q9im577b7vpe|1-vessel-utm-a"
  "cmwn70ulv000xq9im65m998xo|1-vessel-utm-b"
  "cmwnafd7s001fq9opgd8yylm1|1-vessel-utm-c"
  "cmwq3v0ou0001sav4jtf9k938|1-vessel-dpt"
  "cmwq3y10k0005sav4crlsrmff|1-vessel-mpt"
  "cmwoixydo0001t3va5xgkjoif|123-pipeline-dpt"
  "cmwq953vm0025sagq9rc74wth|1456-vessel-dpt"
  "cmwojhniv000pt3va5slnbeq9|NUM-TEST-PMPT-pipeline-mpt"
  "cmwojhnl6000tt3vavcrmex4t|NUM-TEST-PWS-pipeline-weldscan"
  "cmwojhnp70019t3vabo33dp6b|NUM-TEST-TDPT-tank-dpt"
  "cmwojhnpw001dt3vah6shcv2d|NUM-TEST-TMPT-tank-mpt"
  "cmwojhnqm001ht3vay34s6wlx|NUM-TEST-TWS-tank-weldscan"
  "cmwojhnmz000xt3vai3bk62l5|NUM-TEST-VDPT-vessel-dpt"
  "cmwojhnno0011t3vaeek94y5h|NUM-TEST-VMPT-vessel-mpt"
  "cmwojhnoc0015t3vav17g1ls7|NUM-TEST-VWS-vessel-weldscan"
  "cmwncywd9001xshv4mvldlnmw|RT-RT-001-pipeline-thickness"
  "cmwnd1whc0025shv4zv4nl3sh|TK-RT-001-tank-utm"
  "cmwnbljmz000hshv49e1jae07|UT-COR-ENN-002-vessel-utm"
  "cmwn6hv2t000dq9imhegs7gnr|UT-TEST-001-vessel-utm"
)

ok=0; fail=0
for entry in "${REPORTS[@]}"; do
  id="${entry%%|*}"; name="${entry##*|}"
  code=$(curl -s -o "$OUT/$name.pdf" -w "%{http_code}" -H "Authorization: Bearer $TOKEN" \
    "http://localhost:3000/api/pipeline-inspections/$id/pdf")
  size=$(stat -c%s "$OUT/$name.pdf" 2>/dev/null || echo 0)
  if [ "$code" = "200" ] && [ "$size" -gt 20000 ]; then
    ok=$((ok+1)); echo "OK   $name  ($size bytes)"
  else
    fail=$((fail+1)); echo "FAIL $name  http=$code size=$size"
  fi
done
echo "── generated: $ok ok, $fail failed ──"

# ── Programmatic front-page checks on every generated PDF ──
python3 - "$OUT" <<'PY'
import subprocess, sys, glob, os, re
out = sys.argv[1]
problems = []
for pdf in sorted(glob.glob(os.path.join(out, "*.pdf"))):
    name = os.path.basename(pdf)[:-4]
    txt = subprocess.run(["pdftotext", "-f", "1", "-l", "1", pdf, "-"],
                         capture_output=True, text=True).stdout
    flat = re.sub(r"\s+", " ", txt)
    # 1. metadata line must be GONE
    if "Report No:" in flat or "Status: Draft" in flat or "Status: Approved" in flat or "Rev:" in flat.split("Sign-Off")[0]:
        problems.append(f"{name}: metadata line still present")
    # 2. Report No. + Date in the table
    if "Report No." not in flat:
        problems.append(f"{name}: 'Report No.' missing from table")
    if "Date" not in flat:
        problems.append(f"{name}: 'Date' missing from table")
    # 3. Title Case title present (no ALL-CAPS title)
    if re.search(r"MEASUREMENT REPORT|TESTING REPORT|SCAN REPORT|INSPECTION REPORT", flat):
        problems.append(f"{name}: ALL-CAPS title still present")
    # 4. company heading + sign-off present
    if "ARUN TECH INDUSTRIAL SERVICES PVT LTD" not in flat:
        problems.append(f"{name}: company heading missing")
    if "Sign-Off" not in flat:
        problems.append(f"{name}: Sign-Off missing")
    if "Inspected By" not in flat or "Second Reviewed By" not in flat or "Approved By" not in flat:
        problems.append(f"{name}: signatory box(es) missing")
if problems:
    print("PROBLEMS:")
    for p in problems: print("  -", p)
else:
    print("ALL PDF FRONT PAGES PASS: no metadata line, Report No.+Date in table, "
          "Title Case titles, company heading + full sign-off present.")
PY
