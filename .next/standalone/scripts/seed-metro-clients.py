#!/usr/bin/env python3
"""Seed the official Metro client master list — exactly 22 clients.

Names are taken VERBATIM from the official list (including the spellings
"Marvel Machinies" and "DP Constrction" as provided). Idempotent: existing
names are skipped (the API rejects duplicates with 409).
"""
import json, urllib.request, urllib.error

TOKEN = open("/tmp/metro-token.txt").read().strip()
BASE = "http://localhost:3000/api/clients"

METRO_CLIENTS = [
    "Tata Project Limited",
    "URC Construction Private Limited",
    "Anga Furniture",
    "Larsen & Toubro Limited, Construction (TU-02)",
    "Benvin System",
    "Marvel Machinies Private Limited",
    "L&T Geostructure Private Limited (UG-04)",
    "Sri Sai Engineering",
    "Sudarsan Construction",
    "Cem India Projects Limited (UG-01)",
    "Cem India Projects Limited (UG-02)",
    "Galaxy Industries",
    "DP Constrction Chennai",
    "Infrapilot Engineering Construction Pvt Ltd",
    "ARBT Prefab Private Limited",
    "Sasmal Construction",
    "N.S.L Fab Infra Tech",
    "Sree Krishna Enterprises",
    "T.M. Radhakrishna Chetty & Sons",
    "GK Roofings India (P) Ltd",
    "Starcon Infra Projects India Pvt Ltd",
    "Sam (India) Builtwell Private Limited",
]

def post(name):
    body = json.dumps({"name": name, "metro": True}).encode()
    req = urllib.request.Request(BASE, data=body,
        headers={"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"},
        method="POST")
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:120]

created, skipped = [], []
for name in METRO_CLIENTS:
    st, body = post(name)
    (created if st == 201 else skipped).append(name)
    if st != 201 and st != 409:
        print(f"UNEXPECTED {st}: {name} -> {body}")

print(f"created: {len(created)}, already existed: {len(skipped)}")
for n in skipped: print("  exists:", n)

# Verify the Metro scope now returns exactly the 22, alphabetical
req = urllib.request.Request(BASE + "?scope=metro", headers={"Authorization": f"Bearer {TOKEN}"})
items = json.loads(urllib.request.urlopen(req).read())["items"]
names = [c["name"] for c in items]
print(f"\nmetro scope count: {len(names)}")
assert len(names) == 22, names
assert set(names) == set(METRO_CLIENTS), set(METRO_CLIENTS) ^ set(names)
print("exact 22-name match ✓ (no old clients, no duplicates)")
