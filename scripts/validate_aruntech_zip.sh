#!/bin/bash
# Validate the ArunTech export ZIP against the actual project directory.
set -euo pipefail

ROOT="/home/z/my-project/Arun-Tech"
OUT="/home/z/my-project/download/ArunTech_Complete_Application_Latest.zip"
TMP="/tmp/aruntech-zip-test"

echo "=== 1. Integrity test (CRC check of every entry) ==="
unzip -t -q "$OUT" > /tmp/zip-test.log 2>&1 && echo "OK: every entry extracted cleanly (unzip -t passed)" || { tail -5 /tmp/zip-test.log; exit 1; }

echo "=== 2. Entry counts: ZIP vs project tree ==="
unzip -l "$OUT" | tail -1 | sed 's/^/  zip says: /'
# Name column = $4; directory entries end with "/"
# Name column: require full "YYYY-MM-DD HH:MM" so headers/totals never match;
# capture the ENTIRE rest of the line so filenames with spaces survive.
unzip -l "$OUT" | sed -nE 's/^[ ]*[0-9]+[ ]+[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}[ ]+(.+)$/\1/p' \
  | grep -v '/$' | sort > /tmp/zip-files.txt
echo "zip file entries: $(wc -l < /tmp/zip-files.txt)"

# Actual project tree, excluding the intentionally excluded paths
cd "$ROOT"
PROJ_FILES=$(find . \
  ! -path "./node_modules/*" ! -path "./.next/*" ! -path "./.git/*" \
  ! -path "./upload/*" ! -name "upload" ! -name ".env" \
  ! -name "dev.log" ! -name "server.log" ! -name "*.tsbuildinfo" \
  ! -name ".DS_Store" ! -name "Thumbs.db" ! -name "." -type f | wc -l)
PROJ_DIRS=$(find . \
  ! -path "./node_modules*" ! -path "./.next*" ! -path "./.git*" ! -path "./upload*" \
  -type d | wc -l)
echo "project files (excl. excluded): $PROJ_FILES ; project dirs: $PROJ_DIRS"

echo "=== 3. Full inventory diff (every project file must be in the ZIP) ==="
find . \
  ! -path "./node_modules/*" ! -path "./.next/*" ! -path "./.git/*" \
  ! -path "./upload/*" ! -name ".env" \
  ! -name "dev.log" ! -name "server.log" ! -name "*.tsbuildinfo" \
  ! -name ".DS_Store" ! -name "Thumbs.db" ! -name "." -type f \
  | sed 's|^\./||' | sort > /tmp/proj-files.txt
MISSING=$(comm -23 /tmp/proj-files.txt /tmp/zip-files.txt)
if [ -z "$MISSING" ]; then
  echo "OK: all $(wc -l < /tmp/proj-files.txt) project files are present in the ZIP (zero missing)"
else
  echo "MISSING FILES:"; echo "$MISSING" | head -20; exit 1
fi

echo "=== 4. Required run files ==="
for f in package.json package-lock.json bun.lock tsconfig.json next.config.ts \
         tailwind.config.ts postcss.config.mjs components.json eslint.config.mjs \
         prisma/schema.prisma .env.example README.md db/custom.db next-env.d.ts; do
  grep -qxF "$f" /tmp/zip-files.txt && echo "  present: $f" || { echo "  MISSING: $f"; exit 1; }
done

echo "=== 5. Prisma migrations ==="
ls prisma/migrations/ | sed 's/^/  included: prisma\/migrations\//'

echo "=== 6. Storage assets shipped (sizes inside ZIP listing) ==="
for d in photos drawings certificates logos pdfs rla; do
  CNT=$(grep -c "^storage/$d/" /tmp/zip-files.txt || true)
  echo "  storage/$d: $CNT files"
done
for f in db/custom.db db/approved-pdfs db/backups; do :; done
echo "  db/backups files: $(grep -c '^db/backups/' /tmp/zip-files.txt || true)"
echo "  db/approved-pdfs files: $(grep -c '^db/approved-pdfs/' /tmp/zip-files.txt || true)"

echo "=== 7. Real extraction test ==="
rm -rf "$TMP" && mkdir -p "$TMP"
unzip -q "$OUT" -d "$TMP"
echo "extracted to $TMP"
for f in package.json src/lib/pdf/pipeline-report.ts src/lib/pdf/hardness-report.ts \
         prisma/schema.prisma db/custom.db storage/photos storage/drawings \
         storage/certificates storage/logos README.md .env.example; do
  [ -e "$TMP/$f" ] && echo "  extracted OK: $f" || { echo "  EXTRACT MISSING: $f"; exit 1; }
done
EXTRACT_FILES=$(find "$TMP" -type f | wc -l)
echo "  files after extraction: $EXTRACT_FILES (zip listing: $(wc -l < /tmp/zip-files.txt))"

echo "VALIDATION PASSED"
