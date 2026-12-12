#!/usr/bin/env python3
"""Remove DEMO clients + demo plants from the Arun Tech app.

Deletion set (identified by explicit markers only — no uncertain records):
  - 4 demo-flagged clients (isDemo=1): AcidChem Industries Pvt Ltd (DEMO),
    COROMANDEL INTERNATIONAL LIMITED (isDemo=1 + 'DEMO DATA' notes + 16
    '(DEMO — rename)' seeded plants incl. 'Ennore Fertilizer Unit (DEMO)'),
    Greenfield Water Solutions (DEMO), Western Petrochem Ltd (DEMO)
  - 4 test-artifact clients (isDemo=0, industries literally mark them):
    Clean Flow Co (E2E Clean), Logo Test Industries (E2E Testing),
    Preview Verify Co (QA Verification), User Flow Co (E2E User Flow)
  - 26 plants under those demo clients (incl. all '(DEMO)'/'(DEMO — rename)'
    entries) + 14 equipment rows (all owned by demo clients)
  - 3 orphaned test-client logo files (git-recoverable, commit a0d5e0c)

Untouched: 53 genuine clients, their 58 plants, logo library, company logo,
users, audit log, report tables (already empty), all code/functionality.
"""
import sqlite3, os, shutil, datetime, re

DB = "/home/z/my-project/db/custom.db"
LOGOS = "/home/z/my-project/storage/logos"

# 1) safety backup
stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
bak = f"/home/z/my-project/download/custom.db.pre-demo-cleanup-{stamp}"
shutil.copy2(DB, bak)
print(f"backup: {bak} ({os.path.getsize(bak)} bytes)")

con = sqlite3.connect(DB)
con.row_factory = sqlite3.Row

# 2) resolve the deletion set by explicit markers (re-check inside the script)
demo_clients = [r["id"] for r in con.execute("SELECT id FROM Client WHERE isDemo=1")]
test_clients = [r["id"] for r in con.execute(
    "SELECT id FROM Client WHERE isDemo=0 AND (industry LIKE '%E2E%' OR industry LIKE '%QA Verification%')")]
delete_ids = demo_clients + test_clients
print(f"\ndeleting {len(demo_clients)} demo-flagged + {len(test_clients)} test-artifact clients")

plants_del = [r["name"] for r in con.execute(
    f"SELECT name FROM Plant WHERE clientId IN ({','.join('?'*len(delete_ids))}) ORDER BY name", delete_ids)]
eq_del = con.execute(
    f"SELECT COUNT(*) FROM Equipment WHERE plantId IN (SELECT id FROM Plant WHERE clientId IN ({','.join('?'*len(delete_ids))}))",
    delete_ids).fetchone()[0]
print(f"plants to delete: {len(plants_del)} | equipment to delete: {eq_del}")
for n in plants_del:
    print(f"  - {n}")

# safety assertion: no demo-marked plant belongs to a surviving client
leak = con.execute(
    "SELECT COUNT(*) FROM Plant WHERE isDemo=1 AND clientId NOT IN ({})".format(",".join("?"*len(delete_ids))),
    delete_ids).fetchone()[0]
assert leak == 0, f"ABORT: {leak} demo plants belong to surviving clients!"
# safety assertion: reports must stay empty; if any exist, abort (they'd reference clients)
assert con.execute("SELECT COUNT(*) FROM PipelineInspection").fetchone()[0] == 0, "ABORT: reports exist!"

# 3) delete: equipment -> plants -> clients
q = ",".join("?" * len(delete_ids))
plant_ids = [r["id"] for r in con.execute(f"SELECT id FROM Plant WHERE clientId IN ({q})", delete_ids)]
pq = ",".join("?" * len(plant_ids))
con.execute(f"DELETE FROM Equipment WHERE plantId IN ({pq})", plant_ids)
con.execute(f"DELETE FROM Plant WHERE clientId IN ({q})", delete_ids)
con.execute(f"DELETE FROM Client WHERE id IN ({q})", delete_ids)
con.commit()

# 4) remove orphaned test-client logo files (uploaded logos of deleted test clients)
removed_files = []
surviving_ids = {r["id"] for r in con.execute("SELECT id FROM Client")}
for f in os.listdir(LOGOS):
    m = re.match(r"^client_(c\w+)\.(png|jpg|jpeg|webp|gif)$", f)
    if m and m.group(1) not in surviving_ids:
        os.remove(os.path.join(LOGOS, f))
        removed_files.append(f)
print(f"\norphaned test logo files removed: {removed_files}")

# 5) verification
print("\n== post-cleanup verification ==")
print("clients:", con.execute("SELECT COUNT(*) FROM Client").fetchone()[0])
print("plants:", con.execute("SELECT COUNT(*) FROM Plant").fetchone()[0])
print("equipment:", con.execute("SELECT COUNT(*) FROM Equipment").fetchone()[0])
print("demo-flagged clients left:", con.execute("SELECT COUNT(*) FROM Client WHERE isDemo=1").fetchone()[0])
print("demo-marked plants left:", con.execute(
    "SELECT COUNT(*) FROM Plant WHERE isDemo=1 OR UPPER(name) LIKE '%DEMO%'").fetchone()[0])
print("clients with DEMO/test markers left:", con.execute(
    "SELECT COUNT(*) FROM Client WHERE UPPER(name) LIKE '%DEMO%' OR industry LIKE '%E2E%' OR industry LIKE '%QA Verification%'").fetchone()[0])
print("integrity:", con.execute("PRAGMA integrity_check").fetchone()[0])
print("FK violations:", len(con.execute("PRAGMA foreign_key_check").fetchall()))
print("\n== remaining 53 genuine clients ==")
for i, r in enumerate(con.execute("SELECT name FROM Client ORDER BY name COLLATE NOCASE"), 1):
    print(f"{i:2d}. {r['name']}")
print("\nlogo library files:", len(os.listdir(os.path.join(LOGOS, 'clients'))))
print("company logo present:", os.path.exists(os.path.join(LOGOS, "service-company.png")))
con.close()
print("\nDONE — demo cleanup complete.")
