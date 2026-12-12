#!/bin/bash
# Build ArunTech_Complete_Application_Latest.zip from the ACTUAL project root
# (/home/z/my-project) with the LIVE database and all uploaded assets.
# Excludes: node_modules, .next build cache, .git history, secrets (.env),
# logs, caches, sandbox-only dirs (skills/.zscripts), prior export copies.
set -euo pipefail
cd /home/z/my-project
NAME="ArunTech_Complete_Application_Latest"
OUT="/home/z/my-project/download/$NAME.zip"

# ── 1) Regenerate the complete file inventory (what WILL be zipped) ──
find . \
  \( -path ./node_modules -o -path ./.next -o -path ./.git -o -path ./.zscripts \
     -o -path ./skills -o -path ./download -o -path ./upload \
     -o -path ./ArunTech_Complete_Application_Latest -o -path ./scripts/out \
     -o -path ./.zcode -o -path ./.cache -o -path ./.local \) -prune \
  -o \( -type f ! -name dev.log ! -name .env ! -name tsconfig.tsbuildinfo ! -name '*.log' -print \) \
  | sed 's|^\./||' | LC_ALL=C sort > FILE_INVENTORY.txt
echo "inventory files: $(wc -l < FILE_INVENTORY.txt)"

# ── 2) Copy useful project docs from prior deliverables into docs/ (optional) ──
for d in PROJECT_COMPONENT_MAP.md REPORT_AND_CLIENT_INVENTORY.md RESTORATION_AUDIT.md; do
  cp "/home/z/my-project/download/$d" "./docs/$d" 2>/dev/null || true
done

# ── 3) Build the ZIP directly from the root (no staging copy needed) ──
rm -f "$OUT"
zip -r -q "$OUT" . \
  -x "./node_modules/*" -x "./.next/*" -x "./.git/*" -x "./.zscripts/*" \
     -x "./skills/*" -x "./download/*" -x "./upload/*" \
     -x "./ArunTech_Complete_Application_Latest/*" \
     -x "./scripts/out/*" -x "./.zcode/*" -x "./.cache/*" -x "./.local/*" \
     -x "dev.log" -x ".env" -x "tsconfig.tsbuildinfo" -x "*.log"

echo "ZIP built:"
ls -lh "$OUT"
unzip -l "$OUT" | tail -1
