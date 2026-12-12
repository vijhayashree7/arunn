#!/usr/bin/env python3
"""Round 13b — Vessel + Tank Weld Scan: Equipment Make/Model become the
restricted dropdowns (Olympus/Modsonic + Other-Custom; 4 reference models +
Other-Custom) via ConsumableSelector; Serial Number stays a plain input."""
P = "src/components/views/pipeline-report-form-view.tsx"
s = open(P).read()

MAKE_OPTS = '{ value: "Olympus", label: "Olympus" }, { value: "Modsonic", label: "Modsonic" }'
MODEL_OPTS = ('{ value: "Epoch 600", label: "Epoch 600" }, { value: "Epoch 650", label: "Epoch 650" }, '
              '{ value: "USM Go", label: "USM Go" }, { value: "MasterScan", label: "MasterScan" }')

TEMPLATE = '''                {([
                  ["Equipment Make", "@MAKE@", "e.g. Olympus / Krautkramer / Sonatest"],
                  ["Equipment Model", "@MODEL@", "e.g. EPOCH 650 / USM Go"],
                  ["Equipment Serial Number", "@SERIAL@", "Instrument serial number"],
                ] as const).map(([label, fieldKey, placeholder]) => (
                  <tr key={fieldKey} className="border-b border-zinc-200">
                    <td className="bg-[#f1f4f9] border-r border-zinc-200 px-3 py-2 font-medium text-zinc-700">
                      {label}
                    </td>
                    <td className="px-2 py-1.5">
                      {/* Machine Make / Model: restricted dropdowns (identical to
                         the Piping Weld Scan instrument table) with an Other /
                         Custom free-text entry; Serial Number stays free text. */}
                      {fieldKey === "@MAKE@" || fieldKey === "@MODEL@" ? (
                        <ConsumableSelector
                          value={header[fieldKey]}
                          onChange={(v) => updateHeader(fieldKey, v)}
                          options={fieldKey === "@MAKE@"
                            ? [@MAKEOPTS@]
                            : [@MODELOPTS@]}
                          placeholder="Select"
                          customPrompt={fieldKey === "@MAKE@" ? "Enter machine make" : "Enter model"}
                        />
                      ) : (
                        <Input
                          className="h-8 text-sm"
                          value={header[fieldKey]}
                          onChange={(e) => updateHeader(fieldKey, e.target.value)}
                          placeholder={placeholder}
                        />
                      )}
                    </td>'''

for prefix in ("vws", "tws"):
    make_key = prefix + "EquipmentMake"
    model_key = prefix + "EquipmentModel"
    serial_key = prefix + "EquipmentSerialNo"
    old = ('''                {([
                  ["Equipment Make", "''' + make_key + '''", "e.g. Olympus / Krautkramer / Sonatest"],
                  ["Equipment Model", "''' + model_key + '''", "e.g. EPOCH 650 / USM Go"],
                  ["Equipment Serial Number", "''' + serial_key + '''", "Instrument serial number"],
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
                    </td>''')
    new = ('''                {([
                  ["Equipment Make", "''' + make_key + '''", "e.g. Olympus / Krautkramer / Sonatest"],
                  ["Equipment Model", "''' + model_key + '''", "e.g. EPOCH 650 / USM Go"],
                  ["Equipment Serial Number", "''' + serial_key + '''", "Instrument serial number"],
                ] as const).map(([label, fieldKey, placeholder]) => (
                  <tr key={fieldKey} className="border-b border-zinc-200">
                    <td className="bg-[#f1f4f9] border-r border-zinc-200 px-3 py-2 font-medium text-zinc-700">
                      {label}
                    </td>
                    <td className="px-2 py-1.5">
                      {/* Machine Make / Model: restricted dropdowns (identical to
                         the Piping Weld Scan instrument table) with an Other /
                         Custom free-text entry; Serial Number stays free text. */}
                      {fieldKey === "''' + make_key + '''" || fieldKey === "''' + model_key + '''" ? (
                        <ConsumableSelector
                          value={header[fieldKey]}
                          onChange={(v) => updateHeader(fieldKey, v)}
                          options={fieldKey === "''' + make_key + '''"
                            ? [''' + MAKE_OPTS + ''']
                            : [''' + MODEL_OPTS + ''']}
                          placeholder="Select"
                          customPrompt={fieldKey === "''' + make_key + '''" ? "Enter machine make" : "Enter model"}
                        />
                      ) : (
                        <Input
                          className="h-8 text-sm"
                          value={header[fieldKey]}
                          onChange={(e) => updateHeader(fieldKey, e.target.value)}
                          placeholder={placeholder}
                        />
                      )}
                    </td>''')
    n = s.count(old)
    assert n == 1, f"{prefix}: found {n} occurrences of the old block"
    s = s.replace(old, new)

open(P, "w").write(s)
print("VWS + TWS Equipment Make/Model done")
