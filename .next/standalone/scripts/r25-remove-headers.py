# r25-remove-headers.py — remove grouped section-header bars from the
# Vessel/Tank data-entry forms and their PDFs, keeping every data row.
# FORM: pipeline-report-form-view.tsx — 22 inline gray bars (General
# Information / Equipment Details / Cable Details / Calibration Details /
# Other Testing Parameters) in the VESSEL_MPT / VESSEL_WELD_SCAN /
# VESSEL_UTM / TANK_MPT / TANK_WELD_SCAN / TANK_UTM branches, plus the
# subsection() helper + 4 calls in MptParamRows (Surface & Preparation /
# Equipment Details / Testing Method / Testing Timing & Interpretation;
# the component is used only by Vessel/Tank forms).
# PDF: pipeline-report.ts — the draw*GroupHeader call lines and helper
# definitions for Vws/Utm/Tws/Tutm (same unwanted headers); the UTM
# calls also register the TOC sub-entries, so removing them removes both.
import re, subprocess

FORM = "src/components/views/pipeline-report-form-view.tsx"
PDF = "src/lib/pdf/pipeline-report.ts"

def load(path):
    return open(path).readlines()

def save(path, lines):
    open(path, "w").writelines(lines)

# ── FORM: inline section bars ─────────────────────────────────────────
lines = load(FORM)
removed_bars = []
i = 0
while i < len(lines):
    if i + 1 >= 6376 and "font-semibold text-xs tracking-wide" in lines[i] and "colSpan" in lines[i]:
        j = i
        while j > 0 and "<tr" not in lines[j]:
            j -= 1
        seg = "".join(lines[j:i + 1])
        assert seg.count("<tr") == 1 and "</tr" not in seg and "<td" not in seg[:seg.find("<td")] if "<td" in seg else True
        k = i
        while "</tr>" not in lines[k]:
            k += 1
        label = re.search(r">\s*\n?\s*([A-Za-z&/ ()0-9]+?)\s*\n?\s*</td>", "".join(lines[i:k + 1]))
        removed_bars.append((j + 1, label.group(1).strip() if label else "?"))
        # drop an immediately preceding ─── comment
        start = j
        if start > 0 and lines[start - 1].strip().startswith("{/*") and "───" in lines[start - 1]:
            start -= 1
        del lines[start:k + 1]
        i = start
        continue
    i += 1

# ── FORM: MptParamRows subsection helper + calls ─────────────────────
sub_calls = [n for n, l in enumerate(lines) if "{subsection(" in l]
assert all(1500 <= n <= 1750 for n in sub_calls), f"subsection calls outside MptParamRows: {sub_calls}"
helper_start = next(n for n, l in enumerate(lines) if "const subsection = (label: string) => (" in l)
helper_end = helper_start
while ");" not in lines[helper_end]:
    helper_end += 1
for n in sorted(sub_calls, reverse=True):
    del lines[n]
# re-locate helper (lines shifted) and delete it
helper_start = next(n for n, l in enumerate(lines) if "const subsection = (label: string) => (" in l)
helper_end = helper_start
while ");" not in lines[helper_end]:
    helper_end += 1
del lines[helper_start:helper_end + 1]
print(f"FORM: {len(removed_bars)} inline bars removed, {len(sub_calls)} subsection calls + helper removed")
for ln, label in removed_bars:
    print(f"   - line {ln}: {label}")
save(FORM, lines)

# ── PDF: group header calls + helper definitions ─────────────────────
plines = load(PDF)
calls = []
for n, l in enumerate(plines):
    m = re.search(r'(drawVwsGroupHeader|drawUtmGroupHeader|drawTwsGroupHeader|drawTutmGroupHeader)\("', l)
    if m:
        calls.append((n + 1, m.group(1), l.strip()[:70]))
for n in sorted((n - 1 for n, _, _ in calls), reverse=True):
    del plines[n]
helpers = []
for name in ["drawVwsGroupHeader", "drawUtmGroupHeader", "drawTwsGroupHeader", "drawTutmGroupHeader"]:
    s = next(n for n, l in enumerate(plines) if f"const {name} = (title: string) => {{" in l)
    e = s
    while not plines[e].rstrip().endswith("};"):
        e += 1
    helpers.append((name, s + 1, e + 1, e - s + 1))
    del plines[s:e + 1]
    # collapse a leftover doubled blank line pair
    if plines[s].strip() == "" and s > 0 and plines[s - 1].strip() == "":
        del plines[s]
print(f"PDF: {len(calls)} group-header calls removed (with UTM TOC sub-entries)")
for n, name, txt in calls:
    print(f"   - line {n}: {txt}")
for name, s, e, cnt in helpers:
    print(f"   - helper {name} lines {s}-{e} ({cnt} lines) removed")
save(PDF, plines)
print("done")
