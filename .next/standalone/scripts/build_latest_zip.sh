#!/bin/bash
# Build ArunTech_Complete_Application_Latest.zip — the complete project as it
# exists right now, excluding only: dependencies/build caches (.git, node_modules,
# .next), secrets (.env*), sandbox tooling (skills, .zscripts, tool-results),
# this conversation's output folder (download), the stale previous-export copy
# (ArunTech_Complete_Application_Latest/), logs and generated render outputs.
set -euo pipefail
cd /home/z/my-project

OUT="download/ArunTech_Complete_Application_Latest.zip"

echo "── 1. Regenerate the file inventory of everything that will be zipped ──"
{
  echo "# ArunTech Complete Application — file inventory (generated $(date '+%Y-%m-%d %H:%M'))"
  echo "# This list matches the contents of ArunTech_Complete_Application_Latest.zip."
  echo "# Excluded from the export: .git, node_modules, .next, .env secrets,"
  echo "#   download/, ArunTech_Complete_Application_Latest/ (stale copy),"
  echo "#   skills/, .zscripts/, tool-results/, dev.log, tsconfig.tsbuildinfo,"
  echo "#   scripts/out/, scripts/tmp/ (generated render outputs)."
  echo ""
  find . -type f \
    ! -path "./.git/*" ! -path "./node_modules/*" ! -path "./.next/*" \
    ! -path "./download/*" ! -path "./ArunTech_Complete_Application_Latest/*" \
    ! -path "./skills/*" ! -path "./.zscripts/*" ! -path "./tool-results/*" \
    ! -path "./scripts/out/*" ! -path "./scripts/tmp/*" \
    ! -name ".env" ! -name ".env.backup-pre-antigravity" \
    ! -name "dev.log" ! -name "server.log" ! -name "tsconfig.tsbuildinfo" \
    | sed 's|^\./||' | sort | while read -r f; do printf "%10s  %s\n" "$(du -h "$f" | cut -f1)" "$f"; done
} > FILE_INVENTORY.txt
FILES=$(find . -type f \
  ! -path "./.git/*" ! -path "./node_modules/*" ! -path "./.next/*" \
  ! -path "./download/*" ! -path "./ArunTech_Complete_Application_Latest/*" \
  ! -path "./skills/*" ! -path "./.zscripts/*" ! -path "./tool-results/*" \
  ! -path "./scripts/out/*" ! -path "./scripts/tmp/*" \
  ! -name ".env" ! -name ".env.backup-pre-antigravity" \
  ! -name "dev.log" ! -name "server.log" ! -name "tsconfig.tsbuildinfo" | wc -l)
DIRS=$(find . -type d \
  ! -path "./.git*" ! -path "./node_modules*" ! -path "./.next*" \
  ! -path "./download*" ! -path "./ArunTech_Complete_Application_Latest*" \
  ! -path "./skills*" ! -path "./.zscripts*" ! -path "./tool-results*" \
  ! -path "./scripts/out*" ! -path "./scripts/tmp*" | wc -l)
echo "project files to zip: $FILES  dirs: $DIRS"

echo "── 2. Build the ZIP ──"
rm -f "$OUT"
zip -rq "$OUT" . \
  -x ".git/*" "node_modules/*" ".next/*" \
     "download/*" "ArunTech_Complete_Application_Latest/*" \
     "skills/*" ".zscripts/*" "tool-results/*" \
     "scripts/out/*" "scripts/tmp/*" \
     ".env" ".env.backup-pre-antigravity" \
     "dev.log" "server.log" "tsconfig.tsbuildinfo" \
  -x "*.tsbuildinfo"

echo "── 3. Validate ──"
unzip -tqq "$OUT" > /dev/null && echo "unzip -t: OK (archive integrity verified)"
ZENTRIES=$(unzip -l "$OUT" | tail -1 | awk '{print $2}')
ZFILES=$(zipinfo -1 "$OUT" | grep -vc '/$')
echo "zip entries total: $ZENTRIES  files: $ZFILES (expected $FILES)"
SIZE=$(du -h "$OUT" | cut -f1)
echo "zip size: $SIZE"
if [ "$ZFILES" != "$FILES" ]; then
  echo "!! MISMATCH — missing files:"; comm -23 <(find . -type f \
    ! -path "./.git/*" ! -path "./node_modules/*" ! -path "./.next/*" \
    ! -path "./download/*" ! -path "./ArunTech_Complete_Application_Latest/*" \
    ! -path "./skills/*" ! -path "./.zscripts/*" ! -path "./tool-results/*" \
    ! -path "./scripts/out/*" ! -path "./scripts/tmp/*" \
    ! -name ".env" ! -name ".env.backup-pre-antigravity" \
    ! -name "dev.log" ! -name "server.log" ! -name "tsconfig.tsbuildinfo" \
    | sed 's|^\./||' | sort) <(zipinfo -1 "$OUT" | sort) | head -10
  exit 1
fi
echo "VALIDATION PASSED"
