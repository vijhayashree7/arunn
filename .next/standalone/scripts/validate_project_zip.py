#!/usr/bin/env python3
"""Validate ArunTech_Complete_Application_Latest.zip against the live project.

1. CRC integrity test of every entry (zipfile.testzip).
2. Diff the ZIP entry list against a fresh walk of the project tree using the
   SAME exclusion rules as the export script (find + zip must agree).
3. Verify required paths exist in the ZIP (schema, migrations, lockfiles,
   storage subdirs, public assets, docs, all report implementations).
4. Write a complete file inventory next to the ZIP.
"""
import os
import sys
import zipfile

ROOT = "/home/z/my-project"
OUT = os.path.join(ROOT, "download", "ArunTech_Complete_Application_Latest.zip")
INVENTORY = os.path.join(ROOT, "download", "ArunTech_File_Inventory.txt")
PREFIX = "ArunTech/"

EXCLUDE_DIRS = {
    "node_modules", ".next", ".git", "download", "upload", "skills",
    ".zscripts", "tool-results", ".prepull-backup-20261205T114903",
    ".turbo", ".vercel",
}
EXCLUDE_FILES = {".env", "dev.log", "tsconfig.tsbuildinfo"}


def excluded_file(name: str) -> bool:
    return (name in EXCLUDE_FILES
            or (name.startswith("Heap.") and name.endswith(".heapsnapshot")))


def expected_files() -> set[str]:
    out: set[str] = set()
    for dirpath, dirnames, filenames in os.walk(ROOT):
        rel = os.path.relpath(dirpath, ROOT)
        dirnames[:] = [d for d in dirnames
                       if d not in EXCLUDE_DIRS and not excluded_file(d)]
        for fn in filenames:
            if excluded_file(fn):
                continue
            out.add(os.path.normpath(os.path.join(rel, fn)) if rel != "." else fn)
    return out


REQUIRED = [
    "package.json", "package-lock.json", "bun.lock", "tsconfig.json",
    "next.config.ts", "tailwind.config.ts", "postcss.config.mjs",
    "eslint.config.mjs", "components.json", "README.md", ".env.example",
    "prisma/schema.prisma", "db/custom.db",
    "storage/photos", "storage/drawings", "storage/certificates",
    "storage/logos", "storage/pdfs", "storage/rla",
    "src/instrumentation.ts", "docs",
]

REPORT_MODULES = [
    # PDF generators actually present in src/lib/pdf (pipeline-report.ts
    # implements the Pipeline, Vessel and Tank NDT reports)
    "pipeline-report.ts", "vbt-report.ts", "metro-report.ts", "rla-report.ts",
]


def main() -> None:
    zf = zipfile.ZipFile(OUT)
    names = zf.namelist()
    zip_files = {n[len(PREFIX):] for n in names
                 if not n.endswith("/") and n.startswith(PREFIX)}

    # 1. integrity — CRC test every entry
    bad = zf.testzip()
    assert bad is None, f"CRC FAILED at {bad}"
    print(f"PASS zip integrity: all {len(names)} entries CRC OK")

    # 2. diff vs live tree
    exp = expected_files()
    missing = sorted(exp - zip_files)
    extra = sorted(zip_files - exp)
    print(f"PASS diff: expected {len(exp)} files, in zip {len(zip_files)}, "
          f"missing {len(missing)}, extra {len(extra)}")
    for m in missing[:10]:
        print("  MISSING:", m)
    for e in extra[:10]:
        print("  EXTRA:", e)
    assert not missing, "files in the project are absent from the zip"
    assert not extra, "zip contains files not in the project"

    # 3. required paths
    tops = {n[len(PREFIX):].rstrip("/") for n in names}
    for r in REQUIRED:
        assert r in tops or f"{r}/" in {t + "/" for t in tops}, f"required path absent: {r}"
    print(f"PASS required paths: all {len(REQUIRED)} present (config, schema, db, storage dirs)")

    # 4. report implementations: every generator + every editor view shipped
    pdfs = sorted(n for n in zip_files if n.startswith("src/lib/pdf/"))
    for m in REPORT_MODULES:
        assert f"src/lib/pdf/{m}" in zip_files, f"report implementation absent: {m}"
    assert "src/lib/report-frontpage.ts" in zip_files, "report-frontpage.ts absent"
    views = sorted(n for n in zip_files if n.startswith("src/components/views/")
                   and n.endswith(".tsx"))
    print(f"PASS report implementations: {len(pdfs)} PDF generator files "
          f"({', '.join(m.replace('.ts','') for m in REPORT_MODULES)}); "
          f"{len(views)} editor/list views, including:")
    for v in views:
        if any(k in v for k in ("pipeline", "vessel", "tank", "metro", "rla", "vbt")):
            print(f"    {v.split('/', 3)[-1]}")

    # 5. write the inventory
    infos = zf.infolist()
    with open(INVENTORY, "w", encoding="utf-8") as f:
        f.write("ArunTech_Complete_Application_Latest.zip — complete inventory\n")
        f.write(f"entries: {len(names)} ({sum(1 for n in names if not n.endswith('/'))} files, "
                f"{sum(1 for n in names if n.endswith('/'))} folders)\n")
        f.write(f"zip size: {os.path.getsize(OUT):,} bytes\n\n")
        for i in infos:
            f.write(f"{i.file_size:>12,}  {i.filename}\n")
    print(f"PASS inventory written: {INVENTORY}")

    # per-top-level summary
    from collections import Counter
    c = Counter()
    for n in zip_files:
        top = n.split("/", 1)[0]
        c[top] += 1
    print("PASS per-folder file counts:", dict(sorted(c.items(), key=lambda kv: -kv[1])))
    print("VALIDATION OK")


if __name__ == "__main__":
    sys.exit(main())
