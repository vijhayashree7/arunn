#!/usr/bin/env python3
"""Read-only inspection of db/custom.db — identify dummy/test records before cleanup."""
import sqlite3, json

DB = "/home/z/my-project/db/custom.db"
con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
con.row_factory = sqlite3.Row
cur = con.cursor()

tables = [r[0] for r in cur.execute(
    "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
print("=== TABLE COUNTS ===")
for t in tables:
    n = cur.execute(f"SELECT COUNT(*) FROM \"{t}\"").fetchone()[0]
    print(f"{t:32s} {n}")

def dump(sql, cols):
    rows = cur.execute(sql).fetchall()
    print(f"--- {len(rows)} row(s) ---")
    for r in rows:
        print(json.dumps({c: r[c] for c in cols}, default=str, ensure_ascii=False))

print("\n=== USERS (all) ===")
dump("SELECT id,email,name,role,active,accountStatus,googleId,createdAt FROM User ORDER BY createdAt",
     ["id","email","name","role","active","accountStatus","googleId","createdAt"])

print("\n=== CLIENTS (all) ===")
dump("SELECT id,name,industry,contactName,isDemo,logoPath,createdAt FROM Client ORDER BY createdAt",
     ["id","name","industry","contactName","isDemo","logoPath","createdAt"])

print("\n=== PLANTS (all) ===")
dump("SELECT id,clientId,name,location,isDemo,createdAt FROM Plant ORDER BY createdAt",
     ["id","clientId","name","location","isDemo","createdAt"])

print("\n=== EQUIPMENT (all) ===")
dump("SELECT id,equipmentId,name,category,type,clientId,plantId,isDemo,createdAt FROM Equipment ORDER BY createdAt",
     ["id","equipmentId","name","category","type","clientId","plantId","isDemo","createdAt"])

print("\n=== PIPELINE INSPECTIONS = REPORTS (all) ===")
dump("SELECT id,reportNumber,reportType,equipmentType,clientId,plantId,inspectorId,status,revisionNumber,isDemo,createdAt FROM PipelineInspection ORDER BY createdAt",
     ["id","reportNumber","reportType","equipmentType","clientId","plantId","inspectorId","status","revisionNumber","isDemo","createdAt"])

print("\n=== EQUIPMENT INSPECTIONS (all) ===")
dump("SELECT id,equipmentId,inspectorId,inspectionType,status,isDemo,createdAt FROM Inspection ORDER BY createdAt",
     ["id","equipmentId","inspectorId","inspectionType","status","isDemo","createdAt"])

print("\n=== ENGINEERING DRAWINGS (all) ===")
dump("SELECT id,title,drawingNumber,clientId,equipmentId,isDemo,createdAt FROM EngineeringDrawing ORDER BY createdAt",
     ["id","title","drawingNumber","clientId","equipmentId","isDemo","createdAt"])

print("\n=== REPORT CHILD TABLES summary ===")
for t in ["ThicknessMeasurement","VisualInspectionObservation","DptObservation","ReportRevision","ReportPhoto","DrawingInspectionLink","InspectionCertificate","DrawingRevision"]:
    n = cur.execute(f"SELECT COUNT(*) FROM \"{t}\"").fetchone()[0]
    print(f"{t:30s} {n}")

print("\n=== AUDIT LOG summary ===")
print("total:", cur.execute("SELECT COUNT(*) FROM AuditLog").fetchone()[0])
print("by entity:", cur.execute("SELECT entity, COUNT(*) c FROM AuditLog GROUP BY entity ORDER BY c DESC").fetchall() and
      dict(cur.execute("SELECT entity, COUNT(*) FROM AuditLog GROUP BY entity").fetchall()))
print("date range:", cur.execute("SELECT MIN(createdAt), MAX(createdAt) FROM AuditLog").fetchone()[:])

print("\n=== PRESERVE CHECK: reference data ===")
print("PipeStandard:", cur.execute("SELECT COUNT(*) FROM PipeStandard").fetchone()[0])
print("ComponentType:", cur.execute("SELECT COUNT(*) FROM ComponentType").fetchone()[0])
print("ComponentTypes:", [r[0] for r in cur.execute("SELECT code FROM ComponentType ORDER BY sortOrder")])

print("\n=== STORAGE FILES ===")
import os
for d in ["photos","pdfs","certificates","drawings","logos"]:
    p = f"/home/z/my-project/storage/{d}"
    if os.path.isdir(p):
        files = os.listdir(p)
        print(f"storage/{d}: {len(files)} file(s)")
con.close()
