#!/usr/bin/env python3
"""Round-5 MPT fixes (duplicate section already removed in round 3 —
verified singular everywhere; this hardens the remaining numeric/units work):

1. API: extract the leading number from legacy "5mm"-style joints values
   instead of dropping them to null ("Five joints" still → null). Strict
   numeric-only preserved.
2. Form: sanitize legacy noOfJoints text when LOADING saved rows (piping
   DPT/MPT observations, vessel MPT rows, tank MPT rows).
3. Form: piping MPT "Indication Size" free-text input → UnitSuffixInput with
   the FIXED non-editable "mm" suffix + numeric-only typing (the unit is
   never stored, never doubled).
4. PDF: joints cells print digits only; indication-size cells lose a typed
   "mm" suffix (the column header carries the unit) — across the piping MPT
   results table, vessel/tank MPT detail tables and the shared DPT results
   table.
"""
import sys

def patch(path, replacements, label):
    s = open(path).read()
    for i, (old, new, cnt) in enumerate(replacements):
        n = s.count(old)
        if n == 0 and s.count(new) >= cnt:
            continue  # already applied
        if n != cnt:
            print(f"[{label}] anchor #{i}: found {n}x, want {cnt}: {old[:90]!r}")
            sys.exit(1)
        s = s.replace(old, new)
    open(path, "w").write(s)
    print(f"[{label}] {len(replacements)} edits applied")

def patch_nth(path, anchor, new, nth, label):
    s = open(path).read()
    if new in s and s.count(anchor) < nth:
        print(f"[{label}] already applied, skipping")
        return
    n = s.count(anchor)
    if n < nth:
        print(f"[{label}] anchor found {n}x, need occurrence {nth}")
        sys.exit(1)
    idx = -1
    for _ in range(nth):
        idx = s.index(anchor, idx + 1)
    s = s[:idx] + new + s[idx + len(anchor):]
    open(path, "w").write(s)
    print(f"[{label}] occurrence {nth}/{n} replaced")

# ── 1. API: leading-number extraction for legacy "5mm" joints values ──
EXTRACT = '''function normalizeJoints(v: unknown): string | null {
  const s = String(v ?? "").trim();
  return /^[0-9]+(\\.[0-9]+)?$/.test(s) ? s : null;
}'''
EXTRACT_NEW = '''function normalizeJoints(v: unknown): string | null {
  const s = String(v ?? "").trim();
  if (/^[0-9]+(\\.[0-9]+)?$/.test(s)) return s;
  // Legacy free-text values: keep a leading number ("5mm" → "5"), reject
  // pure words ("Five joints" → null). Never stores a unit or words.
  const m = /^([0-9]+(\\.[0-9]+)?)/.exec(s);
  return m ? m[1] : null;
}'''

for path, label in [
    ("src/app/api/pipeline-inspections/[id]/dpt-observations/route.ts", "api-obs-create"),
    ("src/app/api/pipeline-inspections/[id]/dpt-observations/[oid]/route.ts", "api-obs-update"),
]:
    patch(path, [(EXTRACT, EXTRACT_NEW, 1)], label)

ROWS_OLD = '''      if (r && typeof r === "object" && "noOfJoints" in r) {
        const s = String(r.noOfJoints ?? "").trim();
        return { ...r, noOfJoints: /^[0-9]+(\\.[0-9]+)?$/.test(s) ? s : null };
      }
      return r;'''
ROWS_NEW = '''      if (r && typeof r === "object" && "noOfJoints" in r) {
        const s = String(r.noOfJoints ?? "").trim();
        if (/^[0-9]+(\\.[0-9]+)?$/.test(s)) return { ...r, noOfJoints: s };
        // Legacy free-text: keep a leading number ("5mm" → "5"), drop words.
        const m = /^([0-9]+(\\.[0-9]+)?)/.exec(s);
        return { ...r, noOfJoints: m ? m[1] : null };
      }
      return r;'''
for path, label in [
    ("src/app/api/pipeline-inspections/route.ts", "api-post-rows"),
    ("src/app/api/pipeline-inspections/[id]/route.ts", "api-put-rows"),
]:
    patch(path, [(ROWS_OLD, ROWS_NEW, 1)], label)

# ── 2. Form: sanitize legacy joints text at LOAD time ──
FORM = "src/components/views/pipeline-report-form-view.tsx"
patch(FORM, [
    # Piping DPT + Piping MPT observations loader
    ('''            weldDimension: o.weldDimension ?? "",
            noOfJoints: o.noOfJoints ?? "",''',
     '''            weldDimension: o.weldDimension ?? "",
            // Legacy rows may carry text ("5mm", "Five joints") from before
            // the field became numeric-only — sanitize on load so the form
            // never shows words in a joints field. Saved reports keep their
            // other values untouched.
            noOfJoints: sanitizeNumericInput(String(o.noOfJoints ?? "")),''', 1),
    # Vessel MPT rows loader
    ('''        weldDimension: String(r.weldDimension ?? ""),
        noOfJoints: String(r.noOfJoints ?? ""),
        indicationSize: String(r.indicationSize ?? ""),
        observationResult: String(r.observationResult ?? ""),
      }));
    }
  } catch {}
  return [];
}

// ─── VESSEL WELD SCAN ───''',
     '''        weldDimension: String(r.weldDimension ?? ""),
        // Numeric-only on load: strip anything a legacy row stored beyond
        // the leading number ("5mm" → "5", "Five joints" → "").
        noOfJoints: sanitizeNumericInput(String(r.noOfJoints ?? "").replace(/^\\s*[^0-9]*/, "").match(/^\\d+(\\.\\d+)?/)?.[0] ?? ""),
        indicationSize: String(r.indicationSize ?? ""),
        observationResult: String(r.observationResult ?? ""),
      }));
    }
  } catch {}
  return [];
}

// ─── VESSEL WELD SCAN ───''', 1),
], "form-load")

# Tank MPT rows loader (the remaining occurrence after the vessel edit)
patch_nth(FORM, '''        noOfJoints: String(r.noOfJoints ?? ""),''',
     '''        // Numeric-only on load (legacy text rows display clean).
        noOfJoints: sanitizeNumericInput(String(r.noOfJoints ?? "").replace(/^\\s*[^0-9]*/, "").match(/^\\d+(\\.\\d+)?/)?.[0] ?? ""),''', 1, "tank-load")

# ── 3. Form: piping MPT Indication Size → fixed mm suffix ──
patch(FORM, [
    ('''                      <Input type="text" className="h-8 text-xs text-center"
                        value={obs.indicationSize}
                        onChange={(e) => updateDptObservation(idx, { indicationSize: e.target.value })}
                        placeholder="—"
                      />''',
     '''                      {/* Fixed mm unit: the suffix is part of the field —
                          never editable, never stored in the value, never
                          doubled; the input accepts digits only. */}
                      <UnitSuffixInput
                        unit="mm"
                        numericOnly
                        inputClassName="h-8 text-xs text-center"
                        value={obs.indicationSize}
                        onChange={(v) => updateDptObservation(idx, { indicationSize: v })}
                        placeholder="e.g. 5"
                      />''', 1),
], "piping-mpt-size")

# ── 4. PDF: digits-only joints + mm-stripped size cells ──
PDF = "src/lib/pdf/pipeline-report.ts"
patch(PDF, [
    ('''function stripMmSuffix(value: string): string {
  return String(value ?? "").trim().replace(/\\s*mm\\s*$/i, "").trim();
}''',
     '''function stripMmSuffix(value: string): string {
  return String(value ?? "").trim().replace(/\\s*mm\\s*$/i, "").trim();
}

// No. of Joints is a count: print digits only. Legacy rows saved before the
// field became numeric-only may carry "5mm" or "Five joints" — the stored
// report is untouched, but a joints cell can never display words.
function pdfDigitsOnly(value: string): string {
  return String(value ?? "").replace(/[^0-9]/g, "");
}''', 1),
], "pdf-helper")

patch_nth(PDF, '''        joints: String(o.noOfJoints ?? ""),''',
     '''        joints: pdfDigitsOnly(String(o.noOfJoints ?? "")),''', 1, "results-joints-1")
patch_nth(PDF, '''        joints: String(o.noOfJoints ?? ""),''',
     '''        joints: pdfDigitsOnly(String(o.noOfJoints ?? "")),''', 1, "results-joints-2")
patch_nth(PDF, '''        joints: String(o.noOfJoints ?? ""),''',
     '''        joints: pdfDigitsOnly(String(o.noOfJoints ?? "")),''', 1, "results-joints-3")
patch_nth(PDF, '''        size: formatWithUnit(String(o.indicationSize ?? ""), "mm"),''',
     '''        size: formatWithUnit(stripMmSuffix(String(o.indicationSize ?? "")), "mm"),''', 1, "results-size")

patch(PDF, [
    ('''    else if (i === 3) text = obs.noOfJoints ?? "—";
    else if (i === 4) text = obs.indicationSize ?? "—";''',
     '''    else if (i === 3) text = pdfDigitsOnly(String(obs.noOfJoints ?? "")) || "—";
    else if (i === 4) text = stripMmSuffix(String(obs.indicationSize ?? "")) || "—";''', 1),
], "pdf-dptrow")

patch_nth(PDF, '''          obs.noOfJoints ?? "—",
          obs.indicationSize ?? "—",''',
     '''          pdfDigitsOnly(String(obs.noOfJoints ?? "")) || "—",
          stripMmSuffix(String(obs.indicationSize ?? "")) || "—",''', 1, "vmpt-cells")
patch_nth(PDF, '''          obs.noOfJoints ?? "—",
          obs.indicationSize ?? "—",''',
     '''          pdfDigitsOnly(String(obs.noOfJoints ?? "")) || "—",
          stripMmSuffix(String(obs.indicationSize ?? "")) || "—",''', 1, "tmpt-cells")

print("ROUND-5 PATCHES OK")
