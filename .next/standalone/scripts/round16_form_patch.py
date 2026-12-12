#!/usr/bin/env python3
"""Round 16 — form-side: Weld Scan Surface Preparation dropdown (DPT options)
+ Surface Temperature numeric with fixed °C suffix (Vessel + Tank)."""
P = "src/components/views/pipeline-report-form-view.tsx"
s = open(P).read()


def rep(old, new, count=1):
    global s
    n = s.count(old)
    assert n == count, f"expected {count}, found {n}: {old[:90]!r}"
    s = s.replace(old, new)


# Vessel + Tank Weld Scan "Other Testing Parameters": mark the two fields.
for pfx in ["vws", "tws"]:
    rep(f'''                  ["Surface Temperature", "{pfx}SurfaceTemperature", "e.g. 32 °C", "numeric"],
                  ["Method", "{pfx}TestingMethod", "e.g. Contact pulse echo"],
                  ["Couplant", "{pfx}Couplant", "e.g. Gel / oil / glycerine"],
                  ["Surface Preparation", "{pfx}SurfacePreparation", "e.g. Grinding / wire brush"],''',
        f'''                  ["Surface Temperature", "{pfx}SurfaceTemperature", "Enter temperature", "temp"],
                  ["Method", "{pfx}TestingMethod", "e.g. Contact pulse echo"],
                  ["Couplant", "{pfx}Couplant", "e.g. Gel / oil / glycerine"],
                  ["Surface Preparation", "{pfx}SurfacePreparation", "Select surface preparation", "prep"],''')

# Renderer: handle the two new widget kinds (identical renderer body in
# both sections → replace both occurrences).
rep('''                      {kind === "numeric" ? (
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
                      )}''',
    '''                      {kind === "temp" ? (
                        /* Numeric only, with a fixed non-editable °C unit —
                           the user types just the number (same behaviour as
                           the DPT Surface Temperature field). */
                        <UnitSuffixInput
                          value={header[fieldKey]}
                          onChange={(v) => updateHeader(fieldKey, v)}
                          unit="°C"
                          numericOnly
                          placeholder="Enter °C"
                        />
                      ) : kind === "prep" ? (
                        /* Same predefined options as the DPT Surface
                           Preparation dropdown (Grinding / Buffing / Wire
                           Brushing) + Custom free text. */
                        <DptSelectControl
                          value={header[fieldKey]}
                          onChange={(v) => updateHeader(fieldKey, v)}
                          options={DPT_SURFACE_PREPARATION_OPTIONS}
                          placeholder="Select surface preparation"
                          customLabel="Custom"
                        />
                      ) : kind === "numeric" ? (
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
                      )}''', count=2)

open(P, "w").write(s)
print(f"patched {P}")
