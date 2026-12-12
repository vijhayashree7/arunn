#!/usr/bin/env python3
"""UT thickness tables (round 34): shared rules for Vessel UT + Tank UT.

1. Component ID options follow Component Type: Nozzle → N1/N2/N3/N4/Custom,
   anything else → Custom only (free text); switching type clears a
   predefined N1–N4 ID that is no longer valid (legacy stored values stay
   visible until then).
2. Nominal Thickness shows the mm unit on the value (skipped when a stored
   legacy value already carries "mm").
3. Carbon Steel MOC offers the EXACT schedule set 10/20/30/40S/STD/40/60/
   XS/80/100/120/140/160/XXS; Stainless keeps the chart-driven list, Custom
   keeps free text; MOC change revalidates the schedule.
4. Readings stack vertically with a subtle dashed separator between
   consecutive readings.
5. Minimum Thickness (mm) heading — already present in both editors.
"""

FAIL = []

def rep(src, old, new, count, tag, path=""):
    n = src.count(old)
    if n != count:
        FAIL.append(f"{tag}: expected {count}, found {n}")
        return src
    return src.replace(old, new)

# ── 0. shared helpers in vutm-rows.ts ──
LIB = "src/lib/vutm-rows.ts"
lib = open(LIB).read()
lib = rep(lib, '''export const VUTM_CRYSTAL_SUGGESTIONS = [
  "Dual Element",
  "Single Element",
];
''', '''export const VUTM_CRYSTAL_SUGGESTIONS = [
  "Dual Element",
  "Single Element",
];

// ─── UT thickness-table shared rules (Vessel UT + Tank UT) ───

/**
 * The EXACT Carbon-Steel schedule set (ANSI B36.10) offered in the UT
 * thickness tables when a row's MOC is Carbon Steel. Stainless Steel
 * keeps its chart-driven B36.19M list; Custom MOC keeps free text.
 */
export const VUTM_CS_SCHEDULE_OPTIONS = [
  "10",
  "20",
  "30",
  "40S",
  "STD",
  "40",
  "60",
  "XS",
  "80",
  "100",
  "120",
  "140",
  "160",
  "XXS",
] as const;

/**
 * True when a stored schedule label is one of the Carbon-Steel options
 * (accepts the canonical "SCH 40" form; an empty value is valid).
 */
export function utmIsValidCsSchedule(schedule: string | null | undefined): boolean {
  const s = String(schedule ?? "").trim();
  if (s === "") return true;
  const short = s.startsWith("SCH ") ? s.slice(4) : s;
  return (VUTM_CS_SCHEDULE_OPTIONS as readonly string[]).includes(short);
}

/**
 * True when a component type is the nozzle type — drives the Component
 * ID options (N1–N4 for nozzles, Custom-only otherwise).
 */
export function utmIsNozzleType(t: string | null | undefined): boolean {
  return String(t ?? "").trim().toLowerCase() === "nozzle";
}

/**
 * Display form of a millimetre value: appends " mm" unless the value is
 * empty or already carries a mm unit (legacy free text) — never shows
 * duplicate units. Used in the editor cells and the PDF tables.
 */
export function utmFormatMm(v: string | null | undefined): string {
  const s = String(v ?? "").trim();
  if (s === "" || /mm/i.test(s)) return s;
  return `${s} mm`;
}
''', 1, "vutm-rows helpers")
open(LIB, "w").write(lib)

# ── 1. form view ──
F = "src/components/views/pipeline-report-form-view.tsx"
s = open(F).read()

# 1a. imports from vutm-rows
s = rep(s, '''  VUTM_CRYSTAL_SUGGESTIONS,
  type VutmRow,''', '''  VUTM_CRYSTAL_SUGGESTIONS,
  utmFormatMm,
  utmIsNozzleType,
  utmIsValidCsSchedule,
  VUTM_CS_SCHEDULE_OPTIONS,
  type VutmRow,''', 1, "form imports")

# 1b. VESSEL: MOC-change schedule revalidation (CS = exact set)
s = rep(s, '''      const chartAfter = vutmEffectiveChart(moc);
      const schedule =
        vutmEffectiveChart(cur.moc) === chartAfter ||
        vutmSchedulesForChart(chartAfter, cur.size).some((s) =>
          vutmScheduleMatches(s, cur.schedule),
        )
          ? cur.schedule
          : "";''', '''      const chartAfter = vutmEffectiveChart(moc);
      // Carbon Steel: validity = the exact client-specified B36.10 set —
      // a schedule outside it is cleared so the user selects again.
      // Stainless Steel: unchanged chart-based validity. Custom keeps
      // its typed schedule.
      const schedule =
        moc === "Carbon Steel"
          ? utmIsValidCsSchedule(cur.schedule)
            ? cur.schedule
            : ""
          : vutmEffectiveChart(cur.moc) === chartAfter ||
            vutmSchedulesForChart(chartAfter, cur.size).some((s) =>
              vutmScheduleMatches(s, cur.schedule),
            )
            ? cur.schedule
            : "";''', 1, "vessel moc-change validity")

# 1c. VESSEL row consts: short schedule label
s = rep(s, '''                      const chart = vutmEffectiveChart(row.moc);
                      const isStdMoc =''', '''                      const chart = vutmEffectiveChart(row.moc);
                      const curSchedShort = row.schedule ? vutmScheduleShort(row.schedule) : "";
                      const isStdMoc =''', 1, "vessel row const")

# 1d. VESSEL: Component Type select revalidation
s = rep(s, '''                              onValueChange={(v) => {
                                if (v === "Other") {
                                  updateVutmShellRow(idx, {
                                    componentType: "",
                                    componentTypeCustom: true,
                                  });
                                } else {
                                  updateVutmShellRow(idx, { componentType: v, componentTypeCustom: false });
                                }
                              }}''', '''                              onValueChange={(v) => {
                                // Revalidation: a predefined N1–N4 Component
                                // ID is only valid on Nozzle rows — switching
                                // to a different type clears it for
                                // reselection.
                                const clearId =
                                  v !== "Nozzle" &&
                                  VUTM_NOZZLE_ID_SUGGESTIONS.includes(row.componentId) &&
                                  !row.componentIdCustom;
                                if (v === "Other") {
                                  updateVutmShellRow(idx, {
                                    componentType: "",
                                    componentTypeCustom: true,
                                    ...(clearId ? { componentId: "", componentIdCustom: false } : {}),
                                  });
                                } else {
                                  updateVutmShellRow(idx, {
                                    componentType: v,
                                    componentTypeCustom: false,
                                    ...(clearId ? { componentId: "", componentIdCustom: false } : {}),
                                  });
                                }
                              }}''', 1, "vessel type revalidation")

# 1e. VESSEL: Component ID options follow the type
s = rep(s, '''                              <SelectContent>
                                {VUTM_NOZZLE_ID_SUGGESTIONS.map((s) => (
                                  <SelectItem key={s} value={s}>{s}</SelectItem>
                                ))}
                                <SelectItem value="Custom">Custom</SelectItem>
                              </SelectContent>''', '''                              <SelectContent>
                                {/* Nozzle rows offer N1–N4; any other type
                                    offers Custom only. A stored N1–N4 on a
                                    non-Nozzle row (saved before this rule)
                                    stays visible until the type changes. */}
                                {(utmIsNozzleType(row.componentType) && !row.componentTypeCustom
                                  ? VUTM_NOZZLE_ID_SUGGESTIONS
                                  : VUTM_NOZZLE_ID_SUGGESTIONS.includes(row.componentId) &&
                                      !row.componentIdCustom
                                    ? [row.componentId]
                                    : []
                                ).map((s) => (
                                  <SelectItem key={s} value={s}>{s}</SelectItem>
                                ))}
                                <SelectItem value="Custom">Custom</SelectItem>
                              </SelectContent>''', 1, "vessel id options")

# 1f. VESSEL: Schedule — Carbon Steel fixed set branch
s = rep(s, '''                          {mocChoice === "Custom" ? (
                            <Input
                              className="h-8 text-xs"
                              value={row.schedule}
                              onChange={(e) => updateVutmShellRow(idx, { schedule: e.target.value })}
                              placeholder="Enter schedule"
                            />
                          ) : (
                            <Select
                              disabled={!row.size}
                              value={
                                row.schedule
                                  ? vutmScheduleShort(row.schedule) || undefined
                                  : undefined
                              }
                              onValueChange={(v) => updateVutmShellSchedule(idx, v)}
                            >
                              <SelectTrigger className="h-8 text-xs">
                                <SelectValue placeholder={row.size ? "Schedule" : "Pick NPS first"} />
                              </SelectTrigger>
                              <SelectContent>
                                {vutmScheduleDropdownOptions(chart, row.size, row.schedule).map((s) => (
                                  <SelectItem key={s} value={s}>{s}</SelectItem>
                                ))}
                              </SelectContent>
                            </Select>
                          )}''', '''                          {mocChoice === "Custom" ? (
                            <Input
                              className="h-8 text-xs"
                              value={row.schedule}
                              onChange={(e) => updateVutmShellRow(idx, { schedule: e.target.value })}
                              placeholder="Enter schedule"
                            />
                          ) : row.moc === "Carbon Steel" ? (
                            {/* Carbon Steel: the EXACT client-specified ANSI
                                B36.10 set; a stored legacy label outside the
                                set stays selectable so nothing is silently
                                rewritten on save. */}
                            <Select
                              disabled={!row.size}
                              value={curSchedShort || undefined}
                              onValueChange={(v) => updateVutmShellSchedule(idx, v)}
                            >
                              <SelectTrigger className="h-8 text-xs">
                                <SelectValue placeholder={row.size ? "Schedule" : "Pick NPS first"} />
                              </SelectTrigger>
                              <SelectContent>
                                {(curSchedShort && !VUTM_CS_SCHEDULE_OPTIONS.includes(curSchedShort)
                                  ? [...VUTM_CS_SCHEDULE_OPTIONS, curSchedShort]
                                  : VUTM_CS_SCHEDULE_OPTIONS
                                ).map((s) => (
                                  <SelectItem key={s} value={s}>{s}</SelectItem>
                                ))}
                              </SelectContent>
                            </Select>
                          ) : (
                            {/* Stainless Steel: unchanged chart-driven list
                                (B36.19M set for the selected NPS) with WT
                                auto-populate. */}
                            <Select
                              disabled={!row.size}
                              value={
                                row.schedule
                                  ? vutmScheduleShort(row.schedule) || undefined
                                  : undefined
                              }
                              onValueChange={(v) => updateVutmShellSchedule(idx, v)}
                            >
                              <SelectTrigger className="h-8 text-xs">
                                <SelectValue placeholder={row.size ? "Schedule" : "Pick NPS first"} />
                              </SelectTrigger>
                              <SelectContent>
                                {vutmScheduleDropdownOptions(chart, row.size, row.schedule).map((s) => (
                                  <SelectItem key={s} value={s}>{s}</SelectItem>
                                ))}
                              </SelectContent>
                            </Select>
                          )}''', 1, "vessel schedule branches")

# 1g. VESSEL: Nominal Thickness — mm unit on the value
s = rep(s, '''                          {autoNominal !== null ? (
                            <Input
                              readOnly
                              value={autoNominal}
                              title="Auto-populated from the pipe schedule chart"
                              className="h-8 text-xs bg-zinc-100 text-zinc-600"
                              aria-label="Nominal thickness (auto-populated)"
                            />
                          ) : (
                            <>
                              <NumericTextInput
                                inputClassName="h-8 text-xs"
                                value={row.nominalThickness}
                                onChange={(v) => updateVutmShellRow(idx, { nominalThickness: v })}
                                placeholder="e.g. 12"
                                ariaLabel="Nominal thickness in millimeters"
                              />''', '''                          {autoNominal !== null ? (
                            {/* mm unit on the value — hidden when the value
                                already carries its own mm (legacy text). */}
                            <div className="flex items-center gap-1">
                              <Input
                                readOnly
                                value={autoNominal}
                                title="Auto-populated from the pipe schedule chart"
                                className="h-8 flex-1 text-xs bg-zinc-100 text-zinc-600"
                                aria-label="Nominal thickness (auto-populated)"
                              />
                              {!/mm/i.test(autoNominal) && (
                                <span className="shrink-0 text-[10px] text-muted-foreground">mm</span>
                              )}
                            </div>
                          ) : (
                            <>
                              <div className="flex items-center gap-1">
                                <NumericTextInput
                                  inputClassName="h-8 flex-1 text-xs"
                                  value={row.nominalThickness}
                                  onChange={(v) => updateVutmShellRow(idx, { nominalThickness: v })}
                                  placeholder="e.g. 12"
                                  ariaLabel="Nominal thickness in millimeters"
                                />
                                {!/mm/i.test(row.nominalThickness) && (
                                  <span className="shrink-0 text-[10px] text-muted-foreground">mm</span>
                                )}
                              </div>''', 1, "vessel nominal mm")

# 1h. VESSEL: readings vertical + separators
s = rep(s, '''                          <td key={clock} className="border border-zinc-300 p-1 align-top">
                            {/* Readings laid out HORIZONTALLY side by side —
                                R1 | R2 | R3 … with the Add Reading button
                                inline at the end; no wrapping (the table's
                                overflow-x wrapper scrolls when readings
                                exceed the width). Per-reading delete; the
                                last remaining slot cannot be removed. */}
                            <div className="flex items-center gap-1">
                              {row[clock].map((reading, ri) => (
                                <div key={ri} className="flex items-center gap-0.5">
                                  <span className="text-[10px] text-muted-foreground">
                                    R{ri + 1}
                                  </span>
                                  <NumericTextInput
                                    inputClassName="h-8 w-14 text-xs px-1 text-center"
                                    value={reading}
                                    onChange={(v) => updateVutmShellClockSpot(idx, clock, ri, v)}
                                    placeholder="—"
                                    ariaLabel={`${VUTM_CLOCK_LABELS[clock]} — reading ${ri + 1}`}
                                  />
                                  {row[clock].length > 1 && (
                                    <Button
                                      size="sm"
                                      variant="ghost"
                                      className="h-6 w-6 p-0 text-red-600 hover:text-red-700 shrink-0"
                                      onClick={() => removeVutmReading(idx, clock, ri)}
                                      title="Remove this reading"
                                      aria-label={`Remove reading ${ri + 1}`}
                                    >
                                      <Minus className="h-3.5 w-3.5" />
                                    </Button>
                                  )}
                                </div>
                              ))}
                              <Button
                                size="sm"
                                variant="outline"
                                className="h-6 w-6 p-0 shrink-0"
                                onClick={() => addVutmReading(idx, clock)}
                                title={`Add another reading at ${VUTM_CLOCK_LABELS[clock]}`}
                                aria-label="Add reading"
                              >
                                <Plus className="h-3.5 w-3.5" />
                              </Button>
                            </div>
                          </td>''', '''                          <td key={clock} className="border border-zinc-300 p-1 align-top">
                            {/* Readings stacked VERTICALLY, one per line, with
                                a subtle dashed separator between consecutive
                                readings so individual values are easy to
                                distinguish; Add Reading sits below the stack.
                                Per-reading delete; the last remaining slot
                                cannot be removed. */}
                            <div className="flex flex-col divide-y divide-dashed divide-zinc-300">
                              {row[clock].map((reading, ri) => (
                                <div key={ri} className="flex items-center gap-0.5 py-0.5">
                                  <span className="shrink-0 text-[10px] text-muted-foreground">
                                    R{ri + 1}
                                  </span>
                                  <NumericTextInput
                                    inputClassName="h-8 flex-1 text-xs px-1 text-center"
                                    value={reading}
                                    onChange={(v) => updateVutmShellClockSpot(idx, clock, ri, v)}
                                    placeholder="—"
                                    ariaLabel={`${VUTM_CLOCK_LABELS[clock]} — reading ${ri + 1}`}
                                  />
                                  {row[clock].length > 1 && (
                                    <Button
                                      size="sm"
                                      variant="ghost"
                                      className="h-6 w-6 p-0 text-red-600 hover:text-red-700 shrink-0"
                                      onClick={() => removeVutmReading(idx, clock, ri)}
                                      title="Remove this reading"
                                      aria-label={`Remove reading ${ri + 1}`}
                                    >
                                      <Minus className="h-3.5 w-3.5" />
                                    </Button>
                                  )}
                                </div>
                              ))}
                            </div>
                            <Button
                              size="sm"
                              variant="outline"
                              className="mt-0.5 h-6 w-full px-1 text-[10px]"
                              onClick={() => addVutmReading(idx, clock)}
                              title={`Add another reading at ${VUTM_CLOCK_LABELS[clock]}`}
                              aria-label="Add reading"
                            >
                              <Plus className="mr-0.5 h-3 w-3" /> Add Reading
                            </Button>
                          </td>''', 1, "vessel readings vertical")

open(F, "w").write(s)
if FAIL:
    print("\n".join(FAIL))
    raise SystemExit(1)
print("editor part 1 (lib + vessel) applied OK")
