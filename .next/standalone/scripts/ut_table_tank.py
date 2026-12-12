#!/usr/bin/env python3
"""UT thickness tables (round 34, part 2): TANK UT editor changes —
Component ID by type (+Custom input, revalidation), Carbon-Steel schedule
set, nominal mm unit, reading separators. Vessel part = ut_table_editor.py.
"""

FAIL = []

def rep(src, old, new, count, tag):
    n = src.count(old)
    if n != count:
        FAIL.append(f"{tag}: expected {count}, found {n}")
        return src
    return src.replace(old, new)

F = "src/components/views/pipeline-report-form-view.tsx"
s = open(F).read()

# ── 2a. updateTutmMoc helper (after updateTutmRow) ──
s = rep(s, '''  function updateTutmRow(idx: number, patch: Partial<TankUtmRow>) {
    setTutmRows((arr) => {
      const next = [...arr];
      next[idx] = { ...next[idx], ...patch };
      return next;
    });
  }''', '''  function updateTutmRow(idx: number, patch: Partial<TankUtmRow>) {
    setTutmRows((arr) => {
      const next = [...arr];
      next[idx] = { ...next[idx], ...patch };
      return next;
    });
  }

  /**
   * Set the MOC on a tank component row. Switching to Carbon Steel
   * restricts Schedule to the exact client-specified B36.10 set — a
   * stored label outside it is cleared so the user selects again.
   * Other MOC values keep the existing free-text schedule behavior.
   */
  function updateTutmMoc(idx: number, moc: string) {
    setTutmRows((arr) => {
      const cur = arr[idx];
      if (!cur) return arr;
      const schedule =
        /^carbon steel$/i.test(moc.trim()) &&
        cur.schedule !== "" &&
        !utmIsValidCsSchedule(cur.schedule)
          ? ""
          : cur.schedule;
      const next = [...arr];
      next[idx] = { ...cur, moc, schedule };
      return next;
    });
  }''', 1, "updateTutmMoc")

# ── 2b. tank map → block body with row consts ──
s = rep(s, '''                    {tutmRows.map((row, idx) => (
                      <tr key={idx} className="hover:bg-muted/30 align-top">''', '''                    {tutmRows.map((row, idx) => {
                      const isNozzleRow = utmIsNozzleType(row.componentType);
                      // Custom mode: any stored non-predefined ID (legacy
                      // plate labels etc.) reopens as Custom with its text.
                      const idCustomMode =
                        row.componentId !== "" &&
                        !VUTM_NOZZLE_ID_SUGGESTIONS.includes(row.componentId);
                      const curSchedShort = row.schedule ? vutmScheduleShort(row.schedule) : "";
                      return (
                      <tr key={idx} className="hover:bg-muted/30 align-top">''', 1, "tank map open")

s = rep(s, '''                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

          </CardContent>
        </Card>''', '''                          </div>
                        </td>
                      </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </div>

          </CardContent>
        </Card>''', 1, "tank map close")

# ── 2c. MOC cell → updateTutmMoc ──
s = rep(s, '''                            value={row.moc}
                            onChange={(e) => updateTutmRow(idx, { moc: e.target.value })}
                            placeholder="e.g. Carbon Steel"''', '''                            value={row.moc}
                            onChange={(e) => updateTutmMoc(idx, e.target.value)}
                            placeholder="e.g. Carbon Steel"''', 1, "tank moc onChange")

# ── 2d. Component Type cell → revalidation on change ──
s = rep(s, '''                            value={row.componentType}
                            onChange={(e) => updateTutmRow(idx, { componentType: e.target.value })}
                            placeholder="e.g. Course-1 / Roof Plate"''', '''                            value={row.componentType}
                            onChange={(e) => {
                              // Revalidation: a predefined N1–N4 Component ID
                              // is only valid on Nozzle rows — switching to
                              // another type clears it for reselection.
                              const type = e.target.value;
                              updateTutmRow(idx, {
                                componentType: type,
                                ...(!utmIsNozzleType(type) &&
                                VUTM_NOZZLE_ID_SUGGESTIONS.includes(row.componentId)
                                  ? { componentId: "" }
                                  : {}),
                              });
                            }}
                            placeholder="e.g. Course-1 / Roof Plate"''', 1, "tank type onChange")

# ── 2e. Component ID cell → Nozzle-aware picker + Custom input ──
s = rep(s, '''                        <td className="border border-zinc-300 p-1">
                          <Input
                            className="h-8 text-xs"
                            list={`tutm-plate-id-${idx}`}
                            value={row.componentId}
                            onChange={(e) => updateTutmRow(idx, { componentId: e.target.value })}
                            placeholder="e.g. Plate-3 / Location A"
                          />
                          <datalist id={`tutm-plate-id-${idx}`}>
                            {TUTM_PLATE_ID_SUGGESTIONS.map((s) => <option key={s} value={s} />)}
                          </datalist>
                        </td>''', '''                        <td className="border border-zinc-300 p-1">
                          {/* Component ID — Nozzle rows offer N1–N4; any
                              other type offers Custom only (a text input).
                              Legacy stored IDs (plate labels) reopen in
                              Custom mode with their saved text; a stored
                              N1–N4 on a non-Nozzle row stays visible in
                              the picker until the type is changed. */}
                          {idCustomMode ? (
                            <div className="flex items-center gap-1">
                              <Input
                                className="h-8 flex-1 text-xs"
                                value={row.componentId}
                                onChange={(e) => updateTutmRow(idx, { componentId: e.target.value })}
                                placeholder="Enter component ID"
                                aria-label="Custom component ID"
                              />
                              <Button
                                size="sm"
                                variant="ghost"
                                className="h-6 w-6 p-0 shrink-0 text-muted-foreground hover:text-foreground"
                                onClick={() => updateTutmRow(idx, { componentId: "" })}
                                title="Back to the predefined list (N1–N4)"
                              >
                                <X className="h-3 w-3" />
                              </Button>
                            </div>
                          ) : (
                            <Select
                              value={row.componentId || undefined}
                              onValueChange={(v) => {
                                if (v === "Custom") {
                                  updateTutmRow(idx, {
                                    componentId: VUTM_NOZZLE_ID_SUGGESTIONS.includes(row.componentId)
                                      ? ""
                                      : row.componentId,
                                  });
                                } else {
                                  updateTutmRow(idx, { componentId: v });
                                }
                              }}
                            >
                              <SelectTrigger className="h-8 text-xs">
                                <SelectValue placeholder="Select ID" />
                              </SelectTrigger>
                              <SelectContent>
                                {(isNozzleRow
                                  ? VUTM_NOZZLE_ID_SUGGESTIONS
                                  : VUTM_NOZZLE_ID_SUGGESTIONS.includes(row.componentId)
                                    ? [row.componentId]
                                    : []
                                ).map((s) => (
                                  <SelectItem key={s} value={s}>{s}</SelectItem>
                                ))}
                                <SelectItem value="Custom">Custom</SelectItem>
                              </SelectContent>
                            </Select>
                          )}
                        </td>''', 1, "tank id cell")

# ── 2f. Schedule cell → Carbon Steel fixed set branch ──
s = rep(s, '''                        <td className="border border-zinc-300 p-1">
                          <Input
                            className="h-8 text-xs"
                            value={row.schedule}
                            onChange={(e) => updateTutmRow(idx, { schedule: e.target.value })}
                            placeholder="e.g. SCH 40"
                            aria-label="Schedule"
                          />
                        </td>''', '''                        <td className="border border-zinc-300 p-1">
                          {/* Carbon Steel MOC restricts Schedule to the exact
                              client-specified ANSI B36.10 set; a stored
                              legacy label outside the set stays selectable.
                              Other MOC values keep the free-text input. */}
                          {/^carbon steel$/i.test(row.moc.trim()) ? (
                            <Select
                              value={curSchedShort || undefined}
                              onValueChange={(v) => updateTutmRow(idx, { schedule: v })}
                            >
                              <SelectTrigger className="h-8 text-xs">
                                <SelectValue placeholder="Schedule" />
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
                            <Input
                              className="h-8 text-xs"
                              value={row.schedule}
                              onChange={(e) => updateTutmRow(idx, { schedule: e.target.value })}
                              placeholder="e.g. SCH 40"
                              aria-label="Schedule"
                            />
                          )}
                        </td>''', 1, "tank schedule cell")

# ── 2g. Nominal Thickness cell → mm unit on the value ──
s = rep(s, '''                        <td className="border border-zinc-300 p-1">
                          <NumericTextInput
                            inputClassName="h-8 text-xs"
                            value={row.nominalThickness}
                            onChange={(v) => updateTutmRow(idx, { nominalThickness: v })}
                            placeholder="e.g. 12"
                            ariaLabel="Nominal thickness in millimeters"
                          />
                        </td>''', '''                        <td className="border border-zinc-300 p-1">
                          {/* mm unit on the value — hidden when a stored
                              legacy value already carries its own mm (no
                              duplicate units). */}
                          <div className="flex items-center gap-1">
                            <NumericTextInput
                              inputClassName="h-8 flex-1 text-xs"
                              value={row.nominalThickness}
                              onChange={(v) => updateTutmRow(idx, { nominalThickness: v })}
                              placeholder="e.g. 12"
                              ariaLabel="Nominal thickness in millimeters"
                            />
                            {!/mm/i.test(row.nominalThickness) && (
                              <span className="shrink-0 text-[10px] text-muted-foreground">mm</span>
                            )}
                          </div>
                        </td>''', 1, "tank nominal mm")

# ── 2h. readings → dashed separators between consecutive readings ──
s = rep(s, '''                          <td key={clock} className="border border-zinc-300 p-1 align-top">
                            <div className="space-y-1">
                              {row[clock].map((reading, ri) => (
                                <div key={ri} className="flex items-center gap-1">
                                  <span className="w-8 shrink-0 text-[10px] leading-8 text-muted-foreground">
                                    R{ri + 1}
                                  </span>
                                  <NumericTextInput
                                    inputClassName="h-8 flex-1 text-xs px-1 text-center"
                                    value={reading}
                                    onChange={(v) => updateTutmClockSpot(idx, clock, ri, v)}
                                    placeholder="—"
                                    ariaLabel={`${VUTM_CLOCK_LABELS[clock]} — reading ${ri + 1}`}
                                  />
                                  {row[clock].length > 1 && (
                                    <Button
                                      size="sm"
                                      variant="ghost"
                                      className="h-6 w-6 p-0 text-red-600 hover:text-red-700 shrink-0"
                                      onClick={() => removeTutmReading(idx, clock, ri)}
                                      title="Remove this reading"
                                    >
                                      <X className="h-3 w-3" />
                                    </Button>
                                  )}
                                </div>
                              ))}
                              <Button
                                size="sm"
                                variant="outline"
                                className="h-6 w-full px-1 text-[10px]"
                                onClick={() => addTutmReading(idx, clock)}
                                title={`Add another reading at ${VUTM_CLOCK_LABELS[clock]}`}
                              >
                                <Plus className="mr-0.5 h-3 w-3" /> Add Reading
                              </Button>
                            </div>
                          </td>''', '''                          <td key={clock} className="border border-zinc-300 p-1 align-top">
                            {/* Readings stacked vertically with a subtle
                                dashed separator between consecutive readings
                                so individual values are easy to distinguish. */}
                            <div className="flex flex-col divide-y divide-dashed divide-zinc-300">
                              {row[clock].map((reading, ri) => (
                                <div key={ri} className="flex items-center gap-1 py-0.5">
                                  <span className="w-8 shrink-0 text-[10px] leading-8 text-muted-foreground">
                                    R{ri + 1}
                                  </span>
                                  <NumericTextInput
                                    inputClassName="h-8 flex-1 text-xs px-1 text-center"
                                    value={reading}
                                    onChange={(v) => updateTutmClockSpot(idx, clock, ri, v)}
                                    placeholder="—"
                                    ariaLabel={`${VUTM_CLOCK_LABELS[clock]} — reading ${ri + 1}`}
                                  />
                                  {row[clock].length > 1 && (
                                    <Button
                                      size="sm"
                                      variant="ghost"
                                      className="h-6 w-6 p-0 text-red-600 hover:text-red-700 shrink-0"
                                      onClick={() => removeTutmReading(idx, clock, ri)}
                                      title="Remove this reading"
                                    >
                                      <X className="h-3 w-3" />
                                    </Button>
                                  )}
                                </div>
                              ))}
                            </div>
                            <Button
                              size="sm"
                              variant="outline"
                              className="mt-0.5 h-6 w-full px-1 text-[10px]"
                              onClick={() => addTutmReading(idx, clock)}
                              title={`Add another reading at ${VUTM_CLOCK_LABELS[clock]}`}
                            >
                              <Plus className="mr-0.5 h-3 w-3" /> Add Reading
                            </Button>
                          </td>''', 1, "tank readings separators")

open(F, "w").write(s)
if FAIL:
    print("\n".join(FAIL))
    raise SystemExit(1)
print("editor part 2 (tank) applied OK")
