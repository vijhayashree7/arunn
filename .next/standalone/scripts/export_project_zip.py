#!/usr/bin/env python3
"""Export the complete ArunTech application as a distributable ZIP.

Includes: all source, config, prisma (schema+migrations), the shipped SQLite
database, storage assets (photos, drawings, certificates, logos, pdfs, rla),
docs, scripts, tests.
Excludes: node_modules, .next, .git, download/, upload/, skills/,
.zscripts/, tool-results/, .prepull-backup-*, Heap snapshots, dev.log,
tsconfig.tsbuildinfo, and the real .env (only .env.example ships).
Every entry is written under a top-level `ArunTech/` folder.
"""
import os
import sys
import zipfile

ROOT = "/home/z/my-project"
OUT = os.path.join(ROOT, "download", "ArunTech_Complete_Application_Latest.zip")
PREFIX = "ArunTech"

EXCLUDE_DIRS = {
    "node_modules", ".next", ".git", "download", "upload", "skills",
    ".zscripts", "tool-results", ".prepull-backup-20261205T114903",
    ".turbo", ".vercel",
}
EXCLUDE_FILES = {".env", "dev.log", "tsconfig.tsbuildinfo"}


def excluded_file(name: str) -> bool:
    if name in EXCLUDE_FILES:
        return True
    if name.startswith("Heap.") and name.endswith(".heapsnapshot"):
        return True
    return False


def main() -> None:
    files: list[str] = []
    dirs: set[str] = set()
    for dirpath, dirnames, filenames in os.walk(ROOT):
        rel = os.path.relpath(dirpath, ROOT)
        # prune excluded directories in-place
        dirnames[:] = [d for d in dirnames
                       if d not in EXCLUDE_DIRS and not excluded_file(d)]
        if rel != ".":
            dirs.add(rel)
        for fn in sorted(filenames):
            if excluded_file(fn):
                continue
            files.append(os.path.normpath(os.path.join(rel, fn)) if rel != "." else fn)

    files.sort()
    total_raw = 0
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        # explicit directory entries (keeps empty dirs like db/backups intact)
        for d in sorted(dirs):
            arc = f"{PREFIX}/{d}/"
            info = zipfile.ZipInfo(arc, date_time=(2026, 12, 8, 6, 0, 0))
            info.external_attr = (0o755 << 16) | 0x10  # drwxr-xr-x + MS-DOS dir flag
            zf.writestr(info, b"")
        for rel in files:
            src = os.path.join(ROOT, rel)
            arc = f"{PREFIX}/{rel}"
            zf.write(src, arc)
            total_raw += os.path.getsize(src)

    size = os.path.getsize(OUT)
    with zipfile.ZipFile(OUT) as zf:
        names = zf.namelist()
        n_files = sum(1 for n in names if not n.endswith("/"))
        n_dirs = sum(1 for n in names if n.endswith("/"))
    print(f"staged files: {len(files)}  dirs: {len(dirs)}  raw bytes: {total_raw:,}")
    print(f"zip entries : {n_files} files, {n_dirs} dirs")
    print(f"zip size    : {size:,} bytes ({size / 1024 / 1024:.1f} MB)")
    assert n_files == len(files), "entry count mismatch"
    print("EXPORT OK")


if __name__ == "__main__":
    sys.exit(main())
