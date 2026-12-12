#!/bin/bash
# verify-env.sh — read-only .env verification for the Arun Tech project.
# Prints variable NAMES and SET/EMPTY status only. NEVER prints values.
cd /home/z/my-project || exit 1

echo "== 1) Filesystem check =="
if ls -la .env >/dev/null 2>&1; then
  stat -c '   .env exists: %n | size: %s bytes | perms: %A | modified: %y' .env
else
  echo "   .env MISSING from filesystem"
fi

echo
echo "== 2) Variable NAMES present in .env (names only) =="
grep -E '^[A-Za-z_]+=' .env | cut -d= -f1 | sed 's/^/   - /'

echo
echo "== 3) SET/EMPTY status (never shows values) =="
for v in DATABASE_URL GOOGLE_CLIENT_ID GOOGLE_CLIENT_SECRET GOOGLE_REDIRECT_URI; do
  val=$(awk -F= -v key="$v" '$1==key{print substr($0, index($0,"=")+1); exit}' .env)
  if [ -n "$val" ]; then echo "   $v = SET"; else echo "   $v = EMPTY / MISSING"; fi
done

echo
echo "== 4) Git tracking / ignore status =="
if git ls-files --error-unmatch .env >/dev/null 2>&1; then
  echo "   WARNING: .env is TRACKED by git (would be pushed to GitHub)"
else
  echo "   .env is NOT tracked by git (safe)"
fi
gi=$(git check-ignore -v .env 2>/dev/null | awk -F: '{print $NF}' | head -1)
if [ -n "$gi" ]; then echo "   ignored via $gi"; else echo "   not matched by .gitignore"; fi

echo
echo "== 5) Server-side functional test: did Next.js load the values? =="
code=$(curl -s -o /dev/null -w "%{http_code}" -m 10 http://localhost:3000/ 2>/dev/null)
echo "   app root: HTTP $code"
loc=$(curl -s -o /dev/null -w "%{redirect_url}" -m 10 http://localhost:3000/api/auth/google)
case "$loc" in
  *accounts.google.com*) echo "   /api/auth/google -> redirects to accounts.google.com  => GOOGLE creds LOADED server-side";;
  *google_not_configured*) echo "   /api/auth/google -> authError=google_not_configured => creds EMPTY / not loaded";;
  "") echo "   /api/auth/google -> no redirect (HTTP $(curl -s -o /dev/null -w '%{http_code}' -m 10 http://localhost:3000/api/auth/google))";;
  *) echo "   /api/auth/google -> redirected elsewhere (target masked for safety)";;
esac
