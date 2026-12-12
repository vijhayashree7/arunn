#!/usr/bin/env python3
"""UT thickness tables (round 32), part 2: editor + API + schema.

- Editor VESSEL_UTM: the vertical direction-rows table is removed; BOTH
  orientations render the horizontal clock grid — reading sub-headers are
  12/3/6/9 O'clock (HORIZONTAL) or North/East/South/West (VERTICAL); the
  grouped heading is "Readings (mm)". Horizontal layout otherwise untouched.
- Editor TANK_UTM: grid matches the vessel horizontal table (MOC |
  Component Type | Component ID | Pipe Size | Schedule | Nominal |
  [Readings (mm)] 12/3/6/9 | Minimum Thickness | Wall Loss + include
  checkbox | Actions); row model gains size/schedule; wall-loss include
  flag tutmWallLossInReport added end-to-end."""

FAIL = []

def rep(src, old, new, count, tag):
    n = src.count(old)
    if n != count:
        FAIL.append(f"{tag}: expected {count}, found {n}")
        return src
    return src.replace(old, new)

# ═══ src/components/views/pipeline-report-form-view.tsx ═══
F = "src/components/views/pipeline-report-form-view.tsx"
lines = open(F).read().split("\n")

# ── splice 1: remove the VERTICAL direction-rows table ──
# From the `{/* ─── VERTICAL: direction-based table ─── */}` comment
# through the `) : (` that precedes the HORIZONTAL comment, plus the
# stray `)}` that closed the ternary after the horizontal `</table>`.
i_vcom = next(i for i, l in enumerate(lines) if "VERTICAL: direction-based table" in l)
i_ter = next(i for i in range(i_vcom, len(lines))
             if lines[i].strip() == ") : (" and "HORIZONTAL: clock-position table" in lines[i + 1])
i_close = next(i for i in range(i_ter, len(lines))
               if lines[i].strip() == ")}" and lines[i - 1].strip() == "</table>"
               and lines[i + 1].strip() == "</div>")
assert i_vcom < i_ter < i_close
del lines[i_close]
del lines[i_vcom:i_ter + 1]
f = "\n".join(lines)

# ── grouped headings → "Readings (mm)" (vessel horizontal + tank) ──
f = rep(f, '<th colSpan={4} className="border border-[#9ca3af] px-2 py-2 text-center">Clock-Position Readings (mm)</th>',
        '<th colSpan={4} className="border border-[#9ca3af] px-2 py-2 text-center">Readings (mm)</th>',
        2, "grouped headings")

# ── vessel reading sub-headers: compass labels for VERTICAL ──
f = rep(f, """                      <th className="border border-[#9ca3af] px-2 py-1.5 text-center font-normal" style={{ minWidth: 160 }}>12 O&apos;clock</th>
                      <th className="border border-[#9ca3af] px-2 py-1.5 text-center font-normal" style={{ minWidth: 160 }}>3 O&apos;clock</th>
                      <th className="border border-[#9ca3af] px-2 py-1.5 text-center font-normal" style={{ minWidth: 160 }}>6 O&apos;clock</th>
                      <th className="border border-[#9ca3af] px-2 py-1.5 text-center font-normal" style={{ minWidth: 160 }}>9 O&apos;clock</th>
                    </tr>
                  </thead>
                  <tbody>
                    {vutmRows.map((row, idx) => (""",
"""                      {/* Reading columns: compass directions on a vertical
                          vessel, clock positions on a horizontal one — same
                          underlying c12/c3/c6/c9 fields (north=12, east=3,
                          south=6, west=9). */}
                      <th className="border border-[#9ca3af] px-2 py-1.5 text-center font-normal" style={{ minWidth: 160 }}>{header.vesselOrientation === "VERTICAL" ? "North" : "12 O&apos;clock"}</th>
                      <th className="border border-[#9ca3af] px-2 py-1.5 text-center font-normal" style={{ minWidth: 160 }}>{header.vesselOrientation === "VERTICAL" ? "East" : "3 O&apos;clock"}</th>
                      <th className="border border-[#9ca3af] px-2 py-1.5 text-center font-normal" style={{ minWidth: 160 }}>{header.vesselOrientation === "VERTICAL" ? "South" : "6 O&apos;clock"}</th>
                      <th className="border border-[#9ca3af] px-2 py-1.5 text-center font-normal" style={{ minWidth: 160 }}>{header.vesselOrientation === "VERTICAL" ? "West" : "9 O&apos;clock"}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {vutmRows.map((row, idx) => (""", 1, "vessel sub-headers")

# ── tank card title + add-button label mirror the vessel card ──
f = rep(f, "Course / Plate Measurements (Clock Positions)",
        "Component Measurements (Clock Positions)", 1, "tank card title")
f = rep(f, "<Plus className=\"mr-1 h-4 w-4\" /> Add Course / Plate Row",
        "<Plus className=\"mr-1 h-4 w-4\" /> Add Component Row", 1, "tank add button")

# ── tank thead: vessel-horizontal column set ──
f = rep(f, """                      <th rowSpan={2} className="border border-[#9ca3af] px-2 py-2 text-center align-middle" style={{ minWidth: 110 }}>MOC</th>
                      <th rowSpan={2} className="border border-[#9ca3af] px-2 py-2 text-center align-middle" style={{ minWidth: 130 }}>Course / Section</th>
                      <th rowSpan={2} className="border border-[#9ca3af] px-2 py-2 text-center align-middle" style={{ minWidth: 120 }}>Plate / Location ID</th>
                      <th rowSpan={2} className="border border-[#9ca3af] px-2 py-2 text-center align-middle" style={{ minWidth: 90 }}>Nominal Thickness (mm)</th>
                      <th colSpan={4} className="border border-[#9ca3af] px-2 py-2 text-center">Readings (mm)</th>
                      <th rowSpan={2} className="border border-[#9ca3af] px-2 py-2 text-center align-middle" style={{ minWidth: 80 }}>Minimum Measured Thickness (mm)</th>
                      <th rowSpan={2} className="border border-[#9ca3af] px-2 py-2 text-center align-middle" style={{ minWidth: 60 }}>Actions</th>""",
"""                      <th rowSpan={2} className="border border-[#9ca3af] px-2 py-2 text-center align-middle" style={{ minWidth: 110 }}>MOC</th>
                      <th rowSpan={2} className="border border-[#9ca3af] px-2 py-2 text-center align-middle" style={{ minWidth: 130 }}>Component Type</th>
                      <th rowSpan={2} className="border border-[#9ca3af] px-2 py-2 text-center align-middle" style={{ minWidth: 110 }}>Component ID</th>
                      <th rowSpan={2} className="border border-[#9ca3af] px-2 py-2 text-center align-middle" style={{ minWidth: 120 }}>Pipe Size</th>
                      <th rowSpan={2} className="border border-[#9ca3af] px-2 py-2 text-center align-middle" style={{ minWidth: 110 }}>Schedule</th>
                      <th rowSpan={2} className="border border-[#9ca3af] px-2 py-2 text-center align-middle" style={{ minWidth: 90 }}>Nominal Thickness (mm)</th>
                      <th colSpan={4} className="border border-[#9ca3af] px-2 py-2 text-center">Readings (mm)</th>
                      <th rowSpan={2} className="border border-[#9ca3af] px-2 py-2 text-center align-middle" style={{ minWidth: 80 }}>Minimum Thickness (mm)</th>
                      <th rowSpan={2} className="border border-[#9ca3af] px-2 py-2 text-center align-middle" style={{ minWidth: 110 }}>
                        <div>Wall Loss (%)</div>
                        <label className="mt-1 flex items-center justify-center gap-1 text-[9px] font-normal leading-tight cursor-pointer">
                          <Checkbox
                            checked={header.tutmWallLossInReport}
                            onCheckedChange={(v) => updateHeader("tutmWallLossInReport", v === true)}
                            className="h-3 w-3"
                            aria-label="Include Wall Loss in the Final Report"
                          />
                          Include in Final Report
                        </label>
                      </th>
                      <th rowSpan={2} className="border border-[#9ca3af] px-2 py-2 text-center align-middle" style={{ minWidth: 60 }}>Actions</th>""", 1, "tank thead")

# ── tank tbody: pipe size + schedule inputs after the component ID cell ──
f = rep(f, """                          <datalist id={`tutm-plate-id-${idx}`}>
                            {TUTM_PLATE_ID_SUGGESTIONS.map((s) => <option key={s} value={s} />)}
                          </datalist>
                        </td>
                        <td className="border border-zinc-300 p-1">
                          <NumericTextInput
                            inputClassName="h-8 text-xs"
                            value={row.nominalThickness}""",
"""                          <datalist id={`tutm-plate-id-${idx}`}>
                            {TUTM_PLATE_ID_SUGGESTIONS.map((s) => <option key={s} value={s} />)}
                          </datalist>
                        </td>
                        <td className="border border-zinc-300 p-1">
                          <Input
                            className="h-8 text-xs"
                            value={row.size}
                            onChange={(e) => updateTutmRow(idx, { size: e.target.value })}
                            placeholder="e.g. 24 in."
                            ariaLabel="Pipe size"
                          />
                        </td>
                        <td className="border border-zinc-300 p-1">
                          <Input
                            className="h-8 text-xs"
                            value={row.schedule}
                            onChange={(e) => updateTutmRow(idx, { schedule: e.target.value })}
                            placeholder="e.g. SCH 40"
                            ariaLabel="Schedule"
                          />
                        </td>
                        <td className="border border-zinc-300 p-1">
                          <NumericTextInput
                            inputClassName="h-8 text-xs"
                            value={row.nominalThickness}""", 1, "tank size/schedule cells")

# ── tank tbody: wall-loss cell after the derived minimum cell ──
f = rep(f, """                        <td className="border border-zinc-300 p-1 text-center bg-zinc-50 tabular-nums font-semibold">
                          {vutmMinOfSpots(row.c12, row.c3, row.c6, row.c9) || "—"}
                        </td>
                        <td className="border border-zinc-300 p-1">
                          <div className="flex justify-center">
                            <Button
                              size="sm"
                              variant="ghost"
                              className="h-6 w-6 p-0 text-red-600 hover:text-red-700"
                              onClick={() => removeTutmRow(idx)}""",
"""                        <td className="border border-zinc-300 p-1 text-center bg-zinc-50 tabular-nums font-semibold">
                          {vutmMinOfSpots(row.c12, row.c3, row.c6, row.c9) || "—"}
                        </td>
                        <td className="border border-zinc-300 p-1 text-center bg-zinc-50 tabular-nums font-semibold">
                          {vutmWallLossDisplay(vutmWallLossPct(row.nominalThickness, vutmMinOfSpots(row.c12, row.c3, row.c6, row.c9)))}
                        </td>
                        <td className="border border-zinc-300 p-1">
                          <div className="flex justify-center">
                            <Button
                              size="sm"
                              variant="ghost"
                              className="h-6 w-6 p-0 text-red-600 hover:text-red-700"
                              onClick={() => removeTutmRow(idx)}""", 1, "tank wall-loss cell")

# ── tank empty-row colSpan follows the new column count ──
f = rep(f, """                        <td colSpan={9} className="text-center py-6 text-muted-foreground border border-zinc-300">
                          No rows yet.
                        </td>""",
"""                        <td colSpan={header.tutmWallLossInReport ? 12 : 11} className="text-center py-6 text-muted-foreground border border-zinc-300">
                          No rows yet.
                        </td>""", 1, "tank empty colSpan")

# ── tank row model: size + schedule ──
f = rep(f, """interface TankUtmRow {
  moc: string;
  componentType: string;
  componentId: string;
  nominalThickness: string;""",
"""interface TankUtmRow {
  moc: string;
  componentType: string;
  componentId: string;
  size: string;
  schedule: string;
  nominalThickness: string;""", 1, "TankUtmRow interface")

f = rep(f, """const EMPTY_TANK_UTM_ROW: TankUtmRow = {
  moc: "",
  componentType: "",
  componentId: "",
  nominalThickness: "",
  c12: [""],""",
"""const EMPTY_TANK_UTM_ROW: TankUtmRow = {
  moc: "",
  componentType: "",
  componentId: "",
  size: "",
  schedule: "",
  nominalThickness: "",
  c12: [""],""", 1, "EMPTY_TANK_UTM_ROW")

f = rep(f, """        return {
          moc: String(r.moc ?? ""),
          componentType: String(r.componentType ?? ""),
          componentId: String(r.componentId ?? ""),
          nominalThickness: String(r.nominalThickness ?? ""),
          c12: spots("c12"),""",
"""        return {
          moc: String(r.moc ?? ""),
          componentType: String(r.componentType ?? ""),
          componentId: String(r.componentId ?? ""),
          size: String(r.size ?? ""),
          schedule: String(r.schedule ?? ""),
          nominalThickness: String(r.nominalThickness ?? ""),
          c12: spots("c12"),""", 1, "parseTankUtmRows")

# ── tank wall-loss include flag: header state ──
f = rep(f, "  vutmWallLossInReport: boolean;",
        "  vutmWallLossInReport: boolean;\n  tutmWallLossInReport: boolean;", 1, "header interface")
f = rep(f, "  vutmWallLossInReport: true,",
        "  vutmWallLossInReport: true,\n  tutmWallLossInReport: true,", 1, "header defaults")
f = rep(f, "          vutmWallLossInReport: r.vutmWallLossInReport ?? true,",
        "          vutmWallLossInReport: r.vutmWallLossInReport ?? true,\n          tutmWallLossInReport: r.tutmWallLossInReport ?? true,", 1, "header load")
f = rep(f, "          vutmWallLossInReport: header.vutmWallLossInReport,",
        "          vutmWallLossInReport: header.vutmWallLossInReport,\n          tutmWallLossInReport: header.tutmWallLossInReport,", 1, "header save")

open(F, "w").write(f)

# ═══ API routes ═══
P = "src/app/api/pipeline-inspections/route.ts"
s = open(P).read()
s = rep(s, """      vutmWallLossInReport:
        typeof body.vutmWallLossInReport === "boolean" ? body.vutmWallLossInReport : true,""",
"""      vutmWallLossInReport:
        typeof body.vutmWallLossInReport === "boolean" ? body.vutmWallLossInReport : true,
      tutmWallLossInReport:
        typeof body.tutmWallLossInReport === "boolean" ? body.tutmWallLossInReport : true,""", 1, "create route flag")
open(P, "w").write(s)

P = "src/app/api/pipeline-inspections/[id]/route.ts"
s = open(P).read()
s = rep(s, """      vutmWallLossInReport:
        body.vutmWallLossInReport !== undefined
          ? Boolean(body.vutmWallLossInReport)
          : existing.vutmWallLossInReport,""",
"""      vutmWallLossInReport:
        body.vutmWallLossInReport !== undefined
          ? Boolean(body.vutmWallLossInReport)
          : existing.vutmWallLossInReport,
      tutmWallLossInReport:
        body.tutmWallLossInReport !== undefined
          ? Boolean(body.tutmWallLossInReport)
          : existing.tutmWallLossInReport,""", 1, "update route flag")
open(P, "w").write(s)

# ═══ schema ═══
P = "prisma/schema.prisma"
s = open(P).read()
s = rep(s, "  tutmPlateRows              String?",
        "  tutmPlateRows              String?\n  tutmWallLossInReport       Boolean?", 1, "schema flag")
open(P, "w").write(s)

if FAIL:
    print("\n".join(FAIL))
    raise SystemExit(1)
print("part 2 (editor + routes + schema) applied OK")
