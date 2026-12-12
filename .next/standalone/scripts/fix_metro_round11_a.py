#!/usr/bin/env python3
"""Round 11 — Metro standardization (DPT focus) + Review workflow.

A. metro-form.ts — DPT Penetrant/Developing Time defaults "10 MIN" → "" (no
   auto-populated value; empty stays empty).
B. metro-report-form-ui.tsx — FieldInput gains a fixed, non-editable `unit`
   suffix rendered beside the input.
C. metro-report-form-view.tsx — both DPT time fields use numericOnly + the
   fixed "min" unit; the Save Draft / Save & Submit for Review buttons are
   replaced by the P/V/T-style "Review Report" button (saves the draft and
   opens the review/preview screen — submission continues from there, same
   workflow as the 12 Piping/Vessel/Tank reports).
D. metro-report.ts — DPT PDF: company address removed; headerBlock rebuilt so
   the logo cell never has a border drawn through it (address layout keeps
   the full-width heading row BELOW the logo; no-address layout stacks name +
   heading beside the logo); time values print as "<n> MIN" when numeric
   (legacy "10 MIN" values unchanged, empty stays empty); table alignment:
   Date of Inspection / Location label column widened (no mid-word wrap),
   surface-condition key cells widened ("Machined" fits), stage grid and
   results Sl.No column widened, Weld Type/Configuration gets a clean break.
E. metro-report-detail-view.tsx — preview mirrors all of it (minutes suffix,
   address only for MPT/UT).
"""
# ── A. defaults ──
P = "src/lib/metro-form.ts"
s = open(P).read()
old = '''    penetrantTime: "10 MIN",
    developingTime: "10 MIN",'''
if old in s:
    s = s.replace(old, '''    penetrantTime: "",
    developingTime: "",''')
    print("  (defaults already cleared)" if old not in s else "")
open(P, "w").write(s)
print("A. defaults cleared")

# ── B. FieldInput unit suffix ──
P = "src/components/views/metro-report-form-ui.tsx"
s = open(P).read()
old = '''export function FieldInput({
  label,
  value,
  onChange,
  placeholder,
  className,
  type = "text",
  readOnly = false,
  numericOnly = false,
}: {
  label: string;
  value: string;
  onChange?: (v: string) => void;
  placeholder?: string;
  className?: string;
  type?: string;
  // Fixed / auto-filled field (e.g. the synchronized Report Header values in
  // General Report Information) — displayed like a field but not editable.
  readOnly?: boolean;
  // Strict numeric field: rejects letters / text while typing or pasting.
  numericOnly?: boolean;
}) {
  return (
    <div className={`space-y-1 ${className ?? ""}`}>
      <Label className="text-xs font-semibold text-zinc-700">{label}</Label>
      <Input
        type={type}
        inputMode={numericOnly ? "decimal" : undefined}
        value={value}
        placeholder={placeholder}
        onChange={(e) => onChange?.(numericOnly ? sanitizeNumericInput(e.target.value) : e.target.value)}
        readOnly={readOnly}
        className={`h-8 text-sm ${readOnly ? "cursor-not-allowed bg-zinc-50 text-zinc-600" : ""}`}
      />
    </div>
  );
}'''
new = '''export function FieldInput({
  label,
  value,
  onChange,
  placeholder,
  className,
  type = "text",
  readOnly = false,
  numericOnly = false,
  unit,
}: {
  label: string;
  value: string;
  onChange?: (v: string) => void;
  placeholder?: string;
  className?: string;
  type?: string;
  // Fixed / auto-filled field (e.g. the synchronized Report Header values in
  // General Report Information) — displayed like a field but not editable.
  readOnly?: boolean;
  // Strict numeric field: rejects letters / text while typing or pasting.
  numericOnly?: boolean;
  // Fixed unit shown beside the input (e.g. "min") — display only, the user
  // types just the numeric value and cannot edit the unit.
  unit?: string;
}) {
  const input = (
    <Input
      type={type}
      inputMode={numericOnly ? "decimal" : undefined}
      value={value}
      placeholder={placeholder}
      onChange={(e) => onChange?.(numericOnly ? sanitizeNumericInput(e.target.value) : e.target.value)}
      readOnly={readOnly}
      className={`h-8 text-sm ${readOnly ? "cursor-not-allowed bg-zinc-50 text-zinc-600" : ""}`}
    />
  );
  return (
    <div className={`space-y-1 ${className ?? ""}`}>
      <Label className="text-xs font-semibold text-zinc-700">{label}</Label>
      {unit ? (
        <div className="flex items-center gap-2">
          <div className="min-w-0 flex-1">{input}</div>
          <span className="shrink-0 text-xs font-semibold text-zinc-500">{unit}</span>
        </div>
      ) : (
        input
      )}
    </div>
  );
}'''
assert s.count(old) == 1
s = s.replace(old, new)
open(P, "w").write(s)
print("B. FieldInput unit suffix")

# ── C. form view: time fields + Review button ──
P = "src/components/views/metro-report-form-view.tsx"
s = open(P).read()

old = '''<FieldInput label="Penetrant Time" numericOnly value={String(state.penetrantTime ?? "")} onChange={(v) => set("penetrantTime", v)} placeholder="e.g. 10" />'''
assert s.count(old) == 1
s = s.replace(old, '''<FieldInput label="Penetrant Time" numericOnly unit="min" value={String(state.penetrantTime ?? "")} onChange={(v) => set("penetrantTime", v)} placeholder="Enter minutes" />''')
old = '''<FieldInput label="Developing Time" numericOnly value={String(state.developingTime ?? "")} onChange={(v) => set("developingTime", v)} placeholder="e.g. 10" />'''
assert s.count(old) == 1
s = s.replace(old, '''<FieldInput label="Developing Time" numericOnly unit="min" value={String(state.developingTime ?? "")} onChange={(v) => set("developingTime", v)} placeholder="Enter minutes" />''')

# saveDraft: navigate to the review/preview screen instead of submitting
old = '''  async function saveDraft(submitAfterSave = false) {
    if (!report) return;
    setError("");
    setSaving(true);
    try {
      await apiFetch(`/api/metro-inspections/${report.id}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          reportNumber: reportNumber.trim(),
          location: location.trim(),
          inspectorName: inspectorName.trim(),
          inspectionDate,
          formState: state,
        }),
      });
      if (submitAfterSave) {
        setSubmitting(true);
        await apiFetch(`/api/metro-inspections/${report.id}/actions`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ action: "submit" }),
        });
      }
      refresh();
      goToMyDashboard();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to save report");
    } finally {
      setSaving(false);
      setSubmitting(false);
    }
  }'''
new = '''  // Saves the draft, then (like the Piping/Vessel/Tank "Review Report"
  // button) opens the review/preview screen — the existing submission and
  // approval process continues from there.
  async function saveDraft(after: "dashboard" | "review" = "dashboard") {
    if (!report) return;
    setError("");
    setSaving(true);
    try {
      await apiFetch(`/api/metro-inspections/${report.id}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          reportNumber: reportNumber.trim(),
          location: location.trim(),
          inspectorName: inspectorName.trim(),
          inspectionDate,
          formState: state,
        }),
      });
      refresh();
      if (after === "review") useAppStore.getState().openMetroReport(report.id);
      else goToMyDashboard();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to save report");
    } finally {
      setSaving(false);
    }
  }'''
assert s.count(old) == 1
s = s.replace(old, new)

# button bar: Cancel + Review Report only
old = '''      {/* Save / submit */}
      <div className="flex items-center gap-2">
        <Button variant="ghost" onClick={() => useAppStore.getState().openMetroReport(report.id)}>
          <ArrowLeft className="mr-2 h-4 w-4" /> Cancel
        </Button>
        <Button onClick={() => void saveDraft(false)} disabled={saving}>
          {saving ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <Save className="mr-2 h-4 w-4" />}
          Save Draft
        </Button>
        <Button onClick={() => void saveDraft(true)} disabled={saving || submitting}>
          {submitting ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <Send className="mr-2 h-4 w-4" />}
          Save & Submit for Review
        </Button>
      </div>'''
new = '''      {/* Review — same design/behaviour as the Piping/Vessel/Tank reports:
          save the draft and open the review/preview screen; submission and
          approval continue from there with the existing workflow. */}
      <div className="flex items-center gap-2">
        <Button variant="ghost" onClick={() => useAppStore.getState().openMetroReport(report.id)}>
          <ArrowLeft className="mr-2 h-4 w-4" /> Cancel
        </Button>
        <Button onClick={() => void saveDraft("review")} disabled={saving}>
          {saving ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : null}
          Review Report <ArrowRight className="ml-2 h-4 w-4" />
        </Button>
      </div>'''
assert s.count(old) == 1, "button bar not found"
s = s.replace(old, new)

# imports / state cleanup: Send + submitting no longer used
old_imp = 'import { ArrowLeft, Loader2, Plus, RotateCcw, Save, Send, Trash2, X } from "lucide-react";'
assert s.count(old_imp) == 1
s = s.replace(old_imp, 'import { ArrowLeft, ArrowRight, Loader2, Plus, RotateCcw, Save, Trash2, X } from "lucide-react";')
assert "submitting" in s
s = s.replace('  const [submitting, setSubmitting] = useState(false);\n', '')
assert "submitting" not in s, "submitting references remain"
open(P, "w").write(s)
print("C. form view: numeric time fields + Review Report button")
