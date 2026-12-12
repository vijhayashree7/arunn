#!/usr/bin/env python3
"""
Dummy/test data cleanup for the Arun Tech Inspection Report System.

Strategy:
  - Full DB backup first (to download/, user-visible).
  - ONE SQLite transaction (BEGIN IMMEDIATE), foreign_keys ON.
  - Explicit child-first deletion order (no reliance on cascades).
  - Per-table expected-count assertions: if ANY table's actual row count
    differs from what inspection measured, ROLLBACK and abort unchanged.
  - Preserve: admin User, PipeStandard, ComponentType, storage/logos/.
  - Report-artifact files (photos/pdfs/certificates/drawings) deleted after commit.
"""
import sqlite3, shutil, os, sys, glob
from datetime import datetime

DB = "/home/z/my-project/db/custom.db"
ts = datetime.now().strftime("%Y%m%d-%H%M%S")
BACKUP = f"/home/z/my-project/download/custom.db.backup-{ts}"

ADMIN_EMAIL = "admin@inspections.demo"

# (table, expected_count) — child-first order. Counts from inspect_db.py.
DELETE_PLAN = [
    ("ThicknessMeasurement",          48),
    ("VisualInspectionObservation",    3),
    ("DptObservation",                21),
    ("ReportRevision",                 7),
    ("ReportPhoto",                   59),
    ("DrawingInspectionLink",         29),
    ("InspectionCertificate",         22),
    ("PipelineInspection",           251),   # the Reports
    ("DrawingRevision",               35),
    ("EngineeringDrawing",            34),
    ("Inspection",                     3),
    ("Equipment",                     14),
    ("Plant",                         84),
    ("Client",                        61),
    ("AuditLog",                    1634),
]
PRESERVE_TABLES = {"PipeStandard": 80, "ComponentType": 6}

# ── 0. Backup ──────────────────────────────────────────────────────────
os.makedirs(os.path.dirname(BACKUP), exist_ok=True)
shutil.copy2(DB, BACKUP)
print(f"backup written: {BACKUP} ({os.path.getsize(BACKUP)} bytes)")

con = sqlite3.connect(DB, timeout=15)
con.row_factory = sqlite3.Row
cur = con.cursor()
cur.execute("PRAGMA foreign_keys = ON")
cur.execute("PRAGMA busy_timeout = 15000")

# ── 1. Pre-flight: verify every table's actual count matches inspection ─
print("\n== pre-flight count check ==")
abort = False
for t, expected in DELETE_PLAN:
    n = cur.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0]
    ok = "OK" if n == expected else "MISMATCH"
    if n != expected:
        abort = True
    print(f"  {t:32s} expected {expected:5d}  actual {n:5d}  {ok}")
for t, expected in PRESERVE_TABLES.items():
    n = cur.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0]
    if n != expected:
        abort = True
    print(f"  {t:32s} preserve {expected:5d}  actual {n:5d}  {'OK' if n == expected else 'MISMATCH'}")
if abort:
    print("\nABORT: counts changed since inspection — database untouched.")
    con.close(); sys.exit(1)

# ── 2. Identify the admin + users to remove ────────────────────────────
admin = cur.execute("SELECT id, email, name, role FROM User WHERE email = ?", (ADMIN_EMAIL,)).fetchone()
if not admin or admin["role"] != "ADMIN":
    print("ABORT: admin account not found or not ADMIN — database untouched.")
    con.close(); sys.exit(1)
admin_id = admin["id"]
users_all = cur.execute("SELECT id, email, name, role, googleId IS NOT NULL AS has_google FROM User ORDER BY createdAt").fetchall()
remove_users = [u for u in users_all if u["id"] != admin_id]
print(f"\nadmin preserved: {admin['name']} <{admin['email']}> ({admin['role']})")
print("users to remove:")
for u in remove_users:
    print(f"  - {u['name']} <{u['email']}> role={u['role']} google_linked={bool(u['has_google'])}")

# ── 3. Collect artifact file paths BEFORE deleting rows (for logging) ──
file_paths = set()
for sql in [
    "SELECT filePath FROM ReportPhoto WHERE filePath IS NOT NULL",
    "SELECT filePath FROM InspectionCertificate WHERE filePath IS NOT NULL",
    "SELECT pdfPath FROM PipelineInspection WHERE pdfPath IS NOT NULL",
    "SELECT signedPdfPath FROM PipelineInspection WHERE signedPdfPath IS NOT NULL",
    "SELECT primaryPhotoPath FROM PipelineInspection WHERE primaryPhotoPath IS NOT NULL",
    "SELECT pdfPath FROM ReportRevision WHERE pdfPath IS NOT NULL",
    "SELECT filePath FROM DrawingRevision WHERE filePath IS NOT NULL",
    "SELECT previewPath FROM DrawingRevision WHERE previewPath IS NOT NULL",
    "SELECT reportPath FROM Inspection WHERE reportPath IS NOT NULL",
]:
    for r in cur.execute(sql):
        p = r[0]
        if isinstance(p, str) and p.startswith("/home/z/my-project/storage/"):
            file_paths.add(p)
by_dir = {}
for p in file_paths:
    by_dir.setdefault(os.path.dirname(p), []).append(p)
for d, ps in sorted(by_dir.items()):
    print(f"  artifacts in {d}: {len(ps)}")

# ── 4. The transaction ─────────────────────────────────────────────────
print("\n== deleting (single transaction) ==")
try:
    cur.execute("BEGIN IMMEDIATE")
    total = 0
    for t, expected in DELETE_PLAN:
        cur.execute(f'DELETE FROM "{t}"')
        n = cur.rowcount
        total += n
        print(f"  DELETE {t:32s} {n:5d} row(s)")
        if n != expected:
            raise RuntimeError(f"{t}: deleted {n}, expected {expected} — rolling back")
    cur.execute("DELETE FROM User WHERE id != ?", (admin_id,))
    n = cur.rowcount
    print(f"  DELETE {'User (non-admin)':32s} {n:5d} row(s)")
    if n != len(remove_users):
        raise RuntimeError(f"User: deleted {n}, expected {len(remove_users)} — rolling back")
    total += n
    con.commit()
    print(f"  COMMIT — {total} row(s) deleted")
except Exception as e:
    con.rollback()
    print(f"\nROLLBACK: {e}")
    con.close(); sys.exit(1)

# ── 5. Artifact file cleanup (after commit) ────────────────────────────
print("\n== artifact files ==")
removed = 0
for d in ["photos", "pdfs", "certificates", "drawings"]:
    for f in glob.glob(f"/home/z/my-project/storage/{d}/*"):
        if os.path.isfile(f):
            os.remove(f); removed += 1
print(f"  removed {removed} file(s) from storage/{{photos,pdfs,certificates,drawings}}")
logos = glob.glob("/home/z/my-project/storage/logos/*")
print(f"  storage/logos untouched: {len(logos)} file(s) preserved")

# ── 6. Post-verify ─────────────────────────────────────────────────────
print("\n== post-cleanup verification ==")
for t in sorted(set([t for t, _ in DELETE_PLAN]) | PRESERVE_TABLES.keys() | {"User"}):
    n = cur.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0]
    print(f"  {t:32s} {n}")
admin_chk = cur.execute("SELECT email, name, role, active, accountStatus FROM User").fetchall()
for r in admin_chk:
    print(f"  remaining user: {r['name']} <{r['email']}> role={r['role']} active={r['active']} status={r['accountStatus']}")
con.close()
print("\nDONE — cleanup committed.")
