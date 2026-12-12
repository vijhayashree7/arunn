#!/bin/bash
# Build the complete ArunTech application ZIP (latest working tree).
# Excludes only what cannot run or must not ship: dependencies, build output,
# git history, caches/logs, conversation uploads, and the real .env file.
set -euo pipefail

ROOT="/home/z/my-project/Arun-Tech"
OUT="/home/z/my-project/download/ArunTech_Complete_Application_Latest.zip"

mkdir -p /home/z/my-project/download
rm -f "$OUT"

cd "$ROOT"
zip -r -q -X "$OUT" . \
  -x "node_modules/*" \
  -x ".next/*" \
  -x ".git/*" \
  -x "upload/*" \
  -x ".env" \
  -x "dev.log" \
  -x "server.log" \
  -x "*.tsbuildinfo" \
  -x ".DS_Store" \
  -x "Thumbs.db"

echo "ZIP created:"
ls -lh "$OUT"
