#!/usr/bin/env python3
"""Complete the Coromandel restoration: rename the client row to the exact
historical name (the form's new-report default matches COROMANDEL), restore
its original industry, and recreate its plants (from the pre-demo-cleanup
backup) with the (DEMO) markers stripped. All via the app API."""
import json, http.cookiejar, urllib.request, urllib.error

BASE = "http://localhost:3000"
NAME = "COROMANDEL INTERNATIONAL LIMITED"
CID = "cmwzzcmxz007osdwwcp8c8xdi"  # the client restored in round 1 (has logo)

# name, location, address — from download/custom.db.pre-demo-cleanup-20261119 backup
PLANTS = [
    ("Visakhapatnam Plant", "Visakhapatnam", "Visakhapatnam, India"),
    ("Kakinada Plant", "Kakinada", "Kakinada, India"),
    ("Ennore Fertilizer Unit", "Chennai", "Ennore, India"),
    ("Ranipet Plant", "Ranipet", "Ranipet, India"),
    ("Thyagavalli Plant", "Thyagavalli", "Thyagavalli, India"),
    ("Ankleshwar Plant", "Ankleshwar", "Ankleshwar, India"),
    ("Dahej Plant", "Dahej", "Dahej, India"),
    ("Sarigam Plant", "Sarigam", "Sarigam, India"),
    ("Nandesari Plant", "Nandesari", "Nandesari, India"),
    ("Jammu Plant", "Jammu", "Jammu, India"),
    ("Udaipur Plant", "Udaipur", "Udaipur, India"),
    ("Kota Plant", "Kota", "Kota, India"),
    ("Nimrani Plant", "Nimrani", "Nimrani, India"),
    ("Hospet/Munirabad Plant", "Hospet/Munirabad", "Hospet/Munirabad, India"),
    ("Raebareli Plant", "Raebareli", "Raebareli, India"),
    ("Pali Plant", "Pali", "Pali, India"),
    ("Cuddalore Plant", "Cuddalore", None),
    ("Ennore Plant", "Ennore", None),
]

jar = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))

def req(path, method="GET", body=None):
    headers = {}
    tok = next((c.value for c in jar if c.name == "ira_session_v2"), None)
    if tok: headers["Authorization"] = f"Bearer {tok}"
    data = json.dumps(body).encode() if body is not None else None
    if data: headers["Content-Type"] = "application/json"
    r = urllib.request.Request(BASE + path, data=data, headers=headers, method=method)
    try: resp = op.open(r, timeout=120)
    except urllib.error.HTTPError as e: resp = e
    payload = resp.read()
    try: return resp.status, json.loads(payload) if payload[:1] in (b"{", b"[") else None
    except Exception: return resp.status, None

st, b = req("/api/auth", "POST", {"email": "admin@inspections.demo", "password": "admin123"})
assert st == 200, b

st, b = req("/api/clients")
items = b["items"]
co = [c for c in items if "coromandel" in c["name"].lower()]
assert len(co) == 1, f"unexpected coromandel rows: {[c['name'] for c in co]}"
print("before:", co[0]["name"], "| logo:", bool(co[0].get("logoPath")))

# 1. Exact historical name + industry (audit-trailed PATCH)
st, b = req(f"/api/clients/{CID}", "PUT" if st else "PATCH", {
    "name": NAME, "industry": "Fertilizers & Agrochemicals",
})
if st not in (200, 201):
    st, b = req(f"/api/clients/{CID}", "PATCH", {"name": NAME, "industry": "Fertilizers & Agrochemicals"})
assert st in (200, 201), (st, b)
print("client renamed:", b.get("name"), "| industry:", b.get("industry"))

# 2. Plants — create any that are missing, no duplicates
st, b = req("/api/plants")
allp = (b.get("items") or b) if isinstance(b, dict) else b
mine = [p for p in allp if p.get("clientId") == CID]
have = {p["name"].strip().lower() for p in mine}
print("plants before:", len(mine))
created = 0
for name, loc, addr in PLANTS:
    if name.strip().lower() in have:
        continue
    body = {"clientId": CID, "name": name, "location": loc}
    if addr: body["address"] = addr
    st, b = req("/api/plants", "POST", body)
    assert st in (200, 201), (name, st, b)
    created += 1
print("plants created:", created)

# 3. Verify: exactly one Coromandel, plants listed, Ennore present (the
#    form's new-report default picks COROMANDEL + Ennore)
st, b = req("/api/clients")
items = b["items"]
co = [c for c in items if "coromandel" in c["name"].lower()]
assert len(co) == 1, [c["name"] for c in co]
c = co[0]
pl = sorted(p["name"] for p in c["plants"])
print("final client:", c["name"], "| plants:", len(pl), "| ennore:", any("Ennore" in p for p in pl), "| logo:", bool(c.get("logoPath")))
for p in pl: print("  -", p)
print("OK")
