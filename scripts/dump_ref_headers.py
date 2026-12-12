"""Dump header/footer text + image usage straight from the unzipped docx tree."""
import re, sys, glob, os

base = sys.argv[1]  # e.g. /tmp/ref-docx/piping
rels = {}
for f in glob.glob(os.path.join(base, "word/_rels/*.rels")):
    owner = os.path.basename(f).replace(".rels", "")
    for m in re.finditer(r'Id="(rId\d+)"[^>]*Target="([^"]+)"', open(f, encoding="utf8").read()):
        rels[(owner, m.group(1))] = m.group(2)

for part in sorted(glob.glob(os.path.join(base, "word/header*.xml")) + glob.glob(os.path.join(base, "word/footer*.xml"))):
    name = os.path.basename(part)
    xml = open(part, encoding="utf8").read()
    txts = [t for t in re.findall(r"<w:t[^>]*>([^<]*)</w:t>", xml) if t.strip()]
    imgs = re.findall(r'(?:r:embed|r:id)="(rId\d+)"', xml)
    print(f"── {name}: {' '.join(txts)[:500]}")
    for rid in imgs:
        print(f"   IMG {rid} -> {rels.get((name, rid))}")

doc = open(os.path.join(base, "word/document.xml"), encoding="utf8").read()
print("── document.xml ALL image refs:")
for rid in re.findall(r'(?:r:embed|r:id)="(rId\d+)"', doc):
    tgt = rels.get(("document", rid))
    if tgt and "media" in tgt:
        print(f"   {rid} -> {tgt}")
