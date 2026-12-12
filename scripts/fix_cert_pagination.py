#!/usr/bin/env python3
"""Certificate pagination fix (pipeline-report.ts):

1. ALL report types use ONE continuous two-per-page certificate flow
   (the old code applied it to DPT only; every other type used a legacy
   per-category path whose lone certificates got FULL-page slots).
2. A certificate slot is always a HALF-page slot — a final lone
   certificate occupies the top half at the same size as every other
   certificate; the bottom half stays empty. Never enlarged.
"""
import sys

P = "src/lib/pdf/pipeline-report.ts"
src = open(P).read()
lines = src.split("\n")


def find(pred, start=0):
    for i in range(start, len(lines)):
        if pred(lines[i]):
            return i
    return -1


# ── 1. drop the isDptCertFlow conditional (opener) ──
i_open = find(lambda l: l.strip().startswith("const isDptCertFlow ="))
assert i_open > 0, "isDptCertFlow not found"
assert "PIPELINE_DPT" in lines[i_open + 1], "unexpected isDptCertFlow shape"
assert lines[i_open + 2].strip().startswith("// DPT reports use the continuous"), "comment line"
assert lines[i_open + 3].strip().startswith("// report types keep the previous"), "comment line 2"
assert lines[i_open + 4].strip() == "if (isDptCertFlow) {", "if opener"
new_comment = [
    "    // ALL report types use the ONE continuous two-per-page certificate",
    "    // flow below — every certificate gets the same half-page slot and",
    "    // layout; a final lone certificate occupies the TOP half at the",
    "    // same size (bottom half empty), never a full-page enlargement.",
]
lines[i_open : i_open + 5] = new_comment

# ── 2. drop the else-opener that closes the old if + opens legacy path ──
i_else = find(lambda l: l.rstrip() == "    } else {" and "LEGACY (non-DPT)" in lines[find(lambda x: "LEGACY (non-DPT)" in x, max(0, i_open))])
# simpler: find the legacy marker, then walk back to its `    } else {`
i_legacy = find(lambda l: "── LEGACY (non-DPT) certificate rendering" in l)
assert i_legacy > 0, "legacy marker not found"
i_else = i_legacy - 1
assert lines[i_else].rstrip() == "    } else {", f"unexpected line before legacy marker: {lines[i_else]!r}"

# find the end of the else block: the line `    }` that precedes the
# "After certificates, set y to pageMaxY so any following" comment
i_after = find(lambda l: "After certificates, set y to pageMaxY so any following" in l, i_legacy)
assert i_after > 0, "after-certificates comment not found"
i_close = i_after - 1
assert lines[i_close].rstrip() == "    }", f"unexpected else closer: {lines[i_close]!r}"

# delete else-opener .. else-closer inclusive (legacy branch gone)
del lines[i_else : i_close + 1]

# ── 3. lone certificate → SAME half-page slot as a pair ──
i_slot = find(lambda l: l.strip().startswith("const slotH = twoUp ?") and "availH" in l)
assert i_slot > 0, "flow slotH line not found"
assert "1 certificate" in lines[i_slot - 1], f"unexpected comment above slotH: {lines[i_slot - 1]!r}"
lines[i_slot - 1 : i_slot + 1] = [
    "      // EVERY certificate — in a pair or alone — gets the same",
    "      // half-page slot, so a final lone certificate keeps exactly the",
    "      // size of the certificates above it (bottom half stays empty).",
    "      const slotH = Math.floor((availH - CERT_GAP) / 2);",
]

# ── 4. multi-page-PDF straddle: partner cert on a fresh page also uses
#      the half-page slot (same size, top half), never the full area ──
i_full = find(lambda l: "usableW, pageMaxY - contentTopY, sectionHeadingFor(pair[1])" in l)
assert i_full > 0, "straddle full-area call not found"
lines[i_full] = lines[i_full].replace(
    "usableW, pageMaxY - contentTopY, sectionHeadingFor(pair[1])",
    "usableW, Math.floor((pageMaxY - contentTopY - CERT_GAP) / 2), sectionHeadingFor(pair[1])",
)

open(P, "w").write("\n".join(lines))
print("certificate pagination unified + half-page slot enforced")
print(f"  removed legacy branch: lines {i_else + 1}..{i_close + 1} (old numbering)")
