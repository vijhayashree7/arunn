#!/usr/bin/env bash
# Build the complete, validated ArunTech application ZIP.
# - Includes EVERYTHING in the project except runtime/caches/secrets
#   (node_modules, .next, .git, download/, upload/, skills/, tool-results/,
#   logs, .env, heap snapshots).
# - Replaces db/custom.db inside the archive with a consistent SQLite
#   snapshot taken from the live database (dev server keeps running).
set -euo pipefail

ROOT="/home/z/my-project"
OUT="$ROOT/download/ArunTech_Complete_Application_Latest.zip"
STAGE="$(mktemp -d /tmp/aruntech-stage.XXXXXX)"
INV="$ROOT/scripts/export_inventory.txt"

mkdir -p "$ROOT/download"

# 0. Consistent snapshot of the live SQLite database (hot backup, WAL-safe).
python3 - <<'PY'
import sqlite3
src = sqlite3.connect("file:/home/z/my-project/db/custom.db?mode=ro", uri=True)
dst = sqlite3.connect("/tmp/aruntech-db-snapshot.db")
src.backup(dst)
dst.close(); src.close()
print("db snapshot ok")
PY

rm -f "$OUT"

# 1. Zip the whole tree (relative paths under ArunTech/), excluding runtime
#    dirs, caches, secrets and agent scratch files.
cd "$ROOT"
find . -type f \
  ! -path "./node_modules/*" \
  ! -path "./.next/*" \
  ! -path "./.git/*" \
  ! -path "./download/*" \
  ! -path "./upload/*" \
  ! -path "./skills/*" \
  ! -path "./tool-results/*" \
  ! -path "./.env" \
  ! -name "dev.log" \
  ! -name "npm-install.log" \
  ! -name "npm-install-2.log" \
  ! -name "*.pid" \
  ! -name "core" \
  ! -name "custom.db" \
  | sed 's|^\./|ArunTech/|' | sort > "$STAGE/filelist.txt"

zip -q -o "$OUT" -@ < "$STAGE/filelist.txt"

# 2. Add the consistent DB snapshot at its original archive path.
mkdir -p "$STAGE/ArunTech/db"
cp /tmp/aruntech-db-snapshot.db "$STAGE/ArunTech/db/custom.db"
cd "$STAGE"
zip -q -o "$OUT" "ArunTech/db/custom.db"

# 3. Inventory of what went into the archive (files only, with sizes).
cd "$STAGE"
unzip -Z1 "$OUT" | grep -v '/$' | sort > "$INV"
echo "inventory entries: $(wc -l < "$INV")"

# 4. Integrity test of the archive itself.
unzip -tqq "$OUT" > /dev/null && echo "zip integrity: OK"

du -h "$OUT"
rm -rf "$STAGE" /tmp/aruntech-db-snapshot.db
