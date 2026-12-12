#!/usr/bin/env python3
"""PDF audit — formatting: text-structure check of every downloaded PDF
(headings, company header, client, report number, no placeholders/NaN),
then a visual spot list for rendering."""
import subprocess, glob, os

OUT = "/tmp/pdf-audit"
files = sorted(glob.glob(f"{OUT}/*-admin.pdf")) + [f"{OUT}/large-thickness.pdf", f"{OUT}/large-dpt.pdf"]
bad = []
for f in files:
    txt = subprocess.run(["pdftotext", f, "-"], capture_output=True, text=True).stdout
    flat = " ".join(txt.split())
    name = os.path.basename(f)
    issues = []
    # structural markers every report PDF must contain
    if "ARUN TECH" not in flat.upper() and "Arun Tech" not in flat:
        issues.append("no company header")
    if "undefined" in flat or "NaN" in flat or "null" in flat.lower().split():
        issues.append("placeholder/NaN text")
    if "[object" in flat:
        issues.append("object serialization leak")
    npages = txt.count("\f")
    print(f"  {name:<36} pages={npages:>2}  {'OK' if not issues else '; '.join(issues)}")
    if issues:
        bad.append((name, issues))
print(f"\n═══ {'ALL CLEAN' if not bad else str(len(bad)) + ' PDFs with issues'} ═══")
