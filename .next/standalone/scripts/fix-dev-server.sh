#!/usr/bin/env bash
# Recover the dev server after a sandbox recycle:
# the generated Prisma client under node_modules/.prisma can come back
# incomplete, making every Prisma model accessor undefined (500s with
# "Cannot read properties of undefined (reading 'findUnique'/'findMany')").
# Regenerate the client and restart `next dev` cleanly.
set -u
cd /home/z/my-project
echo "── prisma generate ──"
bunx prisma generate 2>&1 | grep -E "Generated|Error" || true
echo "── restart dev server ──"
pkill -f "next dev" 2>/dev/null
pkill -f "next-server" 2>/dev/null
sleep 2
nohup bash -c 'MALLOC_ARENA_MAX=2 exec bunx next dev -p 3000 >> dev.log 2>&1' >/dev/null 2>&1 &
for i in $(seq 1 45); do
  code=$(curl -s -o /dev/null -w "%{http_code}" --max-time 10 http://localhost:3000/ 2>/dev/null)
  if [ "$code" = "200" ]; then echo "server up after ~$((i * 2))s (HTTP $code)"; exit 0; fi
  sleep 2
done
echo "server did not come up — check dev.log"; exit 1
