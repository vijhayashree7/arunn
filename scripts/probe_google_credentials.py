#!/usr/bin/env python3
"""Probe Google's token endpoint to verify:
1. GOOGLE_CLIENT_ID / GOOGLE_CLIENT_SECRET are accepted as a client pair.
2. The GOOGLE_REDIRECT_URI is registered for that client in Google Cloud Console.

Method: RFC 6749 token request with a deliberately invalid authorization code.
Google's error precedence: invalid_client (bad credentials) →
redirect_uri_mismatch (URI not registered) → invalid_grant (all good, code bad).
Only the HTTP status and Google's public error code are printed.
Credentials are read from .env and NEVER printed, logged or returned.
"""
import json
import urllib.request
import urllib.parse
import urllib.error
import sys

ENV = "/home/z/my-project/.env"
TOKEN_URL = "https://oauth2.googleapis.com/token"

vals = {}
for line in open(ENV):
    line = line.strip()
    if "=" in line and not line.startswith("#"):
        k, v = line.split("=", 1)
        vals[k.strip()] = v.strip()

cid = vals.get("GOOGLE_CLIENT_ID", "")
csec = vals.get("GOOGLE_CLIENT_SECRET", "")
ruri = vals.get("GOOGLE_REDIRECT_URI", "")

if not (cid and csec and ruri):
    print("PROBE_SKIPPED: missing one of ID/SECRET/REDIRECT_URI in .env")
    sys.exit(0)

body = urllib.parse.urlencode({
    "code": "invalid-code-probe",          # deliberately invalid
    "client_id": cid,
    "client_secret": csec,
    "redirect_uri": ruri,
    "grant_type": "authorization_code",
    "code_verifier": "probe-verifier-not-a-real-s256",
}).encode()

req = urllib.request.Request(TOKEN_URL, data=body, method="POST",
                             headers={"Content-Type": "application/x-www-form-urlencoded"})
try:
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.loads(r.read())
        print(f"HTTP {r.status} | error field: {data.get('error')}")
except urllib.error.HTTPError as e:
    try:
        data = json.loads(e.read())
        err = data.get("error", "?")
    except Exception:
        err = "?"
    print(f"HTTP {e.code} | error field: {err}")
    if err == "invalid_client":
        print("VERDICT: Google REJECTED the client ID/secret pair -> credentials are wrong/revoked")
    elif err == "redirect_uri_mismatch":
        print("VERDICT: credentials ACCEPTED, but this redirect_uri is NOT registered in Google Cloud Console")
    elif err == "invalid_grant":
        print("VERDICT: credentials ACCEPTED and redirect_uri REGISTERED -> server side fully ready")
    else:
        print("VERDICT: unexpected error code — inspect above")
