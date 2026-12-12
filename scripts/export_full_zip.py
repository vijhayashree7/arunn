#!/usr/bin/env python3
"""Build the complete, validated ArunTech application ZIP.

- Includes EVERYTHING in the project except runtime/caches/secrets/agent scratch
  (node_modules, .next, .git, download/, upload/, skills/, tool-results/,
  logs, .env, pid files).
- db/custom.db inside the archive is a consistent SQLite snapshot of the live
  database (the dev server keeps running).
- Sources compress; already-compressed media (photos/pdfs) is stored verbatim.
"""
import os
import shutil
import sqlite3
import stat
import sys
import zipfile

ROOT = "/home/z/my-project"
OUT = os.path.join(ROOT, "download", "ArunTech_Complete_Application_Latest.zip")
INVENTORY = os.path.join(ROOT, "scripts", "export_inventory.txt")
PREFIX = "ArunTech"

EXCLUDED_DIRS = {"node_modules", ".next", ".git", "download", "upload", "skills", "tool-results"}
EXCLUDED_FILES = {".env", "dev.log", "npm-install.log", "npm-install-2.log"}
COMPRESS_EXT = {
    ".ts", ".tsx", ".js", ".mjs", ".cjs", ".json", ".md", ".css", ".scss",
    ".html", ".prisma", ".sql", ".txt", ".yml", ".yaml", ".sh", ".xml", ".svg",
    ".csv", ".ini", ".cfg", ".map",
}


def snapshot_db() -> str:
    """Hot backup of the live SQLite DB -> consistent snapshot file."""
    tmp = "/tmp/aruntech-db-snapshot.db"
    src = sqlite3.connect(f"file:{ROOT}/db/custom.db?mode=ro", uri=True)
    dst = sqlite3.connect(tmp)
    src.backup(dst)
    dst.close()
    src.close()
    print("db snapshot ok", flush=True)
    return tmp


def collect() -> list[tuple[str, str]]:
    """Walk the project, return [(abs_path, archive_path), ...] sorted.

    Excluded directories are pruned ONLY at the project root (top level) —
    nested app folders that happen to share a name (e.g.
    src/app/api/.../upload/, .../download/) must NOT be pruned.
    """
    items: list[tuple[str, str]] = []
    for base, dirs, files in os.walk(ROOT):
        rel = os.path.relpath(base, ROOT)
        if rel == ".":
            # Prune excluded top-level directories in-place.
            dirs[:] = [d for d in dirs if d not in EXCLUDED_DIRS]
        for f in sorted(files):
            if f in EXCLUDED_FILES or f.endswith(".pid"):
                continue
            abs_path = os.path.join(base, f)
            arc = os.path.join(PREFIX, rel, f) if rel != "." else f"{PREFIX}/{f}"
            items.append((abs_path, arc.replace(os.sep, "/")))
    items.sort(key=lambda x: x[1])
    return items


def main() -> int:
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    if os.path.exists(OUT):
        os.remove(OUT)

    db_snapshot = snapshot_db()
    items = [(p, a) for p, a in collect() if a != f"{PREFIX}/db/custom.db"]
    items.append((db_snapshot, f"{PREFIX}/db/custom.db"))
    items.sort(key=lambda x: x[1])

    count = 0
    with zipfile.ZipFile(OUT, "w", allowZip64=True) as zf:
        for abs_path, arc in items:
            ext = os.path.splitext(abs_path)[1].lower()
            method = zipfile.ZIP_DEFLATED if ext in COMPRESS_EXT else zipfile.ZIP_STORED
            zf.write(abs_path, arc, compress_type=method)
            count += 1

    # Inventory + integrity test.
    with zipfile.ZipFile(OUT) as zf:
        names = zf.namelist()
        with open(INVENTORY, "w") as fh:
            fh.write("\n".join(sorted(names)) + "\n")
        bad = zf.testzip()
        if bad is not None:
            print(f"INTEGRITY FAILURE at: {bad}", flush=True)
            return 1

    size_mb = os.path.getsize(OUT) / 1e6
    print(f"files written: {count}", flush=True)
    print(f"archive entries: {len(names)}", flush=True)
    print(f"zip size: {size_mb:.1f} MB", flush=True)
    print("zip integrity: OK", flush=True)

    os.remove(db_snapshot)
    return 0


if __name__ == "__main__":
    sys.exit(main())
