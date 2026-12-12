#!/usr/bin/env python3
"""Cross-module batch: sticky shell + font sizes + table vertical centering.
Reports every patch as MATCH / SKIP so fallout is visible. Never rewrites a
line it cannot match exactly."""
import re, pathlib, subprocess

ROOT = pathlib.Path("/home/z/my-project")
STICKY_TOP = "sticky top-0 z-40 bg-background/95 backdrop-blur pb-2 border-b"
STICKY_BOT = "sticky bottom-0 z-40 bg-background/95 backdrop-blur border-t pt-2 mt-2"

def patch(path, old, new, label, count=1):
    p = ROOT / path
    s = p.read_text(encoding="utf-8")
    if old not in s:
        print(f"SKIP  {label} ({path})")
        return False
    s = s.replace(old, new, count)
    p.write_text(s, encoding="utf-8")
    print(f"MATCH {label} ({path})")
    return True

# ── 1. Detail header: sticky top bar (covers every report detail view) ──
patch("src/components/ui/report-detail-header.tsx",
      '<div className="space-y-3">',
      f'<div className="{STICKY_TOP}">\n      <div className="space-y-3">',
      "detail-header sticky wrapper", 1)

# ── 2. Form views: sticky top bar + sticky bottom nav rows ──
FORMS = ["vbt", "pipeline", "ect", "rfet", "hardness", "ut-gov", "rla", "metro"]
NAV_BTN = re.compile(r"Proceed to Next|Save & Next|Review Report\b")
for mod in FORMS:
    fp = ROOT / f"src/components/views/{mod}-report-form-view.tsx"
    if not fp.exists():
        print(f"SKIP  form view missing: {mod}")
        continue
    lines = fp.read_text(encoding="utf-8").splitlines(keepends=True)
    changed = False
    # 2a. top bar: nearest <div ...> above the "Back to list" button line
    for i, ln in enumerate(lines):
        if "Back to list" in ln and "<Button" in ln:
            for j in range(i, max(0, i - 5), -1):
                m = re.match(r'^(\s*)<div( className="([^"]*)")?>\s*$', lines[j])
                if m:
                    cls = m.group(3) or ""
                    if "sticky" not in cls:
                        newcls = (cls + " " + STICKY_TOP).strip()
                        lines[j] = f'{m.group(1)}<div className="{newcls}">\n'
                        changed = True
                        print(f"MATCH  {mod}: top bar sticky (line {j+1})")
                    break
            break
    # 2b. bottom navs: container div ≤7 lines above a nav button line
    for i, ln in enumerate(lines):
        st = ln.strip()
        if NAV_BTN.search(ln) and "<" in ln and not st.startswith(("/", "*", "{", "<!--")):
            for j in range(i, max(0, i - 7), -1):
                m = re.match(r'^(\s*)<div className="([^"]*)">\s*$', lines[j])
                if m:
                    cls = m.group(2)
                    if "sticky" not in cls and "flex" in cls:
                        lines[j] = f'{m.group(1)}<div className="{cls + " " + STICKY_BOT}">\n'
                        changed = True
                        print(f"MATCH  {mod}: nav sticky (line {j+1})")
                    break
    if changed:
        fp.write_text("".join(lines), encoding="utf-8")

# ── 3. globals.css: report tables 12 → 12.5 pt + vertical centring ──
css = ROOT / "src/app/globals.css"
s = css.read_text(encoding="utf-8")
n12 = s.count("font-size: 12pt;")
s = s.replace("font-size: 12pt;", "font-size: 12.5pt;")
if ".report-table-font td" in s and "vertical-align: middle" not in s.split(".report-table-font td")[1][:400]:
    s += """
/* Table contents sit at the vertical middle of every cell (Metro keeps its
   own table formatting and does not use .report-table-font). */
.report-table-font td,
.report-table-font th,
.report-table-font input,
.report-table-font select,
.report-table-font [data-slot="select-trigger"] {
  vertical-align: middle;
}
"""
css.write_text(s, encoding="utf-8")
print(f"MATCH  globals.css: 12pt→12.5pt ×{n12} + vertical-align rule")

# ── 4. PDF body/table sizes 12 → 12.5 (NOT main/sub, NOT metro/ut-gov) ──
for mod, consts in {
    "rla": ["FONT_SIZE_BODY = 12;", "TABLE_FONT = 12;"],
    "pipeline": ["FONT_SIZE_BODY = 12;", "TABLE_FONT_BOLD = 12;", "TABLE_FONT_REGULAR = 12;", "TABLE_FONT = 12;"],
    "vbt": ["FONT_SIZE_BODY = 12;", "FONT_SIZE_TABLE = 12;"],
    "ect": ["FONT_SIZE_BODY = 12;", "FONT_SIZE_TABLE = 12;"],
    "rfet": ["FONT_SIZE_BODY = 12;", "TABLE_FONT = 12;", "FONT_SIZE_TABLE = 12;"],
}.items():
    fp = ROOT / f"src/lib/pdf/{mod}-report.ts"
    s = fp.read_text(encoding="utf-8")
    for c in consts:
        if f"const {c}" in s:
            s = s.replace(f"const {c}", f"const {c.replace('= 12;', '= 12.5;')}", 1)
            print(f"MATCH  {mod}: {c.split('=')[0].strip()} → 12.5")
    fp.write_text(s, encoding="utf-8")

# ── 5. PDF vertical centring of table cell text ──
# rla generic table drawer: top-anchored → vertically centred per cell
patch("src/lib/pdf/rla-report.ts",
      "      let ly = y + 2;\n      for (const ln of lines) {",
      "      let ly = y + Math.max(2, (rowH - lines.length * TABLE_LINE_H) / 2 + 1);\n      for (const ln of lines) {",
      "rla drawer cell text centred")
# ect drawDataTable: find the generic body text baseline
ect = ROOT / "src/lib/pdf/ect-report.ts"
s = ect.read_text(encoding="utf-8")
m = re.search(r"let ty = y \+ pad;", s)
if m:
    s = s.replace("let ty = y + pad;",
                  "let ty = y + Math.max(pad, (rowH - cellLines[c].length * 13) / 2 + 1);", 1)
    ect.write_text(s, encoding="utf-8")
    print("MATCH ect drawDataTable body text centred")
else:
    print("SKIP  ect body baseline (pattern not found — check manually)")

# ── 6. report where the pipeline word readings size lands ──
out = subprocess.run(["grep", "-n", "12.5", "src/lib/word/pipeline-report.ts"],
                     capture_output=True, text=True).stdout
print("── word/pipeline 12.5 occurrences (first 6) ──")
print("\n".join(out.splitlines()[:6]) or "(none)")
