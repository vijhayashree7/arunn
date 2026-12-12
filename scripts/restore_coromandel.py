#!/usr/bin/env python3
"""Restore the missing Coromandel client via the app API (keeps the audit
trail + uniqueness guard), then upload its existing logo file."""
import json, http.cookiejar, urllib.request, urllib.error, mimetypes

BASE = "http://localhost:3000"
NAME = "Coromandel International Limited"
LOGO = "storage/logos/clients/Coromandel International Limited.png"

jar = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))

def req(path, method="GET", body=None, raw=None, ctype=None):
    headers = {}
    tok = next((c.value for c in jar if c.name == "ira_session_v2"), None)
    if tok: headers["Authorization"] = f"Bearer {tok}"
    data = None
    if raw is not None:
        data = raw; headers["Content-Type"] = ctype
    elif body is not None:
        data = json.dumps(body).encode(); headers["Content-Type"] = "application/json"
    r = urllib.request.Request(BASE + path, data=data, headers=headers, method=method)
    try:
        resp = op.open(r, timeout=120)
    except urllib.error.HTTPError as e:
        resp = e
    payload = resp.read()
    try: parsed = json.loads(payload) if payload[:1] in (b"{", b"[") else None
    except Exception: parsed = None
    return resp.status, parsed, payload

st, b, _ = req("/api/auth", "POST", {"email": "admin@inspections.demo", "password": "admin123"})
assert st == 200, b
print("admin logged in")

# 1. Existing clients — no duplicates, nothing else modified
st, b, _ = req("/api/clients")
items = b["items"] if isinstance(b, dict) else b
match = [c for c in items if c["name"].strip().lower() == NAME.lower()]
near = [c["name"] for c in items if "coromandel" in c["name"].lower()]
print("existing coromandel-ish:", near)
if match:
    cid = match[0]["id"]
    print("client already exists:", cid, "— not duplicating")
else:
    st, b, _ = req("/api/clients", "POST", {"name": NAME})
    assert st in (200, 201), (st, b)
    cid = b["id"]
    print("created client:", b["name"], cid)

# 2. Logo — check current logoPath first, upload only if missing
st, b, _ = req(f"/api/clients/{cid}")
cur = (b or {}).get("logoPath")
print("current logoPath:", cur)
if not cur:
    content = open(LOGO, "rb").read()
    ct = mimetypes.guess_type(LOGO)[0] or "image/png"
    bound = "corobound1234567890"
    buf = io.BytesIO() if False else None
    import io
    buf = io.BytesIO()
    buf.write(f"--{bound}\r\n".encode())
    buf.write(f'Content-Disposition: form-data; name="file"; filename="{LOGO.split("/")[-1]}"\r\n'.encode())
    buf.write(f"Content-Type: {ct}\r\n\r\n".encode())
    buf.write(content); buf.write(b"\r\n")
    buf.write(f"--{bound}--\r\n".encode())
    st, b, _ = req(f"/api/clients/{cid}/logo", "POST",
                   raw=buf.getvalue(), ctype=f"multipart/form-data; boundary={bound}")
    assert st in (200, 201), (st, b)
    print("logo uploaded:", (b or {}).get("logoPath"))

# 3. Verify it is listed (client selection dropdown source)
st, b, _ = req("/api/clients")
items = b["items"] if isinstance(b, dict) else b
final = [c for c in items if "coromandel" in c["name"].lower()]
print("final:", [(c["name"], c["id"], bool(c.get("logoPath"))) for c in final])
assert len(final) == 1, "duplicate coromandel clients!"
print("OK")
