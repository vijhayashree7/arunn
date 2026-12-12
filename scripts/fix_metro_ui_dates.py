#!/usr/bin/env python3
"""Metro forms: calendar/date picker for EVERY date field.

Adds a FieldDate control (popover calendar built on the app's existing
shadcn Calendar + react-day-picker) to metro-report-form-ui.tsx and converts
all Metro date fields in metro-report-form-view.tsx to it:
  - the 11 fields already using type="date" (native control) become real
    calendar pickers;
  - the plain-text date fields (DPT "Date", WPQT "Date", WPQT "Date of
    Issue") become calendar pickers too — no Metro date field is left as a
    plain text input;
  - "Date and Place of Test" (WPQT) is a combined free-text field (date AND
    place) and stays a text input — a calendar cannot fill the place part,
    and splitting it would change the report fields and saved data.

Values stay strings: picker selection stores yyyy-MM-dd (the same format the
native date inputs produced), so saving/PDF generation/persistence are
unchanged. Legacy saved values (dd.mm.yyyy, dd-MMM-yyyy, …) are parsed for
the calendar and displayed verbatim when unparseable, preserving data.
"""
UI = "src/components/views/metro-report-form-ui.tsx"
VIEW = "src/components/views/metro-report-form-view.tsx"

# ── 1. FieldDate component in the shared UI module ──
src = open(UI).read()

old_imports = '''import { useRef, useState } from "react";
import { ImagePlus, Loader2, RefreshCw, Trash2, Upload } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";'''
new_imports = '''import { useRef, useState } from "react";
import { CalendarIcon, ImagePlus, Loader2, RefreshCw, Trash2, Upload, X } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Calendar } from "@/components/ui/calendar";
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from "@/components/ui/popover";'''
assert src.count(old_imports) == 1
src = src.replace(old_imports, new_imports)

field_date = '''
// ─── Calendar date picker ─────────────────────────────────────────────
// Every Metro date field uses this control: a proper calendar picker
// (popover + react-day-picker), never a plain text input. Values are
// stored as yyyy-MM-dd strings — the same format the native date inputs
// produced — so saving, persistence and PDF generation are unchanged.
// Legacy saved values in other formats are parsed for the calendar and
// shown verbatim when they cannot be parsed (existing data preserved).

const MONTHS = ["jan", "feb", "mar", "apr", "may", "jun",
  "jul", "aug", "sep", "oct", "nov", "dec"];

/** Parse the value formats Metro fields may hold (new picker values and
 *  legacy free text) into a Date for the calendar. */
function parseMetroDate(value: string): Date | undefined {
  const s = (value ?? "").trim();
  if (!s) return undefined;
  let m = /^(\\d{4})-(\\d{1,2})-(\\d{1,2})$/.exec(s); // yyyy-MM-dd
  if (m) return new Date(+m[1], +m[2] - 1, +m[3]);
  m = /^(\\d{1,2})[.\\/-](\\d{1,2})[.\\/-](\\d{4})$/.exec(s); // dd.mm.yyyy etc.
  if (m) return new Date(+m[3], +m[2] - 1, +m[1]);
  m = /^(\\d{1,2})[.\\/-]([A-Za-z]{3,})[.\\/-](\\d{4})$/.exec(s); // 26-May-2026
  if (m) {
    const mo = MONTHS.indexOf(m[2].slice(0, 3).toLowerCase());
    if (mo >= 0) return new Date(+m[3], mo, +m[1]);
  }
  const d = new Date(s);
  return isNaN(d.getTime()) ? undefined : d;
}

function toMetroIsoDate(d: Date): string {
  const dd = String(d.getDate()).padStart(2, "0");
  const mm = String(d.getMonth() + 1).padStart(2, "0");
  return `${d.getFullYear()}-${mm}-${dd}`;
}

function formatMetroDate(value: string): string {
  const d = parseMetroDate(value);
  if (!d) return value;
  return `${String(d.getDate()).padStart(2, "0")}-` +
    `${d.toLocaleString("en-GB", { month: "short" })}-${d.getFullYear()}`;
}

export function FieldDate({
  label,
  value,
  onChange,
  className,
  disabled = false,
}: {
  label: string;
  value: string;
  onChange?: (v: string) => void;
  className?: string;
  disabled?: boolean;
}) {
  const [open, setOpen] = useState(false);
  const parsed = parseMetroDate(value);
  return (
    <div className={`space-y-1 ${className ?? ""}`}>
      <Label className="text-xs font-semibold text-zinc-700">{label}</Label>
      <Popover open={open} onOpenChange={setOpen}>
        <PopoverTrigger asChild>
          <Button
            type="button"
            variant="outline"
            disabled={disabled}
            className={`h-8 w-full justify-start text-left text-sm font-normal ${value ? "" : "text-zinc-400"}`}
          >
            <CalendarIcon className="mr-2 h-3.5 w-3.5 shrink-0 text-zinc-500" />
            {value ? formatMetroDate(value) : "Pick a date"}
          </Button>
        </PopoverTrigger>
        <PopoverContent className="w-auto p-0" align="start">
          <Calendar
            mode="single"
            selected={parsed}
            defaultMonth={parsed}
            captionLayout="dropdown"
            onSelect={(d) => {
              onChange?.(d ? toMetroIsoDate(d) : "");
              setOpen(false);
            }}
          />
          {value ? (
            <div className="flex justify-end border-t px-1 py-1">
              <Button
                type="button"
                size="sm"
                variant="ghost"
                className="h-7 text-xs text-red-600"
                onClick={() => {
                  onChange?.("");
                  setOpen(false);
                }}
              >
                <X className="mr-1 h-3 w-3" /> Clear
              </Button>
            </div>
          ) : null}
        </PopoverContent>
      </Popover>
    </div>
  );
}
'''
anchor = "export function FieldSelect({"
assert src.count(anchor) == 1
src = src.replace(anchor, field_date + "\n" + anchor)
open(UI, "w").write(src)

# ── 2. Convert every Metro date field to FieldDate ──
v = open(VIEW).read()

# import the new control into the multi-line metro-form-ui import block
old_imp = 'import {\n  METRO_TYPE_LABELS,'
assert v.count(old_imp) == 1, "metro-ui import block not found"
v = v.replace(old_imp, 'import {\n  FieldDate,\n  METRO_TYPE_LABELS,', 1)

replacements = [
    # MPT: inspection date + sign-off dates
    ('<FieldInput label="Inspection Date" value={inspectionDate} onChange={setInspectionDate} type="date" />',
     '<FieldDate label="Inspection Date" value={inspectionDate} onChange={setInspectionDate} />'),
    ('<FieldInput label="Date" value={String(signOff.inspectedDate ?? "")} onChange={(v) => set("signOff", { ...signOff, inspectedDate: v })} type="date" />',
     '<FieldDate label="Date" value={String(signOff.inspectedDate ?? "")} onChange={(v) => set("signOff", { ...signOff, inspectedDate: v })} />'),
    ('<FieldInput label="Date" value={String(signOff.approvedDate ?? "")} onChange={(v) => set("signOff", { ...signOff, approvedDate: v })} type="date" />',
     '<FieldDate label="Date" value={String(signOff.approvedDate ?? "")} onChange={(v) => set("signOff", { ...signOff, approvedDate: v })} />'),
    # DPT: inspection date, the plain-text "Date", date of inspection, approval date
    ('<FieldInput label="Inspection Date" value={String(state.inspectionDate ?? "")} onChange={(v) => set("inspectionDate", v)} type="date" />',
     '<FieldDate label="Inspection Date" value={String(state.inspectionDate ?? "")} onChange={(v) => set("inspectionDate", v)} />'),
    ('<FieldInput label="Date" value={String(state.date ?? "")} onChange={(v) => set("date", v)} />',
     '<FieldDate label="Date" value={String(state.date ?? "")} onChange={(v) => set("date", v)} />'),
    ('<FieldInput label="Date of Inspection" value={String(state.dateOfInspection ?? "")} onChange={(v) => set("dateOfInspection", v)} type="date" />',
     '<FieldDate label="Date of Inspection" value={String(state.dateOfInspection ?? "")} onChange={(v) => set("dateOfInspection", v)} />'),
    ('<FieldInput label="Date" value={String(state.approvalDate ?? "")} onChange={(v) => set("approvalDate", v)} type="date" />',
     '<FieldDate label="Date" value={String(state.approvalDate ?? "")} onChange={(v) => set("approvalDate", v)} />'),
    # UT: test date + calibration due date + inspected date
    ('<FieldInput label="Test Date" value={String(state.testDate ?? "")} onChange={(v) => set("testDate", v)} type="date" />',
     '<FieldDate label="Test Date" value={String(state.testDate ?? "")} onChange={(v) => set("testDate", v)} />'),
    ('<FieldInput label="Calibration Due Date" value={String(ufd.calibrationDueDate ?? "")} onChange={(v) => setNested("ufd", "calibrationDueDate", v)} type="date" />',
     '<FieldDate label="Calibration Due Date" value={String(ufd.calibrationDueDate ?? "")} onChange={(v) => setNested("ufd", "calibrationDueDate", v)} />'),
    ('<FieldInput label="Date" value={String(state.inspectedDate ?? "")} onChange={(v) => set("inspectedDate", v)} type="date" />',
     '<FieldDate label="Date" value={String(state.inspectedDate ?? "")} onChange={(v) => set("inspectedDate", v)} />'),
    # WPQT: plain-text "Date", "Date of Issue", accepted-by date
    ('<FieldInput label="Date of Issue" value={String(state.dateOfIssue ?? "")} onChange={(v) => set("dateOfIssue", v)} />',
     '<FieldDate label="Date of Issue" value={String(state.dateOfIssue ?? "")} onChange={(v) => set("dateOfIssue", v)} />'),
    ('<FieldInput label="Accepted By — Date" value={String(state.acceptedDate ?? "")} onChange={(v) => set("acceptedDate", v)} type="date" />',
     '<FieldDate label="Accepted By — Date" value={String(state.acceptedDate ?? "")} onChange={(v) => set("acceptedDate", v)} />'),
]
for old, new in replacements:
    n = v.count(old)
    assert n >= 1, f"missing: {old[:80]!r}"
    v = v.replace(old, new)
    print(f"  converted ({n}x): {old[24:60].strip()}")

# the WPQT "Date" (state.date, second occurrence) — the generic replace above
# catches both plain-text "Date" fields; verify none left behind.
leftover = v.count('type="date"')
print("remaining native type=\"date\" inputs:", leftover)
open(VIEW, "w").write(v)
print("Metro date fields converted to calendar pickers")
