#!/bin/bash
# Build ArunTech_Complete_Application_Latest.zip exactly from the inventory
# manifest (scripts/export_inventory.txt), so ZIP contents == inventory.
set -euo pipefail
ROOT=/home/z/my-project
ZIP="$ROOT/download/ArunTech_Complete_Application_Latest.zip"

cd "$ROOT"
mkdir -p download
rm -f "$ZIP"

# Manifest: <size>\t<relative path>  →  feed the paths to `zip -@`.
cut -f2- scripts/export_inventory.txt | zip -q -5 "$ZIP" -@

echo "=== zip written:"
ls -lh "$ZIP"
echo "=== entry count (files):"
unzip -l "$ZIP" | awk '/ files$/{print $2}'
