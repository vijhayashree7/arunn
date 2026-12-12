#!/usr/bin/env python3
"""Portability patch: replace hard-coded /home/z/my-project path literals
with ${WORKSPACE_ROOT} template literals (src/lib/workspace-root.ts), so the
application runs from any checkout directory. Behavior inside the sandbox is
unchanged because the dev server's cwd is /home/z/my-project."""
import re, sys

FILES = [
    "src/app/api/pipeline-inspections/[id]/approve/route.ts",
    "src/app/api/pipeline-inspections/[id]/drawings/route.ts",
    "src/app/api/pipeline-inspections/[id]/certificates/route.ts",
    "src/app/api/pipeline-inspections/[id]/photos/route.ts",
    "src/app/api/pipeline-inspections/[id]/primary-photo/route.ts",
    "src/app/api/metro-inspections/[id]/actions/route.ts",
    "src/app/api/metro-inspections/[id]/photos/route.ts",
    "src/app/api/client-logo/[slug]/route.ts",
    "src/app/api/settings/service-logo/route.ts",
    "src/app/api/clients/[id]/logo/route.ts",
    "src/app/api/drawings/route.ts",
    "src/app/api/rla/[id]/upload/route.ts",
    "src/app/api/rla/[id]/actions/route.ts",
    "src/lib/client-logo-mapping.ts",
    "src/lib/pdf/metro-report.ts",
    "src/lib/pdf/pipeline-report.ts",
]
IMPORT_LINE = 'import { WORKSPACE_ROOT } from "@/lib/workspace-root";'
PREFIX = '"/home/z/my-project/'
total = 0
for path in FILES:
    s = open(path).read()
    n = s.count(PREFIX)
    if n == 0:
        print(f"SKIP (no refs): {path}")
        continue
    # '/home/z/my-project/xxx' -> `${WORKSPACE_ROOT}/xxx`
    s = s.replace('"/home/z/my-project/', "`${WORKSPACE_ROOT}/")
    # every replaced literal keeps its original closing double quote — turn
    # it into a backtick to complete the template literal
    s = re.sub(r"`\$\{WORKSPACE_ROOT\}/([^\"\n]*)\"", r"`${WORKSPACE_ROOT}/\1`", s)
    # add the import after the last top-of-file import line (only once);
    # files without any imports (comment banner first) get it at line 0
    if IMPORT_LINE not in s:
        lines = s.split("\n")
        import_idx = [i for i, l in enumerate(lines) if l.startswith("import ")]
        lines.insert((max(import_idx) + 1) if import_idx else 0, IMPORT_LINE)
        s = "\n".join(lines)
    open(path, "w").write(s)
    total += n
    print(f"patched {n:2d} refs: {path}")
print(f"TOTAL refs patched: {total}")
