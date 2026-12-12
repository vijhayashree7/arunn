#!/usr/bin/env python3
"""Cross-check every file reference in db/custom.db against the filesystem."""
import sqlite3, os, json

ROOT = "/home/z/my-project/ArunTech"
con = sqlite3.connect(os.path.join(ROOT, "db", "custom.db"))
cur = con.cursor()
cur.row_factory = sqlite3.Row

report = {}

def check(label, sql, col):
    rows = cur.execute(sql).fetchall()
    total, missing, found, null = 0, [], 0, 0
    for r in rows:
        v = r[0]
        if not v:
            null += 1
            continue
        total += 1
        p = v if os.path.isabs(v) else os.path.join(ROOT, v)
        if os.path.exists(p):
            found += 1
        else:
            missing.append(v)
    report[label] = {"referenced": total, "null_or_empty": null, "found": found, "missing_count": len(missing), "missing_sample": missing[:10]}

# Discover actual path-like columns per table dynamically
def path_columns(table):
    cols = [r[1] for r in cur.execute(f'PRAGMA table_info("{table}")')]
    return [c for c in cols if "path" in c.lower()]

TABLES = ["Client", "PipelineInspection", "ReportPhoto", "MetroPhoto",
          "InspectionCertificate", "EngineeringDrawing", "DrawingRevision"]
for t in TABLES:
    for c in path_columns(t):
        check(f"{t}.{c}", f'SELECT "{c}" FROM "{t}"', 0)

print(json.dumps(report, indent=1))
tot_missing = sum(v["missing_count"] for v in report.values())
tot_refs = sum(v["referenced"] for v in report.values())
tot_found = sum(v["found"] for v in report.values())
print(f"\nTOTAL: {tot_refs} referenced, {tot_found} found, {tot_missing} missing")
