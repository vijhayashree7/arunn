#!/usr/bin/env python3
"""Round 16 fixup — real justification for paragraph content.

Descriptions always flow through the rich-text engine, whose word chunks
glued the leading space into each word, so there were no space chunks to
stretch and the justify pass was a no-op. Spaces now become standalone
chunks and drawRichBlock gained a justify option that distributes the
line's spare width across them on every line except the last.
"""
P = "src/lib/pdf/pipeline-report.ts"
s = open(P).read()


def rep(old, new, count=1):
    global s
    n = s.count(old)
    assert n == count, f"expected {count}, found {n}: {old[:90]!r}"
    s = s.replace(old, new)


# 1. layoutRichLines: space becomes its own chunk (same widths, same wraps)
rep('''      const prefix = lineW > 0 ? " " : "";
      const chunkText = prefix + text;
      const chunkW = prefix ? spaceW + wordW : wordW;
      line.push({ text: chunkText, seg, w: chunkW });
      lineW += chunkW;''',
    '''      // The leading space is pushed as its OWN chunk (same total width):
      // that lets the justify pass stretch inter-word gaps on wrapped
      // lines without touching the words themselves.
      if (lineW > 0) {
        line.push({ text: " ", seg, w: spaceW });
        lineW += spaceW;
      }
      line.push({ text, seg, w: wordW });
      lineW += wordW;''')

# 2. drawRichBlock: justify option replaces the (previously inert) stretch
rep('''function drawRichBlock(
  doc: Doc,
  x: number,
  startY: number,
  w: number,
  segs: PdfRtSeg[],
  fontSize: number,
  opts: { lineH: number; maxY: number; onPageBreak: () => number },
): { y: number; height: number } {''',
    '''function drawRichBlock(
  doc: Doc,
  x: number,
  startY: number,
  w: number,
  segs: PdfRtSeg[],
  fontSize: number,
  opts: { lineH: number; maxY: number; onPageBreak: () => number; justify?: boolean },
): { y: number; height: number } {''')

rep('''    // Justification: on every line except the last, spare width is
    // distributed evenly across the space chunks so both paragraph edges
    // line up (same visual rule as the plain-text justify path).
    const isLastLine = li === lines.length - 1;
    const lineW = chunks.reduce((a, c) => a + c.w, 0);
    const spare = w - lineW;
    if (!isLastLine && spare > 0.5) {
      const spaceIdx = chunks.map((c, i) => (c.text.trim() === "" ? i : -1)).filter((i) => i >= 0);
      if (spaceIdx.length > 0) {
        const add = spare / spaceIdx.length;
        for (const si of spaceIdx) chunks[si] = { ...chunks[si], w: chunks[si].w + add };
      }
    }''',
    '''    // Justification (paragraph blocks only): on every line except the
    // last, the spare width is distributed evenly across the standalone
    // space chunks so both paragraph edges line up — same visual rule as
    // pdfkit's plain-text justify. Words themselves are never stretched.
    const isLastLine = li === lines.length - 1;
    if (opts.justify && !isLastLine) {
      const lineW = chunks.reduce((a, c) => a + c.w, 0);
      const spare = w - lineW;
      if (spare > 0.5) {
        const spaceIdx = chunks.map((c, i) => (c.text.trim() === "" ? i : -1)).filter((i) => i >= 0);
        if (spaceIdx.length > 0) {
          const add = spare / spaceIdx.length;
          for (const si of spaceIdx) chunks[si] = { ...chunks[si], w: chunks[si].w + add };
        }
      }
    }''')

# 3. the paragraph path passes justify: true
rep('''      const drawn = drawRichBlock(doc, MARGIN, y, usableW, richSegs, bodyFontSize, {
        lineH: richLineH,
        maxY: pageMaxY,
        onPageBreak: () => addNewPage(),
      });''',
    '''      const drawn = drawRichBlock(doc, MARGIN, y, usableW, richSegs, bodyFontSize, {
        lineH: richLineH,
        maxY: pageMaxY,
        onPageBreak: () => addNewPage(),
        justify: true, // paragraph content is justified (item: text justification)
      });''')

open(P, "w").write(s)
print(f"patched {P}")
