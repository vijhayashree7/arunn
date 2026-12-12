#!/usr/bin/env python3
"""Repair the misplaced WORKSPACE_ROOT imports in the 3 affected files:
remove the line inserted inside a multi-line import's braces, then insert it
after the LAST top-level import statement (a line matching `} from "...";`)."""
import re

FILES = [
    "src/app/api/rla/[id]/upload/route.ts",
    "src/lib/pdf/metro-report.ts",
    "src/lib/pdf/pipeline-report.ts",
]
IMPORT_LINE = 'import { WORKSPACE_ROOT } from "@/lib/workspace-root";'

for path in FILES:
    lines = open(path).read().split("\n")
    # 1. remove the misplaced insertion (directly after a bare `import {`)
    for i, l in enumerate(lines):
        if l == IMPORT_LINE and i > 0 and lines[i - 1].strip() == "import {":
            del lines[i]
            break
    # 2. insert after the last top-level import close `} from "...";`
    ends = [i for i, l in enumerate(lines) if re.match(r'^\} from "', l)]
    assert ends, f"no import close found in {path}"
    lines.insert(ends[-1] + 1, IMPORT_LINE)
    open(path, "w").write("\n".join(lines))
    print(f"repaired {path}: import now after line {ends[-1] + 1}")
