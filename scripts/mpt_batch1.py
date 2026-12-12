#!/usr/bin/env python3
"""Batch M1 — apply today's DPT PDF formatting/functionality to MPT:
Piping MPT (PIPELINE_MPT), Vessel MPT (VESSEL_MPT), Tank MPT (TANK_MPT).

1. PDF builder: old MPT accent colours (orange #7c2d12, amber #92400e,
   fills #fff7ed/#fffbeb) → today's DPT light-blue theme (DPT_ACCENT
   #1e3a5f, DPT_LABEL_BG #f1f4f9). Structure/tables untouched.
2. PDF gallery: MPT types join the DPT-style gallery — "Inspection
   Photographs" heading, 2×3 grid six per page, caption-only cells with
   "Figure N:" numbering (blank strip when no caption, never filename).
3. Review (detail view): same gallery list; MPT section headings/tables
   recoloured to the DPT palette and the ALL-CAPS `uppercase` class
   dropped so preview headings match the PDF's Title Case.
4. Form: MPT Step-2 sections (purple/orange/amber) → the same light-blue
   palette; type-selector chips for the three MPT types → blue family.
DPT / Metro / UT / Weld Scan blocks are NOT touched (replacements are
line-range scoped).
"""
AP = []

# ─────────────────────────── PDF builder ───────────────────────────
P = "src/lib/pdf/pipeline-report.ts"
s = open(P, encoding="utf-8").read()
n0 = len(s)

def rep(s, old, new, n=1):
    global AP
    c = s.count(old)
    assert c == n, f"anchor ({c}x, want {n}): {old[:90]!r}"
    s = s.replace(old, new)
    AP.append(old.strip().splitlines()[0][:64])
    return s

# 1a. accent colours → DPT light blue (verified: only in MPT branches)
# Idempotent: skipped when the previous run already applied it.
if '"#7c2d12"' in s or '"#92400e"' in s:
    s = rep(s,
    '''    const tmptAccent = "#92400e"; // amber-800 — matches the Tank MPT UI accent''',
    '''    const tmptAccent = DPT_ACCENT; // light-blue theme shared with the DPT reports''')
    s = rep(s, '"#7c2d12"', "DPT_ACCENT", 6)          # Piping + Vessel MPT headings
    s = rep(s, '"#fff7ed"', "DPT_LABEL_BG", 3)        # Piping + Vessel MPT label fills
    s = rep(s, '"#fffbeb"', "DPT_LABEL_BG", 1)        # Tank MPT label fill
    assert s.count('"#92400e"') == 0 and s.count('"#7c2d12"') == 0
    AP.append("pipeline-report.ts: MPT accents → DPT light blue")

    # 1b. gallery: MPT types join the DPT-style gallery
    s = rep(s,
    '''  // DPT reports (Piping / Vessel / Tank) use the light-blue DPT gallery
    // variant: no "Inspection Photographs" heading on the photo page and
    // caption-only cells with "Figure N:" numbering. Other report types
    // (MPT / UT / Weld Scan) keep their existing gallery layout.
    const isDptGallery =
      reportType === "PIPELINE_DPT" || reportType === "VESSEL_DPT" || reportType === "TANK_DPT";''',
    '''  // DPT and MPT reports (Piping / Vessel / Tank) use the light-blue
    // DPT gallery variant: the "Inspection Photographs" heading above the
    // layout and caption-only cells with "Figure N:" numbering (blank strip
    // when no caption was entered — never the filename). Other report
    // types (UT / Weld Scan / Visual) keep their existing gallery layout.
    const isDptGallery =
      reportType === "PIPELINE_DPT" || reportType === "VESSEL_DPT" || reportType === "TANK_DPT" ||
      reportType === "PIPELINE_MPT" || reportType === "VESSEL_MPT" || reportType === "TANK_MPT";''')
    AP.append("pipeline-report.ts: MPT gallery joins DPT variant")

open(P, "w", encoding="utf-8").write(s)
AP.append(f"pipeline-report.ts ({n0} → {len(s)} chars)")

# ─────────────────────────── Review / detail view ───────────────────────────
P = "src/components/views/pipeline-report-detail-view.tsx"
lines = open(P, encoding="utf-8").read().splitlines(keepends=True)

# scoped class replacements (only inside the MPT sections)
H3_ORANGE = "font-bold uppercase text-orange-700 border-b border-orange-300"
H3_ORANGE_NEW = "font-bold text-[#1e3a5f] border-b border-[#1e3a5f]/30"
H3_AMBER = "font-bold uppercase text-amber-700 border-b border-amber-300"
H3_AMBER_NEW = "font-bold text-[#1e3a5f] border-b border-[#1e3a5f]/30"
CLASS_MAP = [
    ("bg-orange-800 text-white", "bg-[#f1f4f9] text-[#1f2937]"),
    ("bg-orange-700 text-white", "bg-[#f1f4f9] text-[#1f2937]"),
    ("bg-amber-800 text-white", "bg-[#f1f4f9] text-[#1f2937]"),
    ("border-orange-900", "border-[#9ca3af]"),
    ("border-orange-800", "border-[#9ca3af]"),
    ("border-amber-900", "border-[#9ca3af]"),
    ("bg-orange-100", "bg-[#e6eef7]"),
    ("bg-amber-100", "bg-[#e6eef7]"),
    ("bg-orange-50", "bg-[#f1f4f9]"),
    ("bg-amber-50", "bg-[#f1f4f9]"),
    ("text-orange-800", "text-[#1e3a5f]"),
    ("text-amber-800", "text-[#1e3a5f]"),
    ("text-orange-700", "text-[#1e3a5f]"),
    ("text-amber-700", "text-[#1e3a5f]"),
    ("border-orange-400", "border-[#1e3a5f]/40"),
    ("border-amber-400", "border-[#1e3a5f]/40"),
    ("border-orange-300", "border-[#1e3a5f]/30"),
    ("border-amber-300", "border-[#1e3a5f]/30"),
]
# MPT section ranges (1-based, inclusive): VESSEL_MPT, TANK_MPT,
# PIPELINE_MPT params/consumables/details, PIPELINE_MPT results table
RANGES = [(1237, 2204), (2210, 2384), (3125, 3262)]

count = 0
for lo, hi in RANGES:
    for i in range(lo - 1, min(hi, len(lines))):
        line = lines[i]
        if H3_ORANGE in line:
            line = line.replace(H3_ORANGE, H3_ORANGE_NEW)
        if H3_AMBER in line:
            line = line.replace(H3_AMBER, H3_AMBER_NEW)
        for old, new in CLASS_MAP:
            if old in line:
                line = line.replace(old, new)
        if line != lines[i]:
            lines[i] = line
            count += 1
AP.append(f"detail view: {count} MPT lines recoloured")

s = "".join(lines)
s = rep(s,
'''          const isDptGallery = ["PIPELINE_DPT", "VESSEL_DPT", "TANK_DPT"].includes(report.reportType);''',
'''          const isDptGallery = ["PIPELINE_DPT", "VESSEL_DPT", "TANK_DPT",
            "PIPELINE_MPT", "VESSEL_MPT", "TANK_MPT"].includes(report.reportType);''')
open(P, "w", encoding="utf-8").write(s)

# ─────────────────────────── Form ───────────────────────────
P = "src/components/views/pipeline-report-form-view.tsx"
lines = open(P, encoding="utf-8").read().splitlines(keepends=True)

RANGES = [(6373, 6729), (8723, 9079), (9972, 10247)]  # VESSEL/TANK/PIPELINE MPT step 2
count = 0
for lo, hi in RANGES:
    for i in range(lo - 1, min(hi, len(lines))):
        line = lines[i]
        if H3_ORANGE in line:
            line = line.replace(H3_ORANGE, H3_ORANGE_NEW)
        if H3_AMBER in line:
            line = line.replace(H3_AMBER, H3_AMBER_NEW)
        for old, new in CLASS_MAP:
            if old in line:
                line = line.replace(old, new)
        if line != lines[i]:
            lines[i] = line
            count += 1
AP.append(f"form step-2: {count} MPT lines recoloured")

s = "".join(lines)
# type-selector chips for the three MPT types → blue family (DPT-adjacent)
s = rep(s,
'''    step2Label: "MPT Observations",
    accent: "border-orange-500 text-orange-700",''',
'''    step2Label: "MPT Observations",
    accent: "border-blue-500 text-blue-700",''')
s = rep(s,
'''    step2Label: "MPT Details",
    accent: "border-orange-500 text-orange-700",''',
'''    step2Label: "MPT Details",
    accent: "border-blue-500 text-blue-700",''')
s = rep(s,
'''    step2Label: "MPT Details",
    accent: "border-amber-500 text-amber-700",''',
'''    step2Label: "MPT Details",
    accent: "border-blue-500 text-blue-700",''')
open(P, "w", encoding="utf-8").write(s)

print("M1 edits:")
for a in AP:
    print("  ✓", a)
