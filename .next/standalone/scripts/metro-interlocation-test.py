#!/usr/bin/env python3
"""Round-trip test for the new free-text 'Plant / Yard Inter Location'
field on all four Metro report types: merge a typed value into each
saved formState, PUT it, re-read it, and regenerate the PDFs."""
import json
import subprocess
import urllib.request

TOKEN = open("/tmp/metro-token.txt").read().strip()
BASE = "http://localhost:3000"
LABEL_VALUE = "Inter Location: Korattur Inter-yard (between Chennai Central and St. Thomas Mount)"


def get(url):
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {TOKEN}"})
    with urllib.request.urlopen(req) as r:
        return json.load(r)


def put(url, data):
    req = urllib.request.Request(
        url,
        data=json.dumps(data).encode(),
        headers={"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"},
        method="PUT",
    )
    with urllib.request.urlopen(req) as r:
        return json.load(r)


REPORTS = {
    "METRO_MPT": "cmwnekevm0001shomgsrunvr8",
    "METRO_DPT": "cmwnekewt0005shomneuo55k4",
    "METRO_UT": "cmwnekexu0009shomi28i5n4o",
    "METRO_WPQT": "cmwnekeyu000dshomq2e3gmqg",
}

for rtype, rid in REPORTS.items():
    full = get(f"{BASE}/api/metro-inspections/{rid}")
    state = json.loads(full["formState"] or "{}")
    state["plantYardInterLocation"] = (
        f"{LABEL_VALUE} — {rtype.replace('METRO_', '')} test entry"
    )
    put(f"{BASE}/api/metro-inspections/{rid}", {"formState": state})
    # Re-read and confirm the value survived the normalize + persist cycle.
    check = json.loads(get(f"{BASE}/api/metro-inspections/{rid}")["formState"])
    ok = check.get("plantYardInterLocation") == state["plantYardInterLocation"]
    print(f"{rtype}: saved+reloaded = {ok}")

for rtype, rid in REPORTS.items():
    out = f"/tmp/metro-{rtype}.pdf"
    subprocess.run(
        ["curl", "-s", "-H", f"Authorization: Bearer {TOKEN}",
         f"{BASE}/api/metro-inspections/{rid}/pdf", "-o", out],
        check=True,
    )
    print(f"pdf {rtype}: {len(open(out, 'rb').read())} bytes")
