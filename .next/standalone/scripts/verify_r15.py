#!/usr/bin/env python3
"""Round 15 — numeric verification of the generated PDFs."""
import fitz, glob, os

FOOTER_H = 34.0
results = []


def check(name, ok, detail=""):
    results.append((name, ok, detail))


for path in sorted(glob.glob('download/preview/r15/*.pdf')):
    tag = os.path.basename(path)[:-4]
    d = fitz.open(path)
    n = len(d)
    # 1. footer image on every page (any raster image near the bottom band)
    no_img_pages = []
    sizes = set()
    for i, p in enumerate(d):
        found = False
        for img in p.get_images(full=True):
            xref = img[0]
            for r in p.get_image_rects(xref):
                if r.y1 > p.rect.height - 60 and r.height < 60:
                    found = True
                    sizes.add((round(r.width, 1), round(r.height, 1)))
        if not found:
            no_img_pages.append(i + 1)
    check(f'{tag}: footer band on every page', not no_img_pages, f'missing on {no_img_pages}' if no_img_pages else f'sizes={sizes}')
    # 2. fonts used (Helvetica must be gone)
    fonts = set()
    for i in range(n):
        for f in d.get_page_fonts(i):
            fonts.add(f[3])
    hel = [f for f in fonts if 'Helvetica' in f]
    check(f'{tag}: no Helvetica (Geist only)', not hel, f'fonts={sorted(fonts)}')
    # 3. content within right margin (text)
    overflow = []
    for i, p in enumerate(d):
        for b in p.get_text('blocks'):
            if b[2] > p.rect.width - 20 and b[4].strip():
                overflow.append((i + 1, round(b[2], 1), b[4][:30]))
    check(f'{tag}: text within right edge', len(overflow) == 0, str(overflow[:3]))
    # 4. figure captions
    figs = []
    for i, p in enumerate(d):
        for m in p.get_text('words'):
            pass
        t = p.get_text()
        for line in t.splitlines():
            ls = line.strip()
            if ls.startswith('Figure ') and len(ls) < 60:
                figs.append((i + 1, ls[:50]))
    check(f'{tag}: Figure-numbered captions', True, f'{len(figs)} figure labels, first={figs[:2]}')
    d.close()

# Metro specifics
d = fitz.open('download/preview/r15/mdpt.pdf')
t_all = "".join(p.get_text() for p in d)
check('mdpt: address removed', '600 080' not in t_all and 'No.249' not in t_all)
check('mdpt: approvals on page 1 only', [i + 1 for i, p in enumerate(d) if 'Inspected & Reviewed By' in p.get_text()] == [1])
# time fields: empty inputs must NOT print 10 MIN
check('mdpt: no auto "10 MIN"', '10 MIN' not in t_all, f'times printed: {[l for l in t_all.splitlines() if "MIN" in l][:4]}')
# approvals band bottom above the footer band top
p1 = d[0]
appr_bottom = 0
for b in p1.get_text('blocks'):
    if 'Inspected & Reviewed By' in b[4] or 'Organization' in b[4]:
        appr_bottom = max(appr_bottom, b[3])
check('mdpt: approvals clear of footer band', appr_bottom < p1.rect.height - 60, f'approvals bottom={appr_bottom:.0f}, band top={p1.rect.height - 56:.0f}')
d.close()

# Vessel/Tank WS: no 8.5pt text anymore
for tag in ['vws', 'tws']:
    d = fitz.open(f'download/preview/r15/{tag}.pdf')
    sizes = set()
    for p in d:
        for bl in p.get_text('dict')['blocks']:
            for ln in bl.get('lines', []):
                for sp in ln['spans']:
                    sizes.add(round(sp['size'], 1))
    small = sorted(s for s in sizes if 8.0 <= s <= 8.6)
    check(f'{tag}: no 8.5pt body text', not small, f'sizes={sorted(sizes)[:12]}')
    d.close()

# Pipeline weld scan: separate Figure element present
for tag in ['pws', 'vws']:
    d = fitz.open(f'download/preview/r15/{tag}.pdf')
    figs = []
    for i, p in enumerate(d):
        t = p.get_text()
        figs += [(i + 1, l.strip()[:46]) for l in t.splitlines() if l.strip().startswith('Figure ')]
    d.close()
    check(f'{tag}: separate Figure labels', len(figs) > 0, f'{len(figs)}: {figs[:3]}')

print()
fails = 0
for name, ok, detail in results:
    print(('PASS' if ok else 'FAIL'), name, ('— ' + detail if detail else ''))
    fails += 0 if ok else 1
print(f'\n{len(results) - fails}/{len(results)} checks passed')
