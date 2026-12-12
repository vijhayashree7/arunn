#!/usr/bin/env python3
"""MPT fixes: remove the duplicated Testing Timing & Interpretation block
(vessel MPT form only), add the Instrument / Calibration Date row to vessel
and tank MPT (form + PDF, matching Piping), and enforce numeric-only
No. of Joints on the JSON row columns (vmptRows / tmptRows /
tdptObservationRows) in the API. MPT-only scope; DPT/UT/WS untouched."""
import sys

def patch(path, replacements, label):
    s = open(path).read()
    for i, (old, new, cnt) in enumerate(replacements):
        n = s.count(old)
        if n != cnt:
            print(f"[{label}] anchor #{i}: found {n}x, want {cnt}: {old[:90]!r}")
            sys.exit(1)
        s = s.replace(old, new)
    open(path, "w").write(s)
    print(f"[{label}] {len(replacements)} edits applied")

FORM = "src/components/views/pipeline-report-form-view.tsx"

# 1+2. Vessel MPT: drop the duplicated Testing Timing & Interpretation block
# (MptParamRows already renders it — same heading, same three fields, same
# bound mpt* state; the duplicate rendered every value twice).
dup_block = '''                <MptParamRows prefix="mpt" header={header} updateHeader={updateHeader} />
                {/* ─── Testing Timing & Interpretation ─── */}
                <tr className="bg-[#f1f4f9] text-[#1f2937]">
                  <td colSpan={2} className="border border-[#9ca3af] px-3 py-2 font-semibold text-xs tracking-wide">
                    Testing Timing &amp; Interpretation
                  </td>
                </tr>
                {([
                  ["Development Time", "mptDevelopmentTime", "e.g. 5 minutes", "numeric"],
                  ["Interpretation Time", "mptInterpretationTime", "e.g. 10 minutes", "numeric"],
                  ["Lighting Equipment", "mptLightingEquipment", "e.g. LED torch ≥ 1000 lux"],
                ] as const).map(([label, fieldKey, placeholder, kind]) => (
                  <tr key={fieldKey} className="border-b border-zinc-200">
                    <td className="bg-[#f1f4f9] border-r border-zinc-200 px-3 py-2 font-medium text-zinc-700">
                      {label}
                    </td>
                    <td className="px-2 py-1.5">
                      {kind === "numeric" ? (
                        <NumericTextInput
                          value={header[fieldKey]}
                          onChange={(v) => updateHeader(fieldKey, v)}
                        />
                      ) : (
                        <Input
                          className="h-8 text-sm"
                          value={header[fieldKey]}
                          onChange={(e) => updateHeader(fieldKey, e.target.value)}
                          placeholder={placeholder}
                        />
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>'''
dup_fixed = '''                <MptParamRows prefix="mpt" header={header} updateHeader={updateHeader} />
              </tbody>'''

# 3. Vessel MPT: Instrument / Calibration Date row (mirrors Piping — binds
# the shared mptCalibrationDate column, no schema change needed).
calib_row = '''                {/* Instrument / Calibration Date — calendar picker */}
                <tr className="border-b border-zinc-200">
                  <td className="bg-[#f1f4f9] border-r border-zinc-200 px-3 py-2 font-medium text-zinc-700">
                    Instrument / Calibration Date
                  </td>
                  <td className="px-2 py-1.5">
                    <Input type="date" className="h-8 text-sm"
                      value={header.%s}
                      onChange={(e) => updateHeader("%s" as keyof ReportHeader, e.target.value as never)}
                    />
                  </td>
                </tr>
'''
vessel_anchor = '''                  ["Acceptance Criteria", "mptAcceptanceCriteria", "e.g. ASME Section VIII Div. 1, Appx. 6"],
                ] as const).map(([label, fieldKey, placeholder]) => (
                  <tr key={fieldKey} className="border-b border-zinc-200">
                    <td className="bg-[#f1f4f9] border-r border-zinc-200 px-3 py-2 font-medium text-zinc-700">
                      {label}
                    </td>
                    <td className="px-2 py-1.5">
                      <Input
                        className="h-8 text-sm"
                        value={header[fieldKey]}
                        onChange={(e) => updateHeader(fieldKey, e.target.value)}
                        placeholder={placeholder}
                      />
                    </td>
                  </tr>
                ))}'''
tank_anchor = '''                  ["Acceptance Criteria", "tmptAcceptanceCriteria", "e.g. ASME Section VIII Div. 1, Appx. 6"],
                ] as const).map(([label, fieldKey, placeholder]) => (
                  <tr key={fieldKey} className="border-b border-zinc-200">
                    <td className="bg-[#f1f4f9] border-r border-zinc-200 px-3 py-2 font-medium text-zinc-700">
                      {label}
                    </td>
                    <td className="px-2 py-1.5">
                      <Input
                        className="h-8 text-sm"
                        value={header[fieldKey]}
                        onChange={(e) => updateHeader(fieldKey, e.target.value)}
                        placeholder={placeholder}
                      />
                    </td>
                  </tr>
                ))}'''

# 4. ReportHeader: tmptCalibrationDate (interface / default / load mapping).
hdr_iface = '''  tmptInstrumentSerialNo: string;
  tmptMethod: string;'''
hdr_iface_new = '''  tmptInstrumentSerialNo: string;
  tmptCalibrationDate: string;
  tmptMethod: string;'''
hdr_default = '''  tmptInstrumentSerialNo: "",
  tmptMethod: "",'''
hdr_default_new = '''  tmptInstrumentSerialNo: "",
  tmptCalibrationDate: new Date().toISOString().slice(0, 10),
  tmptMethod: "",'''
hdr_load = '''          tmptInstrumentSerialNo: r.tmptInstrumentSerialNo ?? "",
          tmptMethod: r.tmptMethod ?? "",'''
hdr_load_new = '''          tmptInstrumentSerialNo: r.tmptInstrumentSerialNo ?? "",
          tmptCalibrationDate: r.tmptCalibrationDate ? r.tmptCalibrationDate.slice(0, 10) : new Date().toISOString().slice(0, 10),
          tmptMethod: r.tmptMethod ?? "",'''

patch(FORM, [
    (dup_block, dup_fixed, 1),
    (vessel_anchor, vessel_anchor + "\n" + calib_row % ("mptCalibrationDate", "mptCalibrationDate"), 1),
    (tank_anchor, tank_anchor + "\n" + calib_row % ("tmptCalibrationDate", "tmptCalibrationDate"), 1),
    (hdr_iface, hdr_iface_new, 1),
    (hdr_default, hdr_default_new, 1),
    (hdr_load, hdr_load_new, 1),
], "form")

# ─── Schema: tmptCalibrationDate column (nullable add, non-destructive) ──
SCH = "prisma/schema.prisma"
patch(SCH, [
    ('  mptCalibrationDate                DateTime? // Instrument / Calibration Date (calendar picker)',
     '  mptCalibrationDate                DateTime? // Instrument / Calibration Date (calendar picker)\n'
     '  tmptCalibrationDate               DateTime? // Tank MPT Instrument / Calibration Date (calendar picker)', 1),
], "schema")

# ─── PDF: Instrument / Calibration Date rows for vessel + tank MPT ──
PDF = "src/lib/pdf/pipeline-report.ts"
patch(PDF, [
    ('        ["Instrument Serial No.", vmptReport.mptInstrumentSerialNo],',
     '''        ["Instrument Serial No.", vmptReport.mptInstrumentSerialNo],
        ["Instrument / Calibration Date", vmptReport.mptCalibrationDate
          ? new Date(vmptReport.mptCalibrationDate).toISOString().slice(0, 10)
          : null],''', 1),
    ('        ["Instrument Serial No.", tmptReport.tmptInstrumentSerialNo],',
     '''        ["Instrument Serial No.", tmptReport.tmptInstrumentSerialNo],
        ["Instrument / Calibration Date", tmptReport.tmptCalibrationDate
          ? new Date(tmptReport.tmptCalibrationDate).toISOString().slice(0, 10)
          : null],''', 1),
], "pdf")

# ─── API: numeric-only No. of Joints for the JSON row columns ──
HELPER = '''
// No. of Joints in the MPT / Tank-DPT detail rows is numeric-only: any row
// value that is not a plain number is rejected to null so text can never be
// saved through the API (the form's numeric input is the first guard).
function sanitizeRowsJoints(raw: string): string {
  try {
    const rows = JSON.parse(raw) as Array<Record<string, unknown>>;
    if (!Array.isArray(rows)) return raw;
    return JSON.stringify(rows.map((r) => {
      if (r && typeof r === "object" && "noOfJoints" in r) {
        const s = String(r.noOfJoints ?? "").trim();
        return { ...r, noOfJoints: /^[0-9]+(\\.[0-9]+)?$/.test(s) ? s : null };
      }
      return r;
    }));
  } catch {
    return raw;
  }
}
'''

for path, label, rules in [
    ("src/app/api/pipeline-inspections/route.ts", "api-post", [
        ('      vmptRows: typeof body.vmptRows === "string" ? body.vmptRows : null,',
         '      vmptRows: typeof body.vmptRows === "string" ? sanitizeRowsJoints(body.vmptRows) : null,', 1),
        ('      tdptObservationRows: typeof body.tdptObservationRows === "string" ? body.tdptObservationRows : null,',
         '      tdptObservationRows: typeof body.tdptObservationRows === "string" ? sanitizeRowsJoints(body.tdptObservationRows) : null,', 1),
        ('      tmptRows: typeof body.tmptRows === "string" ? body.tmptRows : null,',
         '      tmptRows: typeof body.tmptRows === "string" ? sanitizeRowsJoints(body.tmptRows) : null,', 1),
    ]),
    ("src/app/api/pipeline-inspections/[id]/route.ts", "api-put", [
        ('      vmptRows: body.vmptRows !== undefined ? (typeof body.vmptRows === "string" ? body.vmptRows : null) : existing.vmptRows,',
         '      vmptRows: body.vmptRows !== undefined ? (typeof body.vmptRows === "string" ? sanitizeRowsJoints(body.vmptRows) : null) : existing.vmptRows,', 1),
        ('      tdptObservationRows: body.tdptObservationRows !== undefined ? (typeof body.tdptObservationRows === "string" ? body.tdptObservationRows : null) : existing.tdptObservationRows,',
         '      tdptObservationRows: body.tdptObservationRows !== undefined ? (typeof body.tdptObservationRows === "string" ? sanitizeRowsJoints(body.tdptObservationRows) : null) : existing.tdptObservationRows,', 1),
        ('      tmptRows: body.tmptRows !== undefined ? (typeof body.tmptRows === "string" ? body.tmptRows : null) : existing.tmptRows,',
         '      tmptRows: body.tmptRows !== undefined ? (typeof body.tmptRows === "string" ? sanitizeRowsJoints(body.tmptRows) : null) : existing.tmptRows,', 1),
        # Tank MPT calibration date whitelist (mirrors mptCalibrationDate at the top).
        ('      tmptInstrumentSerialNo: body.tmptInstrumentSerialNo !== undefined ? (body.tmptInstrumentSerialNo?.trim() || null) : existing.tmptInstrumentSerialNo,',
         '      tmptInstrumentSerialNo: body.tmptInstrumentSerialNo !== undefined ? (body.tmptInstrumentSerialNo?.trim() || null) : existing.tmptInstrumentSerialNo,\n'
         '      tmptCalibrationDate: body.tmptCalibrationDate !== undefined ? (body.tmptCalibrationDate ? new Date(body.tmptCalibrationDate) : null) : existing.tmptCalibrationDate,', 1),
    ]),
]:
    s = open(path).read()
    marker = 'import { recordAudit } from "@/lib/audit";\n'
    assert marker in s, (label, "import marker")
    if "function sanitizeRowsJoints" not in s:
        s = s.replace(marker, marker + HELPER, 1)
    for i, (old, new, cnt) in enumerate(rules):
        n = s.count(old)
        if n != cnt:
            print(f"[{label}] anchor #{i}: found {n}x, want {cnt}: {old[:90]!r}")
            sys.exit(1)
        s = s.replace(old, new)
    open(path, "w").write(s)
    print(f"[{label}] {len(rules)} edits applied")

print("ALL MPT PATCHES OK")
