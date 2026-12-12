# ECT form view patch — T2(selects auto), T3(tubeNo), T5(exclusivity), T6(purpose rich text),
# T7(probe diameter typable, EctUnitSelect removed), T8(summary string), T13(personnel editable white).
path = "src/components/views/ect-report-form-view.tsx"
s = open(path, encoding="utf8").read()
n = 0

def rep(old, new, tag):
    global s, n
    assert old in s, "NOT FOUND: " + tag
    s = s.replace(old, new, 1)
    n += 1

# ── imports: RichTextArea + purpose renderer + blank personnel row ──
rep('''  ECT_PURPOSE_TEXT,''', '''  ectRenderPurposeText,''', "import purpose helper")
rep('''  blankEctPersonnelRow,''', "NOOP") if False else None
open_tmp = None

# find the ect-form import block to add what's missing
import re
m = re.search(r"import \{([^}]*)\} from \"@/lib/ect-form\"", s)
assert m, "ect-form import"
block = m.group(1)
add = []
if "blankEctPersonnelRow" not in block: add.append("  blankEctPersonnelRow,")
if "RichTextArea" not in s.split('from "@/lib/ect-form"')[0]:
    pass
new_block = block
if add:
    new_block = block.rstrip() + "\n" + "\n".join(add) + "\n"
    s = s.replace(block, new_block, 1); n += 1

# RichTextArea import — add after the ect-form import line
imp_line = s[m.start(0):m.end(0)]
if 'from "@/components/rich-text"' not in s:
    s = s.replace(imp_line, imp_line + '\nimport { RichTextArea } from "@/components/rich-text";', 1); n += 1

# ── EctSelect gains a disabled prop (mutual exclusion UI) ──
rep('''function EctSelect({ fieldKey, value, onChange, placeholder }: {
  fieldKey: string;
  value: string;
  onChange: (v: string) => void;
  placeholder: string;
}) {''',
'''function EctSelect({ fieldKey, value, onChange, placeholder, disabled = false, dimmed = false }: {
  fieldKey: string;
  value: string;
  onChange: (v: string) => void;
  placeholder: string;
  /** Disabled while the mutually exclusive sibling holds the selection. */
  disabled?: boolean;
  /** Visual blur while disabled (still readable, clearly not enterable). */
  dimmed?: boolean;
}) {''', "EctSelect props")

rep('''  if (fld.options.length === 0) {
    // No options provided yet → plain text input (no invented dropdown).
    return (
      <Input
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder}
        className="text-sm"
      />
    );
  }''',
'''  if (fld.options.length === 0) {
    // No options provided yet → plain text input (no invented dropdown).
    return (
      <Input
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder}
        disabled={disabled}
        className={`text-sm ${dimmed ? "opacity-50 blur-[0.6px] pointer-events-none" : ""}`}
      />
    );
  }''', "EctSelect input disabled")

rep('''  return (
    <div className="space-y-1.5">
      <select
        className="flex h-9 w-full rounded-md border border-input bg-transparent px-3 py-1 text-sm shadow-sm focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring"
        value={isCustom ? "__custom__" : value}
        onChange={(e) => {
          const v = e.target.value;
          if (v === "__custom__") {
            if (!fld.custom) return; // Custom not allowed on this field
            setCustomMode(true);
            onChange(value);
          } else {
            setCustomMode(false);
            onChange(v);
          }
        }}
      >''',
'''  return (
    <div className={`space-y-1.5 ${dimmed ? "opacity-50" : ""}`}>
      <select
        className="flex h-9 w-full rounded-md border border-input bg-transparent px-3 py-1 text-sm shadow-sm focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring"
        value={isCustom ? "__custom__" : value}
        disabled={disabled}
        onChange={(e) => {
          const v = e.target.value;
          if (v === "__custom__") {
            if (!fld.custom) return; // Custom not allowed on this field
            setCustomMode(true);
            onChange(value);
          } else {
            setCustomMode(false);
            onChange(v);
          }
        }}
      >''', "EctSelect disabled select")

# remove the EctUnitSelect component entirely (probe diameter becomes typable)
import re as _re
m2 = _re.search(r"// ─── Select with a Custom entry that is a fixed-unit numeric input ───.*?\n}\n\n", s, _re.S)
assert m2, "EctUnitSelect block"
s = s.replace(m2.group(0), "", 1); n += 1

# ── T8: summary quantity is now a display string ──
rep('''                        <td className="border-b px-3 py-1.5 text-center tabular-nums text-zinc-900">{r.quantity > 0 ? r.quantity : ""}</td>''',
'''                        {/* "-" = the observation field is EMPTY (nothing entered); an entered 0 shows as a real "0" */}
                        <td className="border-b px-3 py-1.5 text-center tabular-nums text-zinc-900">{r.quantity !== "-" ? r.quantity : ""}</td>''', "summary qty string")

# ── T7: Probe Diameter — directly typable numeric input, fixed mm unit ──
rep('''              <div className="space-y-2">
                <Label>Probe Diameter (mm)</Label>
                <EctUnitSelect
                  fieldKey="probeDiameter"
                  unit="mm"
                  value={form.instrument.probeDiameter}
                  onChange={(v) => updateForm({ instrument: { ...form.instrument, probeDiameter: v } })}
                  placeholder="e.g. 15"
                />
              </div>''',
'''              <div className="space-y-2">
                <Label>Probe Diameter (mm)</Label>
                {/* Directly typable numeric input (decimals allowed, e.g. 12.7);
                    the "mm" unit is a fixed non-editable suffix — NO dropdown. */}
                <EctUnitInput
                  unit="mm"
                  value={form.instrument.probeDiameter}
                  onChange={(v) => updateForm({ instrument: { ...form.instrument, probeDiameter: v } })}
                  placeholder="e.g. 15 or 12.7"
                />
              </div>''', "probe diameter typable")

# ── T6: Purpose — TWO rich-text boxes with the full toolbar ──
rep('''        {/* ─── 6. PURPOSE — fixed wording; ONLY the equipment name and
                identification number are editable (in normal text, NO
                automatic highlight colour — the user may apply their own
                highlighting manually if required) ─── */}
        <Card>
          <CardHeader>
            <CardTitle className="text-base">6. Purpose (fixed text — equipment name &amp; ID editable)</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            <p className="text-justify text-sm leading-7">
              {(() => {
                const segs = ECT_PURPOSE_TEXT.split(/\\{equipmentName\\}|\\{equipmentIdNo\\}/);
                const placeholders = ECT_PURPOSE_TEXT.match(/\\{equipmentName\\}|\\{equipmentIdNo\\}/g) ?? [];
                const nodes: React.ReactNode[] = [];
                segs.forEach((seg, i) => {
                  if (seg) nodes.push(<span key={`s${i}`}>{seg}</span>);
                  if (i < placeholders.length) {
                    const isName = placeholders[i] === "{equipmentName}";
                    const val = isName ? form.equipmentName : form.equipmentIdNo;
                    nodes.push(
                      // Normal-text inline edit — the field grows and shrinks
                      // with its content so spacing and alignment follow the
                      // entered text; it can never overlap or leave the
                      // paragraph (inline-block flows with the sentence).
                      <input
                        key={`h${i}`}
                        value={val}
                        onChange={(e) => updateForm(isName ? { equipmentName: e.target.value } : { equipmentIdNo: e.target.value })}
                        placeholder={isName ? "equipment name" : "identification no."}
                        className="mx-1 inline-block rounded border border-zinc-300 bg-transparent px-1 py-0.5 text-sm text-zinc-900 outline-none focus:border-zinc-500"
                        style={{ width: `${Math.min(46, Math.max(10, val.length + 2))}ch` }}
                      />,
                    );
                  }
                });
                return nodes;
              })()}
            </p>
            <p className="text-xs text-muted-foreground">
              The paragraph wording is fixed — only the equipment name and identification number can be edited.
              They display as normal text (no automatic highlight); apply any highlighting manually if required.
            </p>''',
'''        {/* ─── 6. PURPOSE — TWO editable rich-text boxes. Select text and
                apply Bold / Italic / Underline / text colour / highlight /
                alignment (incl. Justify) with the floating toolbar — nothing
                is forced by default; normal text stays normal. Formatting is
                preserved into the final PDF and Word documents. The reference
                sentence stays live (equipment name / ID substituted) until
                the box is edited. ─── */}
        <Card>
          <CardHeader>
            <CardTitle className="text-base">6. Purpose</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="space-y-1.5">
              <Label className="text-sm font-semibold">Purpose</Label>
              <RichTextArea
                value={ectRenderPurposeText(form.purposeText1, form)}
                onChange={(v) => updateForm({ purposeText1: v })}
                rows={5}
                showAlignButtons
                placeholder="Purpose of this inspection — select text to format it (bold, italic, underline, colour, highlight, alignment)."
              />
              <p className="text-xs text-muted-foreground">
                Select text to apply bold, italic, underline, text colour, highlighting or alignment (including Justify).
                No formatting is applied automatically — plain text stays plain until you choose otherwise.
              </p>
            </div>
            <div className="space-y-1.5">
              <Label className="text-sm font-semibold">Additional remarks (optional)</Label>
              <RichTextArea
                value={form.purposeText2}
                onChange={(v) => updateForm({ purposeText2: v })}
                rows={4}
                showAlignButtons
                placeholder="Optional second rich-text block — same formatting controls, printed after the Purpose text."
              />
            </div>''', "purpose rich text")

# ── T5: Row / Column numbering mutually exclusive with remove controls ──
rep('''            <div className="space-y-2">
              <Label>Row Numbering</Label>
              <EctSelect
                fieldKey="rowNumbering"
                value={form.tubeIdentification.rowNumbering}
                onChange={(v) => updateForm({ tubeIdentification: { ...form.tubeIdentification, rowNumbering: v } })}
                placeholder="Select"
              />
            </div>
            <div className="space-y-2">
              <Label>Column Numbering</Label>
              <EctSelect
                fieldKey="columnNumbering"
                value={form.tubeIdentification.columnNumbering}
                onChange={(v) => updateForm({ tubeIdentification: { ...form.tubeIdentification, columnNumbering: v } })}
                placeholder="Select"
              />
            </div>''',
'''            {/* Row Numbering and Column Numbering are MUTUALLY EXCLUSIVE:
                selecting one disables + visually blurs the other; each has a
                minus/remove control so the selection can be cleared and the
                other method chosen. Both can never be active together (the
                saved state enforces it too). */}
            <div className={`space-y-2 ${form.tubeIdentification.columnNumbering ? "opacity-60" : ""}`}>
              <div className="flex items-center justify-between">
                <Label>Row Numbering</Label>
                {form.tubeIdentification.rowNumbering && (
                  <button
                    type="button"
                    onClick={() => updateForm({ tubeIdentification: { ...form.tubeIdentification, rowNumbering: "" } })}
                    className="rounded-full bg-red-600 p-1 text-white hover:bg-red-700"
                    title="Remove Row Numbering selection"
                  >
                    <X className="h-3 w-3" />
                  </button>
                )}
              </div>
              <EctSelect
                fieldKey="rowNumbering"
                value={form.tubeIdentification.rowNumbering}
                disabled={!!form.tubeIdentification.columnNumbering}
                dimmed={!!form.tubeIdentification.columnNumbering}
                onChange={(v) => updateForm({
                  tubeIdentification: {
                    ...form.tubeIdentification,
                    rowNumbering: v,
                    columnNumbering: v ? "" : form.tubeIdentification.columnNumbering,
                  },
                })}
                placeholder="Select"
              />
              {form.tubeIdentification.columnNumbering && (
                <p className="text-[10px] leading-tight text-zinc-500">
                  Column Numbering is selected — remove it to enable Row Numbering.
                </p>
              )}
            </div>
            <div className={`space-y-2 ${form.tubeIdentification.rowNumbering ? "opacity-60" : ""}`}>
              <div className="flex items-center justify-between">
                <Label>Column Numbering</Label>
                {form.tubeIdentification.columnNumbering && (
                  <button
                    type="button"
                    onClick={() => updateForm({ tubeIdentification: { ...form.tubeIdentification, columnNumbering: "" } })}
                    className="rounded-full bg-red-600 p-1 text-white hover:bg-red-700"
                    title="Remove Column Numbering selection"
                  >
                    <X className="h-3 w-3" />
                  </button>
                )}
              </div>
              <EctSelect
                fieldKey="columnNumbering"
                value={form.tubeIdentification.columnNumbering}
                disabled={!!form.tubeIdentification.rowNumbering}
                dimmed={!!form.tubeIdentification.rowNumbering}
                onChange={(v) => updateForm({
                  tubeIdentification: {
                    ...form.tubeIdentification,
                    columnNumbering: v,
                    rowNumbering: v ? "" : form.tubeIdentification.rowNumbering,
                  },
                })}
                placeholder="Select"
              />
              {form.tubeIdentification.rowNumbering && (
                <p className="text-[10px] leading-tight text-zinc-500">
                  Row Numbering is selected — remove it to enable Column Numbering.
                </p>
              )}
            </div>''', "numbering exclusivity")

# ── T3: Tube Number accepts numbers only (input filters live) ──
rep('''                            <td className="border-b px-2 py-1">
                              <Input className="h-8 bg-white/90 text-sm text-zinc-900"
                                value={r.tubeNo}
                                onChange={(e) => patchRegisterRow(r.id, { tubeNo: e.target.value })}
                                placeholder="e.g. 12" />
                            </td>''',
'''                            <td className="border-b px-2 py-1">
                              {/* NUMBERS ONLY — alphabetic and unwanted characters
                                  are stripped as they are typed, so the stored and
                                  printed value is always a clean number. */}
                              <Input
                                className="h-8 bg-white/90 text-sm text-zinc-900"
                                inputMode="numeric"
                                value={r.tubeNo}
                                onChange={(e) => patchRegisterRow(r.id, { tubeNo: e.target.value.replace(/[^0-9]/g, "") })}
                                placeholder="e.g. 12"
                                title="Numbers only"
                              />
                            </td>''', "tubeNo numeric")

# ── T13: Personnel — every row editable on plain white ──
rep('''                  {form.personnel.map((p, i) => (
                    <tr key={p.id} className={p.fixed ? "bg-[#f1f4f9]" : ""}>
                      <td className="border-b px-3 py-1.5 text-center tabular-nums">{i + 1}</td>
                      <td className="border-b px-3 py-1.5">
                        {p.fixed ? (
                          <span className="flex items-center gap-1.5 font-semibold">
                            <Lock className="h-3 w-3 text-zinc-500" />{p.name}
                          </span>
                        ) : (
                          <Input className="h-8 text-sm" value={p.name}
                            onChange={(e) => patchPersonnelRow(p.id, { name: e.target.value })}
                            placeholder="Name" />
                        )}
                      </td>
                      <td className="border-b px-3 py-1.5">
                        {p.fixed ? (
                          <span className="text-zinc-600">{p.position || "—"}</span>
                        ) : (
                          <Input className="h-8 text-sm" value={p.position}
                            onChange={(e) => patchPersonnelRow(p.id, { position: e.target.value })}
                            placeholder="Position" />
                        )}
                      </td>
                      <td className="border-b px-3 py-1.5">
                        {p.fixed ? (
                          <span className="whitespace-pre-line text-zinc-600">{p.qualification || "—"}</span>
                        ) : (
                          <Input className="h-8 text-sm" value={p.qualification}
                            onChange={(e) => patchPersonnelRow(p.id, { qualification: e.target.value })}
                            placeholder="Qualification" />
                        )}
                      </td>
                      <td className="border-b px-3 py-1.5 text-center">
                        {!p.fixed && (
                          <button
                            onClick={() => removePersonnelRow(p.id)}
                            className="rounded-full bg-red-600 p-1 text-white hover:bg-red-700"
                            title="Remove personnel row"
                          >
                            <X className="h-3 w-3" />
                          </button>
                        )}
                      </td>
                    </tr>
                  ))}''',
'''                  {form.personnel.map((p, i) => (
                    // Every row is a plain, editable, white entry — no locked
                    // prefill block, no coloured background anywhere.
                    <tr key={p.id} className="bg-white">
                      <td className="border-b px-3 py-1.5 text-center tabular-nums">{i + 1}</td>
                      <td className="border-b px-3 py-1.5">
                        <Input className="h-8 text-sm" value={p.name}
                          onChange={(e) => patchPersonnelRow(p.id, { name: e.target.value })}
                          placeholder="Name" />
                      </td>
                      <td className="border-b px-3 py-1.5">
                        <Input className="h-8 text-sm" value={p.position}
                          onChange={(e) => patchPersonnelRow(p.id, { position: e.target.value })}
                          placeholder="Position / Designation" />
                      </td>
                      <td className="border-b px-3 py-1.5">
                        <Input className="h-8 text-sm" value={p.qualification}
                          onChange={(e) => patchPersonnelRow(p.id, { qualification: e.target.value })}
                          placeholder="Qualification" />
                      </td>
                      <td className="border-b px-3 py-1.5 text-center">
                        <button
                          onClick={() => removePersonnelRow(p.id)}
                          className="rounded-full bg-red-600 p-1 text-white hover:bg-red-700"
                          title="Remove personnel row"
                        >
                          <X className="h-3 w-3" />
                        </button>
                      </td>
                    </tr>
                  ))}''', "personnel rows")

rep('''              <p className="text-xs text-muted-foreground flex items-center gap-1">
                <Lock className="h-3 w-3" /> The first row is part of the report format and is locked.
              </p>''',
'''              <p className="text-xs text-muted-foreground">
                Every row is editable and saved with the report; add as many personnel rows as required.
              </p>''', "personnel footer")

# ── helpers: drop the fixed-row guards ──
rep('''  // ── personnel (first row is LOCKED — never editable, never removable) ──
  function addPersonnelRow() {
    setForm((f) => ({
      ...f,
      personnel: [...f.personnel, { id: newEctRowId(), name: "", position: "", qualification: "" } as EctPersonnelRow],
    }));
  }

  function patchPersonnelRow(id: string, patch: Partial<EctPersonnelRow>) {
    setForm((f) => ({
      ...f,
      personnel: f.personnel.map((p) => (p.fixed ? p : p.id === id ? { ...p, ...patch } : p)),
    }));
  }

  function removePersonnelRow(id: string) {
    setForm((f) => ({ ...f, personnel: f.personnel.filter((p) => !p.fixed && p.id !== id) }));
  }''',
'''  // ── personnel — every row editable, every row removable ──
  function addPersonnelRow() {
    setForm((f) => ({ ...f, personnel: [...f.personnel, blankEctPersonnelRow()] }));
  }

  function patchPersonnelRow(id: string, patch: Partial<EctPersonnelRow>) {
    setForm((f) => ({
      ...f,
      personnel: f.personnel.map((p) => (p.id === id ? { ...p, ...patch } : p)),
    }));
  }

  function removePersonnelRow(id: string) {
    setForm((f) => ({ ...f, personnel: f.personnel.filter((p) => p.id !== id) }));
  }''', "personnel helpers")

open(path, "w", encoding="utf8").write(s)
print("ect form view:", n, "replacements")
