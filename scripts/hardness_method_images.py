#!/usr/bin/env python3
"""Generate the six hardness-method illustration HTML pages (one per method).

The client's Hardness reference document was not available in this sandbox,
so the method diagrams are drawn as clean vector illustrations (accurate
indenter shapes + tester arrangement per method) and rasterized to PNG by a
headless browser. The SAME PNG files are shown in the editor (Section 3) and
embedded in the generated PDF, so the live preview and the PDF always match.
"""
import os

OUT_DIR = "/tmp/hardness-svg"

# (key, page title, svg body)
DIAGRAMS = {
    "leeb": ("Leeb", """
  <!-- rebound test: spring-loaded impact body strikes the surface; the
       rebound velocity is measured and converted to an HL hardness value -->
  <rect x="80" y="240" width="480" height="130" fill="#d7dce4" stroke="#6b7686" stroke-width="3"/>
  <line x1="80" y1="240" x2="560" y2="240" stroke="#4b5563" stroke-width="4"/>
  <g fill="#e5e7eb" stroke="#4b5563" stroke-width="2">
    <line x1="80" y1="240" x2="100" y2="260"/><line x1="120" y1="240" x2="140" y2="260"/>
    <line x1="160" y1="240" x2="180" y2="260"/><line x1="200" y1="240" x2="220" y2="260"/>
    <line x1="240" y1="240" x2="260" y2="260"/><line x1="280" y1="240" x2="300" y2="260"/>
    <line x1="320" y1="240" x2="340" y2="260"/><line x1="360" y1="240" x2="380" y2="260"/>
    <line x1="400" y1="240" x2="420" y2="260"/><line x1="440" y1="240" x2="460" y2="260"/>
    <line x1="480" y1="240" x2="500" y2="260"/><line x1="520" y1="240" x2="540" y2="260"/>
  </g>
  <rect x="270" y="90" width="100" height="110" rx="14" fill="#dbeafe" stroke="#1d4ed8" stroke-width="3"/>
  <rect x="295" y="150" width="50" height="50" rx="6" fill="#93c5fd" stroke="#1d4ed8" stroke-width="2"/>
  <rect x="305" y="200" width="30" height="34" fill="#64748b" stroke="#334155" stroke-width="2"/>
  <circle cx="320" cy="238" r="9" fill="#334155"/>
  <line x1="320" y1="180" x2="320" y2="120" stroke="#1d4ed8" stroke-width="4" marker-end="url(#arrowUp)"/>
  <text x="345" y="135" font-size="22" fill="#1d4ed8" font-weight="bold">2</text>
  <line x1="320" y1="120" x2="320" y2="170" stroke="#64748b" stroke-width="4" marker-end="url(#arrowDownGray)"/>
  <text x="336" y="175" font-size="22" fill="#475569" font-weight="bold">1</text>
  <text x="320" y="410" font-size="26" text-anchor="middle" fill="#111827">Leeb (rebound impact body)</text>
"""),
    "vicker": ("Vicker Hardness", """
  <!-- diamond pyramid indenter pressed into the surface leaving a square
       indentation; both diagonals are measured for the HV value -->
  <rect x="80" y="240" width="480" height="130" fill="#d7dce4" stroke="#6b7686" stroke-width="3"/>
  <line x1="80" y1="240" x2="560" y2="240" stroke="#4b5563" stroke-width="4"/>
  <rect x="255" y="105" width="130" height="105" rx="8" fill="#dbeafe" stroke="#1d4ed8" stroke-width="3"/>
  <polygon points="320,210 300,246 320,282 340,246" fill="#334155" stroke="#0f172a" stroke-width="2"/>
  <polygon points="268,270 372,270 340,300 300,300" fill="none" stroke="#334155" stroke-width="3" stroke-dasharray="7 5"/>
  <line x1="268" y1="285" x2="372" y2="285" stroke="#dc2626" stroke-width="2.5" marker-start="url(#arrowLEnd)" marker-end="url(#arrowREnd)"/>
  <text x="392" y="290" font-size="20" fill="#dc2626" font-weight="bold">d1</text>
  <line x1="320" y1="266" x2="320" y2="306" stroke="#dc2626" stroke-width="2.5"/>
  <text x="332" y="330" font-size="20" fill="#dc2626" font-weight="bold">d2</text>
  <text x="320" y="410" font-size="26" text-anchor="middle" fill="#111827">Vicker Hardness (diamond pyramid)</text>
"""),
    "barcol": ("Barcol", """
  <!-- spring-loaded sharp steel pin: penetration depth gives the Barcol
       number (9A-9B scale hand gauge) -->
  <rect x="80" y="250" width="480" height="120" fill="#d7dce4" stroke="#6b7686" stroke-width="3"/>
  <line x1="80" y1="250" x2="560" y2="250" stroke="#4b5563" stroke-width="4"/>
  <rect x="240" y="70" width="160" height="130" rx="16" fill="#dbeafe" stroke="#1d4ed8" stroke-width="3"/>
  <rect x="285" y="100" width="70" height="60" rx="6" fill="#e2e8f0" stroke="#1d4ed8" stroke-width="2"/>
  <text x="320" y="140" font-size="26" text-anchor="middle" fill="#1d4ed8" font-weight="bold">934-1</text>
  <rect x="312" y="200" width="16" height="40" fill="#64748b" stroke="#334155" stroke-width="2"/>
  <polygon points="320,240 314,278 326,278" fill="#334155"/>
  <path d="M256 92 a70 44 0 0 1 128 0" fill="none" stroke="#dc2626" stroke-width="3" marker-end="url(#arrowRedR)"/>
  <text x="320" y="410" font-size="26" text-anchor="middle" fill="#111827">Barcol (spring-loaded pin impresser)</text>
"""),
    "durometer": ("Durometer (Shore A / Shore D)", """
  <!-- Shore A: truncated-cone indenter; Shore D: sharp-cone indenter;
       spring force presses the indenter into the material -->
  <rect x="60" y="250" width="240" height="120" fill="#d7dce4" stroke="#6b7686" stroke-width="3"/>
  <rect x="340" y="250" width="240" height="120" fill="#d7dce4" stroke="#6b7686" stroke-width="3"/>
  <line x1="60" y1="250" x2="300" y2="250" stroke="#4b5563" stroke-width="4"/>
  <line x1="340" y1="250" x2="580" y2="250" stroke="#4b5563" stroke-width="4"/>
  <rect x="120" y="80" width="120" height="120" rx="12" fill="#dbeafe" stroke="#1d4ed8" stroke-width="3"/>
  <text x="180" y="120" font-size="24" text-anchor="middle" fill="#1d4ed8" font-weight="bold">A</text>
  <rect x="168" y="200" width="24" height="34" fill="#64748b"/>
  <polygon points="180,234 170,270 190,270" fill="#334155"/>
  <line x1="206" y1="228" x2="224" y2="228" stroke="#334155" stroke-width="3"/>
  <rect x="400" y="80" width="120" height="120" rx="12" fill="#dbeafe" stroke="#1d4ed8" stroke-width="3"/>
  <text x="460" y="120" font-size="24" text-anchor="middle" fill="#1d4ed8" font-weight="bold">D</text>
  <rect x="448" y="200" width="24" height="34" fill="#64748b"/>
  <polygon points="460,234 452,274 468,274" fill="#334155"/>
  <text x="180" y="410" font-size="24" text-anchor="middle" fill="#111827">Shore A</text>
  <text x="460" y="410" font-size="24" text-anchor="middle" fill="#111827">Shore D</text>
"""),
    "rockwell": ("Rockwell Hardness", """
  <!-- diamond cone (Brale) or steel ball; minor load first, then major
       load — depth difference gives the HR value -->
  <rect x="80" y="250" width="480" height="120" fill="#d7dce4" stroke="#6b7686" stroke-width="3"/>
  <line x1="80" y1="250" x2="560" y2="250" stroke="#4b5563" stroke-width="4"/>
  <rect x="240" y="80" width="160" height="115" rx="10" fill="#dbeafe" stroke="#1d4ed8" stroke-width="3"/>
  <rect x="300" y="195" width="40" height="30" fill="#64748b" stroke="#334155" stroke-width="2"/>
  <polygon points="320,225 306,278 334,278" fill="#334155" stroke="#0f172a" stroke-width="2"/>
  <line x1="380" y1="215" x2="380" y2="240" stroke="#64748b" stroke-width="4" marker-end="url(#arrowDownGray)"/>
  <text x="392" y="238" font-size="19" fill="#475569">minor</text>
  <line x1="380" y1="170" x2="380" y2="205" stroke="#dc2626" stroke-width="4" marker-end="url(#arrowDownRed)"/>
  <text x="392" y="196" font-size="19" fill="#dc2626">major</text>
  <path d="M282 286 q38 22 76 0" fill="none" stroke="#334155" stroke-width="3" stroke-dasharray="7 5"/>
  <text x="320" y="410" font-size="26" text-anchor="middle" fill="#111827">Rockwell (diamond cone / ball)</text>
"""),
    "brinell": ("Brinell Hardness", """
  <!-- hardened steel / carbide ball (typically 10 mm, 3000 kgf) pressed
       into the surface; the dent diameter gives HB -->
  <rect x="80" y="250" width="480" height="120" fill="#d7dce4" stroke="#6b7686" stroke-width="3"/>
  <line x1="80" y1="250" x2="560" y2="250" stroke="#4b5563" stroke-width="4"/>
  <rect x="250" y="90" width="140" height="110" rx="10" fill="#dbeafe" stroke="#1d4ed8" stroke-width="3"/>
  <text x="320" y="135" font-size="22" text-anchor="middle" fill="#1d4ed8" font-weight="bold">P</text>
  <circle cx="320" cy="240" r="34" fill="#93c5fd" stroke="#1d4ed8" stroke-width="3"/>
  <path d="M258 262 q62 44 124 0" fill="none" stroke="#334155" stroke-width="3" stroke-dasharray="7 5"/>
  <line x1="262" y1="266" x2="378" y2="266" stroke="#dc2626" stroke-width="2.5" marker-start="url(#arrowLEnd)" marker-end="url(#arrowREnd)"/>
  <text x="392" y="272" font-size="20" fill="#dc2626" font-weight="bold">D</text>
  <text x="320" y="410" font-size="26" text-anchor="middle" fill="#111827">Brinell (steel / carbide ball)</text>
"""),
}

HEAD = """<!DOCTYPE html>
<html><head><meta charset="utf-8"><style>
  html,body { margin:0; padding:0; background:#ffffff; }
  svg { display:block; }
</style></head><body>
<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="840" viewBox="0 0 640 420">
<defs>
  <marker id="arrowUp" markerWidth="10" markerHeight="10" refX="5" refY="8" orient="auto"><path d="M1,9 L5,1 L9,9 z" fill="#1d4ed8"/></marker>
  <marker id="arrowDownGray" markerWidth="10" markerHeight="10" refX="5" refY="8" orient="auto"><path d="M1,9 L5,1 L9,9 z" fill="#64748b"/></marker>
  <marker id="arrowDownRed" markerWidth="10" markerHeight="10" refX="5" refY="8" orient="auto"><path d="M1,9 L5,1 L9,9 z" fill="#dc2626"/></marker>
  <marker id="arrowRedR" markerWidth="10" markerHeight="10" refX="5" refY="8" orient="auto"><path d="M1,9 L5,1 L9,9 z" fill="#dc2626"/></marker>
  <marker id="arrowLEnd" markerWidth="10" markerHeight="10" refX="5" refY="8" orient="auto"><path d="M9,9 L5,1 L1,9 z" fill="#dc2626"/></marker>
  <marker id="arrowREnd" markerWidth="10" markerHeight="10" refX="5" refY="8" orient="auto"><path d="M1,9 L5,1 L9,9 z" fill="#dc2626"/></marker>
</defs>
<rect width="640" height="420" fill="#ffffff"/>
__BODY__
</svg>
</body></html>
"""

os.makedirs(OUT_DIR, exist_ok=True)
for key, (title, body) in DIAGRAMS.items():
    html = HEAD.replace("__BODY__", body)
    with open(os.path.join(OUT_DIR, f"{key}.html"), "w") as f:
        f.write(html)
    print("wrote", key)
print("done")
