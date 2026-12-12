#!/usr/bin/env python3
"""Splice the new continuous certificate block into pipeline-report.ts.

Replaces everything between the marker line containing
"8. CERTIFICATION SECTION" and the "  // ── OVERRIDE NOTE ──" line with the
new block from scripts/cert_block_new.ts (the trailing `y = pageMaxY; }` and
override-note comment stay untouched after the splice point).
"""
PATH = "/home/z/my-project/src/lib/pdf/pipeline-report.ts"
NEW = "/home/z/my-project/scripts/cert_block_new.ts"

lines = open(PATH).read().split("\n")
new_block = open(NEW).read().rstrip("\n").split("\n")

start = end = None
for i, ln in enumerate(lines):
    if start is None and "8. CERTIFICATION SECTION" in ln:
        start = i
    if "  // ── OVERRIDE NOTE ──" in ln:
        end = i  # keep searching so the LAST override-note marker wins? only one exists
assert start is not None and end is not None and start < end, (start, end)

# The old block ends with `y = pageMaxY;\n  }\n` right before the override note.
old_tail = lines[end-3:end-1]  # ["    y = pageMaxY;", "  }"]
assert old_tail[0].strip() == "y = pageMaxY;" and old_tail[1].strip() == "}", old_tail

out = lines[:start] + new_block + ["    // After certificates, set y to pageMaxY so any following",
                                   "    // content starts on a fresh page.", "    y = pageMaxY;", "  }"] + lines[end:]
open(PATH, "w").write("\n".join(out))
print(f"spliced: removed lines {start+1}..{end} ({end-start} lines), inserted {len(new_block)+4}")
