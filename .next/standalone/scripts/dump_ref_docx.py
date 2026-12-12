"""Dump the full structure of a reference docx: paragraphs with style/bold/size, tables cell-by-cell, and inline image refs."""
import sys
from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph
from docx.oxml.ns import qn

path = sys.argv[1]
doc = Document(path)

def para_info(p):
    texts = []
    for r in p.runs:
        b = "B" if r.bold else ""
        sz = r.font.size.pt if r.font.size else ""
        col = ""
        try:
            if r.font.color and r.font.color.rgb:
                col = str(r.font.color.rgb)
        except Exception:
            pass
        t = r.text
        if t.strip():
            texts.append(f"[{b}{sz}{('|'+col) if col else ''}]{t}")
    has_img = bool(p._p.findall('.//' + qn('a:blip')))
    align = str(p.alignment) if p.alignment is not None else ""
    return f"{'IMG ' if has_img else ''}{align} {' '.join(texts) if texts else repr(p.text)}"

def walk(parent, depth=0):
    from docx.oxml.table import CT_Tbl
    from docx.oxml.text.paragraph import CT_P
    for child in parent.element.body if hasattr(parent.element, 'body') else parent._element:
        if isinstance(child, CT_P):
            p = Paragraph(child, parent)
            info = para_info(p)
            if info.strip() and info != "''":
                print("  " * depth + "P: " + info)
        elif isinstance(child, CT_Tbl):
            t = Table(child, parent)
            print("  " * depth + f"TABLE {len(t.rows)}x{len(t.columns)} style={t.style.name if t.style else ''}")
            for ri, row in enumerate(t.rows):
                cells = []
                seen = set()
                for c in row.cells:
                    key = id(c._tc)
                    mark = "^" if key in seen else ""
                    seen.add(key)
                    txt = " / ".join(para_info(p) for p in c.paragraphs if para_info(p).strip())
                    cells.append(mark + txt[:120])
                print("  " * depth + f"  R{ri}: " + " | ".join(cells))
            # nested tables
            for tc in t._tbl.iter(qn('w:tc')):
                for nt in tc.findall(qn('w:tbl')):
                    pass

walk(doc)
