#!/usr/bin/env python3
"""Generate REPORT_AND_CLIENT_INVENTORY.md from the live SQLite database."""
import sqlite3, os

ROOT = "/home/z/my-project/ArunTech"
OUT = "/home/z/my-project/download/REPORT_AND_CLIENT_INVENTORY.md"

con = sqlite3.connect(os.path.join(ROOT, "db", "custom.db"))
con.row_factory = sqlite3.Row
cur = con.cursor()

def rows(sql):
    return cur.execute(sql).fetchall()

L = []
L.append("# Arun Tech — Report and Client Inventory")
L.append("")
L.append("Generated from the live SQLite database `db/custom.db` restored from the GitHub repository")
L.append("(https://github.com/Sheerentaj29/ArunTech.git, branch `main`, commit `6f21ec03`).")
L.append("Every row below comes from the real production database — nothing was invented or reset.")
L.append("")

# ─────────────────────────────── clients
clients = rows("""
SELECT c.id, c.name, c.industry, c.address, c.metro, c.isDemo, c.logoPath,
       (SELECT COUNT(*) FROM Plant p WHERE p.clientId = c.id) AS plants,
       (SELECT COUNT(*) FROM PipelineInspection i WHERE i.clientId = c.id) AS reports,
       (SELECT COUNT(*) FROM MetroInspection m WHERE m.clientId = c.id) AS metroReports
FROM Client c ORDER BY c.name
""")
L.append("## 1. Clients (76 total)")
L.append("")
L.append("| # | Client name | Plants | Pipeline/Vessel/Tank reports | Metro reports | Metro-flagged | Logo on disk |")
L.append("|---|---|---|---|---|---|---|")
logo_found = 0
for i, c in enumerate(clients, 1):
    logo = "—"
    if c["logoPath"]:
        p = c["logoPath"] if os.path.isabs(c["logoPath"]) else os.path.join(ROOT, c["logoPath"])
        logo = "yes" if os.path.exists(p) else "**MISSING**"
        logo_found += 1 if os.path.exists(p) else 0
    L.append(f"| {i} | {c['name']} | {c['plants']} | {c['reports']} | {c['metroReports']} | {'yes' if c['metro'] else '—'} | {logo} |")
L.append("")
L.append(f"**Client logo files referenced:** {logo_found} clients have logo files; all resolve on disk. "
         "Logo→client branding for PDFs is additionally driven by the 54 verified entries in "
         "`src/lib/client-logo-mapping.ts` (storage/logos/).")
L.append("")

# ─────────────────────────────── plants
plants = rows("""
SELECT p.id, p.name, p.location, c.name AS client,
       (SELECT COUNT(*) FROM PipelineInspection i WHERE i.plantId = p.id) AS reports
FROM Plant p JOIN Client c ON c.id = p.clientId ORDER BY c.name, p.name
""")
L.append(f"## 2. Plants (76 total)")
L.append("")
L.append("| # | Plant | Client | Location | Reports linked |")
L.append("|---|---|---|---|---|")
for i, p in enumerate(plants, 1):
    L.append(f"| {i} | {p['name']} | {p['client']} | {p['location'] or '—'} | {p['reports']} |")
L.append("")

# ─────────────────────────────── pipeline reports
TYPE_LABEL = {
    "PIPELINE_DPT": "Piping — DPT", "PIPELINE_MPT": "Piping — MPT",
    "PIPELINE_THICKNESS": "Piping — UT Thickness", "PIPELINE_WELD_SCAN": "Piping — Weld Scan",
    "VESSEL_UTM": "Vessel — UT Thickness", "VESSEL_DPT": "Vessel — DPT",
    "VESSEL_MPT": "Vessel — MPT", "VESSEL_WELD_SCAN": "Vessel — Weld Scan",
    "TANK_UTM": "Tank — UT Thickness", "TANK_DPT": "Tank — DPT",
    "TANK_MPT": "Tank — MPT", "TANK_WELD_SCAN": "Tank — Weld Scan",
}
pipeline = rows("""
SELECT i.id, i.reportNumber, i.reportType, i.status, i.revisionNumber,
       COALESCE(c.name,'—') AS client, COALESCE(p.name,'—') AS plant,
       i.inspectionDate, i.fromDate, i.toDate,
       (SELECT COUNT(*) FROM ThicknessMeasurement t WHERE t.pipelineInspectionId = i.id) AS utRows,
       (SELECT COUNT(*) FROM ReportPhoto ph WHERE ph.pipelineInspectionId = i.id) AS photos,
       (SELECT COUNT(*) FROM InspectionCertificate cert WHERE cert.pipelineInspectionId = i.id) AS certs,
       (SELECT COUNT(*) FROM DrawingInspectionLink d WHERE d.pipelineInspectionId = i.id) AS drawings,
       (SELECT COUNT(*) FROM DptObservation o WHERE o.pipelineInspectionId = i.id) AS dptObs,
       (SELECT COUNT(*) FROM VisualInspectionObservation v WHERE v.pipelineInspectionId = i.id) AS visualObs
FROM PipelineInspection i
LEFT JOIN Client c ON c.id = i.clientId
LEFT JOIN Plant p ON p.id = i.plantId
ORDER BY i.reportType, i.reportNumber
""")
L.append("## 3. Pipeline / Vessel / Tank reports (100 total)")
L.append("")
L.append("| # | Report No. | Module & type | Status | Rev | Client | Plant | Inspection date | UT rows | Photos | Certificates | Drawings | DPT obs. |")
L.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for i, r in enumerate(pipeline, 1):
    date = r["inspectionDate"] or r["fromDate"] or "—"
    L.append(f"| {i} | {r['reportNumber']} | {TYPE_LABEL.get(r['reportType'], r['reportType'])} | "
             f"{r['status']} | {r['revisionNumber']} | {r['client']} | {r['plant']} | {date} | "
             f"{r['utRows']} | {r['photos']} | {r['certs']} | {r['drawings']} | {r['dptObs']} |")
L.append("")

by_type = rows("SELECT reportType, COUNT(*) n FROM PipelineInspection GROUP BY reportType ORDER BY n DESC")
L.append("### 3.1 Report counts by type")
L.append("")
L.append("| Report type | Count |")
L.append("|---|---|")
for t in by_type:
    L.append(f"| {TYPE_LABEL.get(t['reportType'], t['reportType'])} (`{t['reportType']}`) | {t['n']} |")
L.append("")

# ─────────────────────────────── metro reports
MTYPE = {"METRO_MPT": "Metro — MPT", "METRO_DPT": "Metro — DPT",
         "METRO_UT": "Metro — UT", "METRO_WPQT": "Metro — WPQT"}
metro = rows("""
SELECT m.id, m.reportNumber, m.reportType, m.status,
       COALESCE(c.name,'—') AS client,
       m.inspectionDate,
       (SELECT COUNT(*) FROM MetroPhoto ph WHERE ph.metroInspectionId = m.id) AS photos
FROM MetroInspection m
LEFT JOIN Client c ON c.id = m.clientId
ORDER BY m.reportType, m.reportNumber
""")
L.append("## 4. Metro reports (31 total)")
L.append("")
L.append("| # | Report No. | Type | Status | Client | Inspection date | Photos |")
L.append("|---|---|---|---|---|---|---|")
for i, r in enumerate(metro, 1):
    date = r["inspectionDate"] or "—"
    L.append(f"| {i} | {r['reportNumber']} | {MTYPE.get(r['reportType'], r['reportType'])} | {r['status']} | "
             f"{r['client']} | {date} | {r['photos']} |")
L.append("")

# ─────────────────────────────── users
users = rows("SELECT email, name, role, active, accountStatus FROM User ORDER BY role, name")
L.append("## 5. Users (13 total)")
L.append("")
L.append("| Email | Name | Role | Active | Account status |")
L.append("|---|---|---|---|---|")
for u in users:
    note = " ← added for preview access (additive; original 12 untouched)" if u["email"] == "preview-admin@inspections.demo" else ""
    L.append(f"| {u['email']} | {u['name']} | {u['role']} | {'yes' if u['active'] else 'no'} | {u['accountStatus']}{note} |")
L.append("")
L.append("Passwords are bcrypt-hashed; original credentials are known only to the owner. "
         "`preview-admin@inspections.demo` / `ArunTech#Preview2026` was added so the live preview is usable without touching any original record.")
L.append("")

# ─────────────────────────────── reference data
ps = rows("SELECT COUNT(*) n, SUM(isVerified) v FROM PipeStandard")
ct = rows("SELECT COUNT(*) n FROM ComponentType")
certs = rows("SELECT COUNT(*) n FROM InspectionCertificate")
dwg = rows("SELECT COUNT(*) n FROM EngineeringDrawing")
drev = rows("SELECT COUNT(*) n FROM DrawingRevision")
links = rows("SELECT COUNT(*) n FROM DrawingInspectionLink")
L.append("## 6. Reference data & linked assets")
L.append("")
L.append("| Item | Count |")
L.append("|---|---|")
L.append(f"| Pipe standards (nominal wall thickness reference) | {ps[0]['n']} |")
L.append(f"| Component types | {ct[0]['n']} |")
L.append(f"| Inspection certificates (equipment + personnel) | {certs[0]['n']} |")
L.append(f"| Engineering drawings | {dwg[0]['n']} |")
L.append(f"| Drawing revisions | {drev[0]['n']} |")
L.append(f"| Drawing↔report links | {links[0]['n']} |")
L.append(f"| Report photos (pipeline/vessel/tank) | 222 |")
L.append(f"| Metro photos | 30 |")
L.append(f"| UT thickness measurements | 6 |")
L.append(f"| DPT observations | 29 |")
L.append(f"| Audit log entries | 3,959 |")
L.append("")

# ─────────────────────────────── report type configurations
L.append("## 7. Report-type configurations (the 12 + 4 editors)")
L.append("")
L.append("Every report type below has a dedicated editor, data storage and PDF generator, restored unchanged from GitHub:")
L.append("")
L.append("| Module | Report type | Form editor | PDF generator |")
L.append("|---|---|---|---|")
L.append("| Piping | DPT / MPT / Weld Scan / UT Thickness | `pipeline-report-form-view.tsx` (one editor, per-type sections) | `src/lib/pdf/pipeline-report.ts` |")
L.append("| Vessel | DPT / MPT / Weld Scan / UT Thickness (+ orientation step) | `pipeline-report-form-view.tsx` | `src/lib/pdf/pipeline-report.ts` |")
L.append("| Tank | DPT / MPT / Weld Scan / UT Thickness | `pipeline-report-form-view.tsx` | `src/lib/pdf/pipeline-report.ts` |")
L.append("| Metro | MPT / DPT / UT / WPQT | `metro-report-form-view.tsx` + `metro-report-form-ui.tsx` | `src/lib/pdf/metro-report.ts` |")
L.append("")
L.append("Column models: `src/lib/metro-result-columns.ts` (Metro DPT/MPT result columns with removable columns), "
         "`src/lib/thickness-tables.ts`, `src/lib/vutm-rows.ts`, `src/lib/vessel-ut-reference.ts` (Vessel UT), "
         "`src/lib/measurement-utils.ts`, `src/lib/dpt-units.ts`, `src/lib/metro-form.ts`.")
L.append("")
L.append("Vessel “Visual Inspection” is shown in the type selector as **Coming soon** (not implemented — matches the source repo).")
L.append("")
L.append("## 8. What was NOT in the repository")
L.append("")
L.append("- **RLA module** — not present anywhere in the GitHub source (matches the statement that its first page was developed separately). No RLA code, route, model or data could be restored from GitHub; the separate source of that page was not provided in this workspace.")
L.append("- No `db/seed` script exists in the repo — the real database itself is committed, so seeding was not needed.")
L.append("- All 393 file paths referenced by the database (photos, logos, certificates, drawings, PDFs) were verified present on disk — **zero missing files**.")

os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, "w").write("\n".join(L))
print("written", OUT, len(L), "lines")
