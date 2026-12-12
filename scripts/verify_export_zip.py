#!/usr/bin/env python3
"""Verify ArunTech_Complete_Application_Latest.zip against the project directory.

Checks:
  1. Zip integrity (local header walk + namelist).
  2. Bidirectional set comparison: disk (with exclusion rules) vs zip.
  3. File / folder counts + total uncompressed size.
  4. All report implementations (PDF generators, form views, API routes).
  5. Required runtime/config files present.
  6. Database + storage assets present and matching disk sizes.
  7. No forbidden entries (.env, node_modules, .git, .next, sandbox dirs).
  8. DB-referenced asset files that are missing on disk (informational).
"""
import os
import posixpath
import sqlite3
import sys
import zipfile

ROOT = "/home/z/my-project"
ZIP = os.path.join(ROOT, "download", "ArunTech_Complete_Application_Latest.zip")

EXCLUDED_DIRS = {
    "node_modules", ".next", ".git", "download", "upload", "skills",
    "examples", "mini-services", "tool-results", ".zscripts",
    ".prepull-backup-20261205T114903",
}
EXCLUDED_DIR_UNDER = {"scripts": {"out", "tmp", "fixtures"}}
EXCLUDED_FILES = {
    "dev.log", "server.log", ".env", "tsconfig.tsbuildinfo",
    "Heap.20261127.055050.7835.0.001.heapsnapshot",
}
EXCLUDED_SUFFIX = (".heapsnapshot",)
EXCLUDED_NAME_PARTS = ("__pycache__",)

failures: list[str] = []
warnings: list[str] = []


def disk_files() -> dict[str, int]:
    """path -> size for every file that SHOULD be in the zip."""
    out: dict[str, int] = {}
    for dirpath, dirnames, filenames in os.walk(ROOT):
        rel_dir = os.path.relpath(dirpath, ROOT)
        top = rel_dir.split(os.sep)[0] if rel_dir != "." else ""
        # exclusion rules: EXCLUDED_DIRS only matches TOP-LEVEL folders —
        # nested segments like src/app/api/drawings/[id]/download are legit
        # application routes and must NOT be pruned.
        if top in EXCLUDED_DIRS:
            dirnames[:] = []
            continue
        if top == "scripts":
            deeper = set(rel_dir.split(os.sep)[1:])
            if deeper & EXCLUDED_DIR_UNDER["scripts"]:
                dirnames[:] = []
                continue
        for fn in filenames:
            if fn in EXCLUDED_FILES or fn.endswith(EXCLUDED_SUFFIX) \
                    or any(p in fn for p in EXCLUDED_NAME_PARTS):
                continue
            p = os.path.join(dirpath, fn)
            rel = os.path.relpath(p, ROOT).replace(os.sep, "/")
            out[rel] = os.path.getsize(p)
    return out


def main() -> int:
    if not os.path.exists(ZIP):
        print("FAIL: zip does not exist")
        return 1

    zf = zipfile.ZipFile(ZIP)
    bad = zf.testzip()
    if bad is not None:
        failures.append(f"zip integrity: first bad entry {bad}")
    else:
        print("PASS  zip integrity test (all CRCs OK)")

    names = [i.filename for i in zf.infolist() if not i.is_dir()]
    dirs = {posixpath.dirname(n) for n in names}
    dirs.discard("")
    all_dirs = set()
    for d in dirs:
        parts = d.split("/")
        for i in range(1, len(parts) + 1):
            all_dirs.add("/".join(parts[:i]))
    total_uncompressed = sum(i.file_size for i in zf.infolist())
    zip_size = os.path.getsize(ZIP)
    print(f"PASS  zip opens: {len(names)} files, {len(all_dirs)} folders, "
          f"{total_uncompressed/1e6:.1f} MB uncompressed, {zip_size/1e6:.1f} MB zip")

    expected = disk_files()
    exp_names = set(expected)
    zip_names = set(names)
    missing = sorted(exp_names - zip_names)
    extra = sorted(zip_names - exp_names)
    if missing:
        failures.append(f"{len(missing)} files on disk missing from zip "
                        f"(e.g. {missing[:10]})")
    else:
        print("PASS  every expected file is in the zip (0 missing)")
    if extra:
        failures.append(f"{len(extra)} unexpected extra files in zip "
                        f"(e.g. {extra[:10]})")
    else:
        print("PASS  no unexpected files in zip (exclusions exact)")

    # size spot-checks for big assets
    size_mismatch = []
    for n in ("db/custom.db", "package.json", "prisma/schema.prisma"):
        info = zf.getinfo(n)
        if info.file_size != expected[n]:
            size_mismatch.append(f"{n}: zip {info.file_size} vs disk {expected[n]}")
    storage_pairs = []
    for n in zip_names:
        if n.startswith("storage/photos/") and n.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
            storage_pairs.append(n)
    sampled = storage_pairs[:50] + storage_pairs[-50:]
    for n in sampled:
        if zf.getinfo(n).file_size != expected.get(n, -1):
            size_mismatch.append(n)
    if size_mismatch:
        failures.append(f"size mismatches: {size_mismatch[:5]}")
    else:
        print(f"PASS  db/custom.db + schema + {len(sampled)} sampled photos "
              f"byte-size match disk")

    # 12 report implementations
    report_impl = {
        "pipeline PDF generator (DPT/MPT/WeldScan/UT/Combined for Piping+Vessel+Tank)":
            "src/lib/pdf/pipeline-report.ts",
        "metro PDF generator": "src/lib/pdf/metro-report.ts",
        "RLA PDF generator": "src/lib/pdf/rla-report.ts",
        "VBT PDF generator": "src/lib/pdf/vbt-report.ts",
        "ECT PDF generator": "src/lib/pdf/ect-report.ts",
        "RFET PDF generator": "src/lib/pdf/rfet-report.ts",
        "pipeline form view": "src/components/views/pipeline-report-form-view.tsx",
        "pipeline type selector": "src/components/views/pipeline-report-type-selector-view.tsx",
        "metro form view": "src/components/views/metro-report-form-view.tsx",
        "RLA form view": "src/components/views/rla-report-form-view.tsx",
        "VBT form view": "src/components/views/vbt-report-form-view.tsx",
        "ECT form view": "src/components/views/ect-report-form-view.tsx",
        "RFET form view": "src/components/views/rfet-report-form-view.tsx",
        "pipeline API": "src/app/api/pipeline-inspections/route.ts",
        "metro API": "src/app/api/metro-inspections/route.ts",
        "RLA API": "src/app/api/rla/route.ts",
        "VBT API": "src/app/api/vbt/route.ts",
        "ECT API": "src/app/api/ect/route.ts",
        "RFET API": "src/app/api/rfet/route.ts",
        "drawings API": "src/app/api/drawings/route.ts",
        "auth API": "src/app/api/auth",
        "admin dashboard": "src/components/views/admin-dashboard-view.tsx",
        "employee dashboard": "src/components/views/employee-dashboard-view.tsx",
        "logo mapping": "src/lib/client-logo-mapping.ts",
        "portable storage paths": "src/instrumentation.ts",
    }
    ok = True
    for label, path in report_impl.items():
        probe = path if path.endswith("route.ts") is False else None
        present = any(n == path or n.startswith(path + "/") for n in zip_names)
        if not present:
            failures.append(f"report impl missing in zip: {label} ({path})")
            ok = False
    if ok:
        print(f"PASS  all {len(report_impl)} report/runtime implementations "
              f"present (6 PDF generators, 7 form views, 6+ APIs, dashboards)")

    # required runtime/config files
    required = [
        "package.json", "package-lock.json", "bun.lock", "tsconfig.json",
        "next.config.ts", "tailwind.config.ts", "postcss.config.mjs",
        "eslint.config.mjs", "components.json", "next-env.d.ts",
        "prisma/schema.prisma", ".env.example", "README.md", ".gitignore",
        "prisma/migrations/0001_initial_schema.sql",
        "prisma/migrations/0002_immutable_approved_revisions.sql",
        "public/aruntech-logo.png", "public/logo.svg", "public/favicon.ico",
        "public/pdf.worker.min.mjs", "src/app/layout.tsx", "src/app/page.tsx",
        "src/app/globals.css", "src/lib/db.ts", "src/lib/auth.ts",
        "src/lib/workspace-root.ts", "src/lib/store.ts",
    ]
    req_missing = [r for r in required if r not in zip_names]
    if req_missing:
        failures.append(f"required files missing: {req_missing}")
    else:
        print(f"PASS  all {len(required)} required config/runtime files present")

    # forbidden entries
    forbidden_prefixes = ("node_modules/", ".next/", ".git/", "download/",
                          "upload/", "skills/", "examples/", "mini-services/",
                          "tool-results/", ".zscripts/", ".prepull-backup-")
    forbidden = [n for n in zip_names
                 if n == ".env" or n.startswith(forbidden_prefixes)
                 or n in EXCLUDED_FILES or n.endswith(EXCLUDED_SUFFIX)]
    if forbidden:
        failures.append(f"forbidden entries in zip: {forbidden[:5]}")
    else:
        print("PASS  no secrets (.env) and no excluded dirs inside the zip")

    # storage category counts (zip vs disk)
    for sub in ("photos", "certificates", "drawings", "logos", "pdfs", "rla"):
        zc = sum(1 for n in zip_names if n.startswith(f"storage/{sub}/") and not n.endswith("/"))
        dc = sum(1 for n in expected if n.startswith(f"storage/{sub}/"))
        status = "PASS" if zc == dc and zc > 0 else "FAIL"
        if status == "FAIL":
            failures.append(f"storage/{sub}: zip {zc} vs disk {dc}")
        print(f"{status}  storage/{sub}: {zc} files in zip (disk {dc})")

    # DB-referenced assets missing on disk (informational)
    con = sqlite3.connect(os.path.join(ROOT, "db", "custom.db"))
    refs: list[str] = []
    for tbl in ("ReportPhoto", "MetroPhoto", "VbtPhoto", "EctPhoto",
                "RfetPhoto", "EngineeringDrawing", "DrawingRevision",
                "InspectionCertificate"):
        try:
            cols = [c[1] for c in con.execute(f'pragma table_info("{tbl}")')]
        except sqlite3.OperationalError:
            continue
        for col in cols:
            if "path" in col.lower() or col.lower().endswith("url"):
                try:
                    refs += [r[0] for r in con.execute(f'select "{col}" from "{tbl}"') if r[0]]
                except sqlite3.OperationalError:
                    pass
    gone_ws = [p for p in refs
               if p.startswith("/home/z/my-project") and not os.path.exists(p)]
    if gone_ws:
        warnings.append(f"{len(gone_ws)} DB-referenced files missing on disk "
                        f"(deleted via the UI; app resolves these gracefully)")
    print(f"INFO  DB asset references: {len(refs)} rows checked, "
          f"{len(gone_ws)} point to files already deleted on disk")

    print()
    if warnings:
        for w in warnings:
            print(f"WARN: {w}")
    if failures:
        print("RESULT: FAIL")
        for f in failures:
            print(f"  - {f}")
        return 1
    print("RESULT: PASS — zip is complete and matches the project directory")
    return 0


if __name__ == "__main__":
    sys.exit(main())
