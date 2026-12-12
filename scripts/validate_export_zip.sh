#!/bin/bash
# Validate ArunTech_Complete_Application_Latest.zip against the manifest.
set -euo pipefail
ROOT=/home/z/my-project
ZIP="$ROOT/download/ArunTech_Complete_Application_Latest.zip"
cd "$ROOT"

echo "=== 1. CRC integrity test (unzip -t) ..."
unzip -t "$ZIP" > /tmp/ziptest.log 2>&1
tail -1 /tmp/ziptest.log

echo "=== 2. Path-list diff: ZIP vs inventory manifest ..."
unzip -Z1 "$ZIP" | grep -v '/$' | sort > /tmp/zip_paths.txt
cut -f2- scripts/export_inventory.txt | sort > /tmp/manifest_paths.txt
diff /tmp/manifest_paths.txt /tmp/zip_paths.txt > /tmp/pathdiff.txt
echo "diff lines: $(wc -l < /tmp/pathdiff.txt) (0 = exact match)"

echo "=== 3. Key-file presence inside ZIP ..."
for f in package.json package-lock.json bun.lock tsconfig.json next.config.ts \
         tailwind.config.ts postcss.config.mjs components.json .env.example \
         README.md prisma/schema.prisma prisma/migrations/0001_initial_schema.sql \
         prisma/migrations/0002_immutable_approved_revisions.sql db/custom.db \
         src/app/page.tsx src/lib/store.ts src/components/layout/sidebar.tsx \
         src/lib/storage-paths.ts; do
  grep -qx "$f" /tmp/zip_paths.txt && echo "  OK  $f" || echo "  MISSING  $f"
done

echo "=== 4. Report implementations inside ZIP (form/detail views) ..."
unzip -Z1 "$ZIP" | grep -E "report-(form|detail)-view.tsx" | wc -l

echo "=== 5. Forbidden items (must be 0) ..."
for p in "^\.env$" "^node_modules/" "^\.next/" "^\.git/" "^download/" "^skills/" "^dev\.log$"; do
  printf "  %-14s %s\n" "$p" "$(grep -cE "$p" /tmp/zip_paths.txt || true)"
done

echo "=== 6. Storage data counts inside ZIP ..."
for d in storage/photos storage/certificates storage/drawings storage/logos storage/pdfs storage/rla; do
  printf "  %-22s %s files\n" "$d" "$(grep -cE "^$d/.+" /tmp/zip_paths.txt)"
done

echo "=== 7. Database + backups inside ZIP ..."
grep -E "^db/" /tmp/zip_paths.txt
