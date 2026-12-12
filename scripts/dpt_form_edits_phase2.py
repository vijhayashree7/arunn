#!/usr/bin/env python3
"""DPT redesign phase 2 — results tables + vessel/tank consumable columns."""
import sys

P = "src/components/views/pipeline-report-form-view.tsx"
s = open(P, encoding="utf-8").read()
orig_len = len(s)
applied = []

def cut_from_to(start, end_marker, label):
    """Return (start, end) covering the card from `start` through the first
    `        </CardContent>\n      </Card>` after it."""
    e = s.find(end_marker, start)
    assert e != -1, f"end marker missing for {label}"
    return start, e + len(end_marker)

def replace_region(start_anchor, end_marker, new_text, label, from_index=0):
    global s
    i = s.find(start_anchor, from_index)
    assert i != -1, f"start anchor missing for {label}"
    a, b = cut_from_to(i, end_marker, label)
    s = s[:a] + new_text + s[b:]
    applied.append(label)

CARD_END = """        </CardContent>
      </Card>"""

# ────────────────────────────────────────────────────────────────────
# 1. Vessel consumable thead (purple) → 3 columns
# ────────────────────────────────────────────────────────────────────
old = """                <tr className="bg-purple-800 text-white">
                  <th className="border border-purple-900 px-2 py-2 text-center w-1/5">Consumable</th>
                  <th className="border border-purple-900 px-2 py-2 text-center">Make</th>
                  <th className="border border-purple-900 px-2 py-2 text-center">Product / Description</th>
                  <th className="border border-purple-900 px-2 py-2 text-center">Batch Number</th>
                  <th className="border border-purple-900 px-2 py-2 text-center">Expiry Date</th>
                </tr>"""
new = """                <tr className="bg-purple-800 text-white">
                  <th className="border border-purple-900 px-2 py-2 text-center w-1/5">Consumable</th>
                  <th className="border border-purple-900 px-2 py-2 text-center">Type / Make</th>
                  <th className="border border-purple-900 px-2 py-2 text-center">Product / Description</th>
                </tr>"""
assert s.count(old) == 1
s = s.replace(old, new, 1)
applied.append("vessel consumable thead → 3 columns")

# 2. Tank consumable thead (fuchsia) → 3 columns
old = """                <tr className="bg-fuchsia-800 text-white">
                  <th className="border border-fuchsia-900 px-2 py-2 text-center w-1/5">Consumable</th>
                  <th className="border border-fuchsia-900 px-2 py-2 text-center">Make</th>
                  <th className="border border-fuchsia-900 px-2 py-2 text-center">Product / Description</th>
                  <th className="border border-fuchsia-900 px-2 py-2 text-center">Batch Number</th>
                  <th className="border border-fuchsia-900 px-2 py-2 text-center">Expiry Date</th>
                </tr>"""
new = """                <tr className="bg-fuchsia-800 text-white">
                  <th className="border border-fuchsia-900 px-2 py-2 text-center w-1/5">Consumable</th>
                  <th className="border border-fuchsia-900 px-2 py-2 text-center">Type / Make</th>
                  <th className="border border-fuchsia-900 px-2 py-2 text-center">Product / Description</th>
                </tr>"""
assert s.count(old) == 1
s = s.replace(old, new, 1)
applied.append("tank consumable thead → 3 columns")

# 3. Remove the Batch Number + Expiry Date cells (identical in the vessel
#    and tank consumable maps → exactly 2 occurrences each).
old_batch = """                    <td className="px-2 py-1.5">
                      <Input
                        className="h-8 text-sm"
                        value={header[`${prefix}BatchNo` as keyof ReportHeader] as string}
                        onChange={(e) => updateHeader(`${prefix}BatchNo` as keyof ReportHeader, e.target.value as never)}
                        placeholder="Batch number"
                      />
                    </td>
"""
assert s.count(old_batch) == 2, f"batch cells: {s.count(old_batch)}"
s = s.replace(old_batch, "", 2)
applied.append("batch-number cells removed (vessel + tank)")

old_expiry = """                    <td className="px-2 py-1.5">
                      <Input
                        className="h-8 text-sm"
                        value={header[`${prefix}Expiry` as keyof ReportHeader] as string}
                        onChange={(e) => updateHeader(`${prefix}Expiry` as keyof ReportHeader, e.target.value as never)}
                        placeholder="e.g. Nov-2027"
                      />
                    </td>
"""
# The identical cell also exists in the VESSEL_MPT / TANK_MPT consumable
# tables (which must stay untouched) — so scope each removal to the DPT
# consumable maps via their unique ["Solvent", "vdptSolvent"/"tdptSolvent"] anchors.
MAP_END = "))}\n              </tbody>"
for anchor in ('["Solvent", "vdptSolvent"],', '["Solvent", "tdptSolvent"],'):
    i = s.find(anchor)
    assert i != -1, f"consumable map anchor missing: {anchor}"
    j = s.find(MAP_END, i)
    assert j != -1
    region = s[i:j]
    assert region.count(old_expiry) == 1, f"expiry cell not once in {anchor} region"
    s = s[:i] + region.replace(old_expiry, "", 1) + s[j:]
applied.append("expiry-date cells removed (vessel DPT + tank DPT only)")

# 4. Update the two consumable comment blocks (vessel / tank)
old = """      {/* ═══ B. CONSUMABLE DETAILS ═══
          Separate Make / Product / Batch Number / Expiry Date entry for
          each of the three consumables. All values are typeable — nothing
          is hardcoded from the sample report. */}"""
new = """      {/* ═══ B. CONSUMABLE DETAILS ═══
          Separate Type / Make + Product / Description entry for each of
          the three consumables (Batch Number / Expiry Date columns were
          removed per the DPT redesign — legacy saved values are kept in
          the database but are no longer collected or displayed). All
          values are typeable — nothing is hardcoded. */}"""
assert s.count(old) == 1
s = s.replace(old, new, 1)
applied.append("vessel consumable comment updated")

old = """      {/* ═══ B. CONSUMABLE DETAILS ═══
          Separate Make / Product / Batch Number / Expiry Date entry for
          each of the three consumables. All values are typeable — nothing
          is hardcoded from any sample report. */}"""
new = """      {/* ═══ B. CONSUMABLE DETAILS ═══
          Separate Type / Make + Product / Description entry for each of
          the three consumables (Batch Number / Expiry Date columns were
          removed per the DPT redesign — legacy saved values are kept in
          the database but are no longer collected or displayed). All
          values are typeable — nothing is hardcoded. */}"""
assert s.count(old) == 1
s = s.replace(old, new, 1)
applied.append("tank consumable comment updated")

# ────────────────────────────────────────────────────────────────────
# 5-7. The three DPT results cards
# ────────────────────────────────────────────────────────────────────
def results_card(*, title, color, weld_options, rows_expr, serial_expr,
                 update_fn, part_placeholder, dim_placeholder, actions,
                 empty_colspan, legacy_note=False, add_row="addDptObservation"):
    """Build one redesigned DPT results Card. color: 'purple' | 'fuchsia'.
    Uses plain-token replacement (no f-strings) to keep JSX braces safe."""
    th = f"border border-{color}-900 px-2 py-2 text-center"
    thead = f"bg-{color}-800 text-white"
    td = 'className="border border-zinc-300 p-1"'
    legacy_note_jsx = ""
    if legacy_note:
        legacy_note_jsx = """                {dptObservations.length > 0 && dptCustomColumns.length > 0 && (
                  <tr>
                    <td colSpan={8} className="text-center py-2 text-[11px] text-muted-foreground border border-zinc-300">
                      {dptCustomColumns.length} custom column{dptCustomColumns.length === 1 ? "" : "s"} from earlier revisions are stored with each row and no longer displayed.
                    </td>
                  </tr>
                )}
"""
    tmpl = """      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <div>
              <CardTitle className="text-base">@TITLE@</CardTitle>
            </div>
            <Button onClick={@ADD_ROW@} size="sm">
              <Plus className="mr-1 h-4 w-4" /> Add Row
            </Button>
          </div>
        </CardHeader>
        <CardContent className="p-0">
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead className="@THEAD@">
                <tr>
                  <th className="@TH@" style={{ minWidth: 44 }}>Sl. No.</th>
                  <th className="@TH@" style={{ minWidth: 170 }}>Part Details</th>
                  <th className="@TH@" style={{ minWidth: 110 }}>Type of Weld</th>
                  <th className="@TH@" style={{ minWidth: 110 }}>Weld Dimension</th>
                  <th className="@TH@" style={{ minWidth: 130 }}>Type of Indication</th>
                  <th className="@TH@" style={{ minWidth: 100 }}>Size of Indication (mm)</th>
                  <th className="@TH@" style={{ minWidth: 200 }}>Observation &amp; Result</th>
                  <th className="@TH@" style={{ minWidth: 80 }}>Actions</th>
                </tr>
              </thead>
              <tbody>
                {@ROWS@.length === 0 && (
                  <tr>
                    <td colSpan={@EMPTY_COLSPAN@} className="text-center py-6 text-muted-foreground border border-zinc-300">
                      No rows yet.
                    </td>
                  </tr>
                )}
@LEGACY_NOTE@                {@ROWS@.map((row, idx) => (
                  <tr key={idx} className="hover:bg-muted/30">
                    <td className="border border-zinc-300 p-1 text-center font-mono tabular-nums">{@SERIAL@}</td>
                    <td className="@TD@">
                      <Input
                        className="h-8 text-xs"
                        value={row.@PART_FIELD@}
                        onChange={(e) => @UPDATE_FN@(idx, { @PART_FIELD@: e.target.value })}
                        placeholder="@PART_PLACEHOLDER@"
                      />
                    </td>
                    <td className="@TD@">
                      <Select
                        value={row.weldType || ""}
                        onValueChange={(v) => @UPDATE_FN@(idx, { weldType: v })}
                      >
                        <SelectTrigger className="h-8 text-xs"><SelectValue placeholder="Select" /></SelectTrigger>
                        <SelectContent>
                          {@WELD_OPTIONS@.map((w) => (
                            <SelectItem key={w} value={w}>{w}</SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                    </td>
                    <td className="@TD@">
                      <Input
                        className="h-8 text-xs"
                        value={row.weldDimension}
                        onChange={(e) => @UPDATE_FN@(idx, { weldDimension: e.target.value })}
                        placeholder="@DIM_PLACEHOLDER@"
                      />
                    </td>
                    <td className="@TD@">
                      <Input
                        className="h-8 text-xs"
                        list="dpt-indication-type-options"
                        value={row.indicationType}
                        onChange={(e) => @UPDATE_FN@(idx, { indicationType: e.target.value })}
                        placeholder="Select or type"
                      />
                    </td>
                    <td className="@TD@">
                      <Input
                        type="text"
                        inputMode="decimal"
                        className="h-8 text-xs text-center"
                        value={row.indicationSize}
                        onChange={(e) => @UPDATE_FN@(idx, { indicationSize: e.target.value })}
                        placeholder="e.g. Nil"
                      />
                    </td>
                    <td className="@TD@">
                      <Textarea
                        rows={1}
                        className="text-xs min-h-[32px] py-1"
                        value={row.observationResult}
                        onChange={(e) => @UPDATE_FN@(idx, { observationResult: e.target.value })}
                        placeholder="e.g. No relevant indication"
                      />
                    </td>
@ACTIONS@                  </tr>
                ))}
              </tbody>
            </table>
            {/* Shared suggestion list for the Type of Indication cells —
                every row's input references this one datalist. Typing a
                custom value is always allowed. */}
            <datalist id="dpt-indication-type-options">
              {DPT_INDICATION_TYPE_OPTIONS.map((t) => (
                <option key={t} value={t} />
              ))}
            </datalist>
          </div>
        </CardContent>
      </Card>"""
    part_field = "description" if rows_expr == "dptObservations" else "partDetails"
    out = (tmpl
           .replace("@TITLE@", title)
           .replace("@ADD_ROW@", add_row)
           .replace("@THEAD@", thead)
           .replace("@TH@", th)
           .replace("@ROWS@", rows_expr)
           .replace("@EMPTY_COLSPAN@", str(empty_colspan))
           .replace("@LEGACY_NOTE@", legacy_note_jsx)
           .replace("@SERIAL@", serial_expr)
           .replace("@TD@", td)
           .replace("@PART_FIELD@", part_field)
           .replace("@UPDATE_FN@", update_fn)
           .replace("@PART_PLACEHOLDER@", part_placeholder)
           .replace("@WELD_OPTIONS@", weld_options)
           .replace("@DIM_PLACEHOLDER@", dim_placeholder)
           .replace("@ACTIONS@", actions))
    return out

DPT_ACTIONS_OBS = """                    <td className="border border-zinc-300 p-1">
                      <div className="flex flex-col gap-1">
                        <Button
                          size="sm"
                          variant="ghost"
                          className="h-6 px-2 text-[10px]"
                          onClick={() => saveDptObservation(idx)}
                          disabled={saving}
                          title="Save row"
                        >
                          <Save className="h-3 w-3" />
                        </Button>
                        <Button
                          size="sm"
                          variant="ghost"
                          className="h-6 w-6 p-0 text-red-600 hover:text-red-700"
                          onClick={() => deleteDptObservationApi(idx)}
                          title="Delete row"
                        >
                          <Trash2 className="h-3 w-3" />
                        </Button>
                      </div>
                    </td>"""

TANK_ACTIONS = """                    <td className="border border-zinc-300 p-1">
                      <div className="flex justify-center">
                        <Button
                          size="sm"
                          variant="ghost"
                          className="h-6 w-6 p-0 text-red-600 hover:text-red-700"
                          onClick={() => removeTdptRow(idx)}
                          title="Remove row"
                        >
                          <Trash2 className="h-3 w-3" />
                        </Button>
                      </div>
                    </td>"""

def build_card(**kw):
    return results_card(**kw)

# 5. PIPELINE_DPT results card
start_anchor = """      {/* ═══ DPT Inspection Results Table ═══
          Supports add/delete rows, add/delete custom columns, and
          automatic serial numbers (1, 2, 3…). Serial numbers are
          renumbered whenever rows are added or deleted.
      */}"""
new_card = """      {/* ═══ DPT Inspection Results Table ═══
          Redesigned column set: Sl. No. | Part Details | Type of Weld |
          Weld Dimension | Type of Indication | Size of Indication (mm) |
          Observation & Result | Actions. Rows support add / delete with
          automatic serial numbers (1, 2, 3…). Rows are renumbered
          whenever rows are added or deleted. Legacy rows saved before
          this redesign keep their stored values — the Observation &
          Result cell falls back to the legacy remarks text, and any
          custom columns from earlier revisions stay stored on the rows
          (not deleted) but are no longer shown as table columns.
      */}
""" + build_card(
    title="DPT Inspection Results", color="purple", weld_options="WELD_TYPE_OPTIONS",
    rows_expr="dptObservations", serial_expr="obs.serialNo", update_fn="updateDptObservation",
    part_placeholder="e.g. Nozzle N6 weld", dim_placeholder="e.g. 150 mm dia",
    actions=DPT_ACTIONS_OBS, empty_colspan=8, legacy_note=True, add_row="addDptObservation")
replace_region(start_anchor, CARD_END, new_card, "PIPELINE_DPT results card")

# 6. VESSEL_DPT results card
start_anchor = """      {/* ═══ C. DYE PENETRANT TESTING DETAILS ═══
          Editable table: Part Details | Type of Weld | Size of Indication"""
new_card = """      {/* ═══ C. DYE PENETRANT TESTING DETAILS ═══
          Redesigned column set: Sl. No. | Part Details | Type of Weld |
          Weld Dimension | Type of Indication | Size of Indication (mm) |
          Observation & Result | Actions. Editable table — rows can be
          added / removed and every cell is editable. Serial numbers are
          auto-generated. Rows come from the shared DptObservation storage
          (description → Part Details, weldType → Type of Weld,
          weldDimension → Weld Dimension, indicationType → Type of
          Indication, indicationSize → Size of Indication,
          observationResult → Observation & Result with legacy remarks
          fallback).
      */}
""" + build_card(
    title="Dye Penetrant Testing Details", color="purple", weld_options="VESSEL_WELD_TYPE_OPTIONS",
    rows_expr="dptObservations", serial_expr="obs.serialNo", update_fn="updateDptObservation",
    part_placeholder="e.g. Nozzle N6 weld", dim_placeholder="e.g. 150 mm dia",
    actions=DPT_ACTIONS_OBS, empty_colspan=8, legacy_note=False, add_row="addDptObservation")
replace_region(start_anchor, CARD_END, new_card, "VESSEL_DPT results card")

# 7. TANK_DPT results card
start_anchor = """      {/* ═══ C. DYE PENETRANT TESTING DETAILS ═══
          Editable table: Part Details | ID | Weld Dimension | Size of
          Indication Approx. (mm) | Observation & Result. Rows are stored
          as the tdptObservationRows JSON column on the report itself."""
new_card = """      {/* ═══ C. DYE PENETRANT TESTING DETAILS ═══
          Redesigned column set: Sl. No. | Part Details | Type of Weld |
          Weld Dimension | Type of Indication | Size of Indication (mm) |
          Observation & Result | Actions. Rows are stored as the
          tdptObservationRows JSON column on the report itself. Rows can
          be added / removed and every cell is editable. Serial numbers
          are auto-generated. Legacy rows keep their stored idNo value in
          the JSON (it is no longer a displayed column but is preserved
          on save).
      */}
""" + build_card(
    title="Dye Penetrant Testing Details", color="fuchsia", weld_options="TANK_WELD_TYPE_OPTIONS",
    rows_expr="tdptRows", serial_expr="idx + 1", update_fn="updateTdptRow",
    part_placeholder="e.g. Course-1 vertical seam weld", dim_placeholder="e.g. 12 mm thk",
    actions=TANK_ACTIONS, empty_colspan=8, legacy_note=False, add_row="addTdptRow")
replace_region(start_anchor, CARD_END, new_card, "TANK_DPT results card")

open(P, "w", encoding="utf-8").write(s)
print("PHASE 2 OK —", len(applied), "edits applied")
for a in applied:
    print("  ✓", a)
print(f"size {orig_len} → {len(s)}")
