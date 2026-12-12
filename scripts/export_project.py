#!/usr/bin/env python3
"""Export the complete ArunTech application workspace to
download/ArunTech_Complete_Application_Latest.zip

Rules:
- Everything in the project root is included EXCEPT the documented
  non-application exclusions (dependency/cache/VCS/build artifacts, sandbox
  tooling dirs, logs, debug dumps, machine-specific .env).
- db/custom.db is exported through the SQLite backup API (consistent
  snapshot even while the dev server is running) — the live file itself is
  never modified.
- docs/CHANGES-export.md (round-by-round change log) is copied into the ZIP.
- Produces a full file inventory at download/Export_Inventory.txt and
  validates the archive (CRC test, 1:1 namelist vs source tree, key files,
  report implementations, extraction test, database readability).
"""
import os, sys, sqlite3, zipfile, time, tempfile, shutil, fnmatch

ROOT = "/home/z/my-project"
OUT = os.path.join(ROOT, "download", "ArunTech_Complete_Application_Latest.zip")
INVENTORY = os.path.join(ROOT, "download", "Export_Inventory.txt")
SNAPSHOT = os.path.join(ROOT, ".export-staging-custom.db")

# ── exclusions ──────────────────────────────────────────────────────────
EXCLUDED_DIRS = {
    "node_modules",       # dependency tree — reinstall via npm install
    ".next",              # build cache
    ".git",               # VCS history (721 MB; repository exists on GitHub)
    "download",           # delivery artifacts (this ZIP must not include itself)
    "skills",             # Z.ai agent skill definitions (tooling, not app)
    ".zscripts",          # sandbox boot/watchdog scripts
    "tool-results",       # sandbox harness outputs
    "examples",           # template leftovers (websocket demo, type errors)
    "mini-services",      # sandbox pglite bridge (unused — app is SQLite)
    "tests",              # sandbox container build scripts
    "out",                # scripts/out — regenerable test-output PDFs
}
EXCLUDED_FILES = {
    "dev.log", "server.log", "nohup.out", "tsconfig.tsbuildinfo", ".env",
    ".DS_Store", "Thumbs.db",
}
EXCLUDED_PATTERNS = ["Heap.*.heapsnapshot", "*.log", ".export-staging-custom.db"]

# ── 1. consistent DB snapshot ───────────────────────────────────────────
src_db = os.path.join(ROOT, "db", "custom.db")
if os.path.exists(SNAPSHOT):
    os.remove(SNAPSHOT)
con = sqlite3.connect(src_db)
dst = sqlite3.connect(SNAPSHOT)
con.backup(dst)          # online backup — consistent, read-only on source
dst.close()
con.close()
print("DB snapshot taken:", os.path.getsize(SNAPSHOT), "bytes")

def excluded(rel):
    parts = rel.split("/")
    for p in parts[:-1]:
        if p in EXCLUDED_DIRS:
            return True
    base = parts[-1]
    if base in EXCLUDED_FILES:
        return True
    for pat in EXCLUDED_PATTERNS:
        if fnmatch.fnmatch(base, pat):
            return True
    return False

# ── 2. walk the tree ────────────────────────────────────────────────────
files = []           # (abs_path, zip_name)
for dirpath, dirnames, filenames in os.walk(ROOT):
    dirnames[:] = [d for d in dirnames if d not in EXCLUDED_DIRS]
    for name in sorted(filenames):
        abs_path = os.path.join(dirpath, name)
        rel = os.path.relpath(abs_path, ROOT)
        if excluded(rel):
            continue
        files.append((abs_path, rel.replace(os.sep, "/")))
files.sort(key=lambda t: t[1])
print(f"source files to include: {len(files)}")

def read_file(abs_path, zip_name):
    if zip_name == "db/custom.db":
        with open(SNAPSHOT, "rb") as f:
            return f.read()
    with open(abs_path, "rb") as f:
        return f.read()

# ── 3. write the ZIP ────────────────────────────────────────────────────
t0 = time.time()
with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
    for abs_path, zip_name in files:
        try:
            data = read_file(abs_path, zip_name)
        except Exception as e:
            print(f"!! READ FAILED {zip_name}: {e}")
            continue
        info = zipfile.ZipInfo(zip_name, date_time=time.localtime(time.time())[:6])
        info.compress_type = zipfile.ZIP_DEFLATED
        info.external_attr = (0o755 if zip_name.endswith((".sh", ".py")) else 0o644) << 16
        z.writestr(info, data)
    # change log copied from the excluded download/ dir
    changes = os.path.join(ROOT, "download", "CHANGES.md")
    if os.path.exists(changes):
        z.write(changes, "docs/CHANGES-export.md")
size = os.path.getsize(OUT)
print(f"ZIP written in {time.time()-t0:.1f}s: {size/1024/1024:.1f} MB")

# ── 4. validation ───────────────────────────────────────────────────────
print("\n═══ VALIDATION ═══")
fails = []
with zipfile.ZipFile(OUT) as z:
    bad = z.testzip()
    print(f"1. CRC integrity test: {'FAILED at ' + bad if bad else 'OK'}")
    if bad: fails.append("crc")

    names = set(z.namelist())
    src_names = set(n for _, n in files) | {"docs/CHANGES-export.md"}
    missing_in_zip = src_names - names
    extra_in_zip = names - src_names
    print(f"2. namelist vs source tree: zip={len(names)} source={len(src_names)} "
          f"missing={len(missing_in_zip)} extra={len(extra_in_zip)}")
    if missing_in_zip: fails.append("missing:" + ",".join(list(missing_in_zip)[:5]))

    key_files = ["package.json", "package-lock.json", "bun.lock", "tsconfig.json",
                 "next.config.ts", "tailwind.config.ts", "postcss.config.mjs",
                 "eslint.config.mjs", "components.json", "README.md", ".env.example",
                 "prisma/schema.prisma", "db/custom.db", ".gitignore", "Caddyfile",
                 "src/app/layout.tsx", "src/lib/db.ts", "src/lib/auth.ts",
                 "src/components/views/pipeline-report-form-view.tsx",
                 "src/components/views/rla-report-form-view.tsx",
                 "src/components/views/metro-report-form-view.tsx",
                 "src/lib/pdf/pipeline-report.ts", "src/lib/pdf/metro-report.ts",
                 "src/lib/pdf/rla-report.ts", "docs/CHANGES-export.md"]
    absent = [k for k in key_files if k not in names]
    print(f"3. key files present: {len(key_files) - len(absent)}/{len(key_files)}"
          + (f" MISSING: {absent}" if absent else ""))
    if absent: fails.append("keyfiles")

    # report implementations from the ZIP itself
    cat = z.read("src/components/views/pipeline-report-form-view.tsx").decode("utf-8", "ignore")
    types = ["PIPELINE_THICKNESS", "PIPELINE_VISUAL", "PIPELINE_CONDITION",
             "PIPELINE_DPT", "PIPELINE_MPT", "PIPELINE_WELD_SCAN",
             "VESSEL_DPT", "VESSEL_MPT", "VESSEL_WELD_SCAN", "VESSEL_UTM",
             "VESSEL_VISUAL", "TANK_DPT", "TANK_MPT", "TANK_WELD_SCAN", "TANK_UTM"]
    present = [t for t in types if f"{t}: {{" in cat]
    print(f"4. report type implementations in catalog: {len(present)}/{len(types)}")
    if len(present) != len(types): fails.append("reporttypes")

    # storage assets inside the ZIP
    storage_files = [n for n in names if n.startswith("storage/") and not n.endswith("/")]
    photos = [n for n in storage_files if n.startswith("storage/photos/")]
    drawings = [n for n in storage_files if n.startswith("storage/drawings/")]
    certs = [n for n in storage_files if n.startswith("storage/certificates/")]
    logos = [n for n in storage_files if n.startswith("storage/logos/")]
    rla = [n for n in storage_files if n.startswith("storage/rla/")]
    print(f"5. storage assets in ZIP: total={len(storage_files)} photos={len(photos)} "
          f"drawings={len(drawings)} certificates={len(certs)} logos={len(logos)} rla={len(rla)}")
    disk_storage = sum(len(fs_ := []) or 0 for _ in [0])  # placeholder
    disk_storage = 0
    for dp, dn, fn in os.walk(os.path.join(ROOT, "storage")):
        disk_storage += len(fn)
    if len(storage_files) != disk_storage:
        fails.append(f"storage mismatch zip={len(storage_files)} disk={disk_storage}")
    print(f"   storage files on disk: {disk_storage} → {'MATCH' if len(storage_files) == disk_storage else 'MISMATCH'}")

    # extraction test + DB readability
    verify_dir = os.path.join(ROOT, ".export-verify")
    if os.path.exists(verify_dir):
        shutil.rmtree(verify_dir)
    z.extractall(verify_dir)
    extracted = 0
    for dp, dn, fn in os.walk(verify_dir):
        extracted += len(fn)
    print(f"6. extraction test: {extracted} files extracted → {'OK' if extracted == len(names) else 'MISMATCH'}")
    if extracted != len(names): fails.append("extract")
    dbx = sqlite3.connect(os.path.join(verify_dir, "db", "custom.db"))
    users = dbx.execute("SELECT COUNT(*) FROM User").fetchone()[0]
    clients = dbx.execute("SELECT COUNT(*) FROM Client").fetchone()[0]
    rla_n = dbx.execute("SELECT COUNT(*) FROM RlaAssessment").fetchone()[0]
    reports = dbx.execute("SELECT COUNT(*) FROM PipelineInspection").fetchone()[0]
    dbx.close()
    print(f"7. extracted DB readable: users={users} clients={clients} "
          f"pipeline-reports={reports} rla-reports={rla_n}")
    if not users or not clients: fails.append("db")

    # the 22 portability refs must be gone in the exported source
    hard = 0
    for n in names:
        if n.startswith("src/") and (n.endswith(".ts") or n.endswith(".tsx")):
            hard += z.read(n).decode("utf-8", "ignore").count('"/home/z/my-project/')
    print(f"8. hard-coded /home/z/my-project literals in exported src: {hard}")
    if hard: fails.append("hardcoded")

# ── 5. inventory ────────────────────────────────────────────────────────
with zipfile.ZipFile(OUT) as z:
    all_names = sorted(z.namelist())
dirs = set()
for n in all_names:
    parts = n.split("/")
    for i in range(1, len(parts)):
        dirs.add("/".join(parts[:i]))
with open(INVENTORY, "w") as f:
    f.write("ArunTech_Complete_Application_Latest.zip — complete file inventory\n")
    f.write(f"generated: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
    f.write(f"files: {len(all_names)}  folders: {len(dirs)}  size: {size} bytes ({size/1024/1024:.1f} MB)\n\n")
    for n in all_names:
        f.write(n + "\n")
print(f"\ninventory written: {INVENTORY} ({len(all_names)} files, {len(dirs)} folders)")

shutil.rmtree(os.path.join(ROOT, ".export-verify"), ignore_errors=True)
os.remove(SNAPSHOT)

print("\n═══ RESULT ═══")
if fails:
    print("VALIDATION FAILURES:", fails)
    sys.exit(1)
print("ALL VALIDATIONS PASSED")
print(f"files: {len(all_names)}  folders: {len(dirs)}  size: {size/1024/1024:.1f} MB")
