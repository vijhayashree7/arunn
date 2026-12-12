#!/usr/bin/env python3
"""Post-process the audit docx footers: explicit PAGE field format switches
(WPS ignores pgNumType fmt) and remove empty <w:pgNumType/>."""
import re, shutil, zipfile, os

SRC = "/home/z/my-project/download/PDF-Download-Audit-Report.docx"
TMP = "/tmp/docx-patch"
shutil.rmtree(TMP, ignore_errors=True)
os.makedirs(TMP)
with zipfile.ZipFile(SRC) as z:
    z.extractall(TMP)

# 1. remove empty pgNumType (cover section)
doc_path = os.path.join(TMP, "word", "document.xml")
doc = open(doc_path, encoding="utf-8").read()
n = doc.count("<w:pgNumType/>")
doc = doc.replace("<w:pgNumType/>", "")
open(doc_path, "w", encoding="utf-8").write(doc)
print(f"removed {n} empty pgNumType")

# 2. footer instrText: footer2/3 belong to Roman/Arabic sections in order of
#    section definition — identify by which section references which footer.
#    Section order in document.xml: cover (no footer), front matter (Roman),
#    body (Arabic). Find footerReference ids per sectPr.
sect_refs = re.findall(r'<w:footerReference w:type="default" r:id="(rId\d+)"/>', doc)
rels = open(os.path.join(TMP, "word", "_rels", "document.xml.rels"), encoding="utf-8").read()
id2file = dict(re.findall(r'Id="(rId\d+)"[^>]*Target="(footer\d+\.xml)"', rels))
fmts = ["ROMAN", "arabic"]  # first footer ref = front matter, second = body
for i, rid in enumerate(sect_refs[:2]):
    fname = id2file.get(rid)
    if not fname:
        continue
    fpath = os.path.join(TMP, "word", fname)
    fx = open(fpath, encoding="utf-8").read()
    fmt = fmts[i] if i < len(fmts) else "arabic"
    fx2 = re.sub(r'(<w:instrText[^>]*>)\s*PAGE\s*(</w:instrText>)',
                 rf'\1 PAGE \\* {fmt} \\* MERGEFORMAT \2', fx)
    open(fpath, "w", encoding="utf-8").write(fx2)
    print(f"{fname}: PAGE → \\* {fmt} (changed={fx2 != fx})")

# repack
out = SRC
tmp_zip = "/tmp/docx-patched.docx"
with zipfile.ZipFile(tmp_zip, "w", zipfile.ZIP_DEFLATED) as z:
    for root, _, files in os.walk(TMP):
        for f in files:
            full = os.path.join(root, f)
            z.write(full, os.path.relpath(full, TMP))
shutil.move(tmp_zip, out)
print("repacked", out)
