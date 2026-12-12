#!/usr/bin/env python3
"""Follow-up: vessel reading sub-headers — compass labels on VERTICAL.
(The main part-2 script applied everything else; this rep had a stale anchor.)"""

P = "src/components/views/pipeline-report-form-view.tsx"
s = open(P).read()

OLD = """                      <th className="border border-[#9ca3af] px-2 py-1.5 text-center font-normal" style={{ minWidth: 160 }}>12 O&apos;clock</th>
                      <th className="border border-[#9ca3af] px-2 py-1.5 text-center font-normal" style={{ minWidth: 160 }}>3 O&apos;clock</th>
                      <th className="border border-[#9ca3af] px-2 py-1.5 text-center font-normal" style={{ minWidth: 160 }}>6 O&apos;clock</th>
                      <th className="border border-[#9ca3af] px-2 py-1.5 text-center font-normal" style={{ minWidth: 160 }}>9 O&apos;clock</th>
                    </tr>
                  </thead>
                  <tbody>
                    {vutmShellRows.length === 0 && ("""
NEW = """                      {/* Reading columns: compass directions on a vertical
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
                    {vutmShellRows.length === 0 && ("""

n = s.count(OLD)
if n != 1:
    if s.count("VERTICAL\" ? \"North") >= 4:
        print("already applied")
        raise SystemExit(0)
    raise SystemExit(f"expected 1 occurrence, found {n}")
open(P, "w").write(s.replace(OLD, NEW, 1))
print("vessel sub-headers updated OK")
