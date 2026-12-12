#!/usr/bin/env python3
"""PDF audit — inventory: users + report counts per type + candidates."""
import sqlite3, json

DB = "file:/home/z/my-project/db/custom.db?mode=ro"
con = sqlite3.connect(DB, uri=True)
con.row_factory = sqlite3.Row
cur = con.cursor()

print("─── users ───")
for r in cur.execute("SELECT id, name, email, role, active FROM User LIMIT 20"):
    print(f"  {r['role']:<8} {r['email'] or r['name']:<30} id={r['id']} active={r['active']}")

print("─── pipeline report counts by type/status ───")
for r in cur.execute("SELECT reportType, status, COUNT(*) n FROM PipelineInspection GROUP BY reportType, status ORDER BY reportType"):
    print(f"  {r['reportType']:<22} {r['status']:<22} {r['n']}")

print("─── metro report counts by type/status ───")
for r in cur.execute("SELECT reportType, status, COUNT(*) n FROM MetroInspection GROUP BY reportType, status ORDER BY reportType"):
    print(f"  {r['reportType']:<22} {r['status']:<22} {r['n']}")

print("─── candidate picks (prefer photos/certs/custom columns) ───")
TYPES = ["PIPELINE_THICKNESS", "PIPELINE_DPT", "PIPELINE_MPT", "PIPELINE_WELD_SCAN",
         "VESSEL_UTM", "VESSEL_DPT", "VESSEL_MPT", "VESSEL_WELD_SCAN",
         "TANK_UTM", "TANK_DPT", "TANK_MPT", "TANK_WELD_SCAN",
         "METRO_MPT", "METRO_DPT", "METRO_UT", "METRO_WPQT"]
picks = {}
for t in TYPES:
    table = "MetroInspection" if t.startswith("METRO") else "PipelineInspection"
    rows = cur.execute(
        f"SELECT id, reportNumber, status, inspectorId, pdfPath, revisionNumber FROM {table} "
        f"WHERE reportType = ? ORDER BY status = 'Approved' DESC, revisionNumber DESC",
        (t,)).fetchall()
    if rows:
        r = rows[0]
        inspector = r["inspectorId"]
        photo_count = 0
        cert_count = 0
        if table == "PipelineInspection":
            photo_count = cur.execute("SELECT COUNT(*) c FROM ReportPhoto WHERE pipelineInspectionId=?", (r["id"],)).fetchone()["c"]
            cert_count = cur.execute("SELECT COUNT(*) c FROM InspectionCertificate WHERE pipelineInspectionId=?", (r["id"],)).fetchone()["c"]
        else:
            photo_count = cur.execute("SELECT COUNT(*) c FROM MetroPhoto WHERE metroInspectionId=?", (r["id"],)).fetchone()["c"]
        picks[t] = dict(id=r["id"], reportNumber=r["reportNumber"], status=r["status"],
                        inspectorId=inspector, pdfPath=r["pdfPath"], photos=photo_count, certs=cert_count,
                        employees=[x["inspectorId"] for x in rows[:5]])
        print(f"  {t:<22} {r['reportNumber']:<34} {r['status']:<22} photos={photo_count} certs={cert_count} pdf={bool(r['pdfPath'])}")
    else:
        print(f"  {t:<22} — NO REPORTS EXIST")

open("/tmp/pdf-audit-picks.json", "w").write(json.dumps(picks, indent=1))
print("picks saved to /tmp/pdf-audit-picks.json")
con.close()
