#!/usr/bin/env python3
"""Split the combined "Observation & Result" column into Observation + Result
across the PDF tables (VESSEL_MPT, TANK_MPT, VESSEL_WELD_SCAN, TANK_WELD_SCAN
inline tables + the three drawDptResultsTable call sites), with the Result
cell rendered Accepted/Rejected in green/red on a light highlight."""

PATH = "src/lib/pdf/pipeline-report.ts"
src = open(PATH).read()

def rep(old, new, count):
    n = src.count(old)
    assert n == count, f"expected {count} occurrence(s), found {n}:\n{old[:120]}"
    return src.replace(old, new)

# ── VMPT + TMPT widths (identical blocks, both need the split) ──
src = rep(
    """      const vObsW = Math.max(100, vUsable - vSlW - vPartW - vIdW - vDimW - vJointW - vSizeW);
      const vColWidths = [vSlW, vPartW, vIdW, vDimW, vJointW, vSizeW, vObsW];""",
    """      // Observation and Result are separate columns; Result is a narrow
      // dropdown column sized for the "Rejected" label at the body font.
      const vResW = orientation === "landscape" ? 66 : 58;
      const vObsW = Math.max(80, vUsable - vSlW - vPartW - vIdW - vDimW - vJointW - vSizeW - vResW);
      const vColWidths = [vSlW, vPartW, vIdW, vDimW, vJointW, vSizeW, vObsW, vResW];""",
    2,
)

# ── VMPT + TMPT headers ──
src = rep(
    '"Size of Indication\\nApprox. (mm)", "Observation & Result"];',
    '"Size of Indication\\nApprox. (mm)", "Observation", "Result"];',
    2,
)

# ── VWS + TWS widths ──
src = rep(
    """      const dObsW = Math.max(110, dUsable - dSlW - dCompW - dWeldW - dDimW - dAngleW - dFreqW);""",
    """      // Observation and Result are separate columns; Result is a narrow
      // dropdown column sized for the "Rejected" label at the body font.
      const dResW = orientation === "landscape" ? 66 : 58;
      const dObsW = Math.max(80, dUsable - dSlW - dCompW - dWeldW - dDimW - dAngleW - dFreqW - dResW);""",
    2,
)
src = rep(
    "const dColWidths = [dSlW, dCompW, dWeldW, dDimW, dAngleW, dFreqW, dObsW];",
    "const dColWidths = [dSlW, dCompW, dWeldW, dDimW, dAngleW, dFreqW, dObsW, dResW];",
    2,
)

# ── VWS + TWS headers ──
src = rep(
    '"Probe Frequency", "Observation & Result"];',
    '"Probe Frequency", "Observation", "Result"];',
    2,
)

# ── VMPT + TMPT row cells + metrics (Result measured bold, centered) ──
src = rep(
    """          obs.observationResult ?? "—",
        ];
        const { linesPer, rowH: rh, lineH } = gridRowMetrics(doc, cells, vColWidths, [], TABLE_BODY_FONT, 26);""",
    """          obs.observationResult ?? "—",
          obs.result === "Accepted" || obs.result === "Rejected" ? obs.result : "—",
        ];
        const { linesPer, rowH: rh, lineH } = gridRowMetrics(doc, cells, vColWidths, [vColWidths.length - 1], TABLE_BODY_FONT, 26);""",
    2,
)

# ── VMPT + TMPT aligns + styled draw ──
src = rep(
    """        const aligns: Array<"left" | "center"> = vHeaders.map((_, i) => (i === 0 ? "center" : "left"));
        drawGridRow(doc, linesPer, vColWidths, y, rh, lineH, aligns, []);""",
    """        const aligns: Array<"left" | "center"> = vHeaders.map((_, i) => (i === 0 || i === vHeaders.length - 1 ? "center" : "left"));
        const resStyle = obs.result === "Accepted"
          ? { bg: DPT_RESULT_ACCEPT_BG, fg: DPT_RESULT_ACCEPT_FG }
          : obs.result === "Rejected"
            ? { bg: DPT_RESULT_REJECT_BG, fg: DPT_RESULT_REJECT_FG }
            : undefined;
        const cellStyles = vHeaders.map((_, i) => (i === vHeaders.length - 1 ? resStyle : undefined));
        drawGridRow(doc, linesPer, vColWidths, y, rh, lineH, aligns, [], TABLE_BODY_FONT, cellStyles);""",
    2,
)

# ── VWS row cells + metrics + draw ──
src = rep(
    """          obs.observationResult ?? "",
        ];
        const { linesPer, rowH: rh, lineH } = gridRowMetrics(doc, cells, dColWidths, [0], TABLE_BODY_FONT, 26);""",
    """          obs.observationResult ?? "",
          obs.result === "Accepted" || obs.result === "Rejected" ? obs.result : "—",
        ];
        const { linesPer, rowH: rh, lineH } = gridRowMetrics(doc, cells, dColWidths, [0, dColWidths.length - 1], TABLE_BODY_FONT, 26);""",
    2,
)
src = rep(
    """        const aligns: Array<"left" | "center"> = dHeaders.map((_, i) => (i === 0 ? "center" : "left"));
        drawGridRow(doc, linesPer, dColWidths, y, rh, lineH, aligns, [0]);""",
    """        const aligns: Array<"left" | "center"> = dHeaders.map((_, i) => (i === 0 || i === dHeaders.length - 1 ? "center" : "left"));
        const resStyle = obs.result === "Accepted"
          ? { bg: DPT_RESULT_ACCEPT_BG, fg: DPT_RESULT_ACCEPT_FG }
          : obs.result === "Rejected"
            ? { bg: DPT_RESULT_REJECT_BG, fg: DPT_RESULT_REJECT_FG }
            : undefined;
        const cellStyles = dHeaders.map((_, i) => (i === dHeaders.length - 1 ? resStyle : undefined));
        drawGridRow(doc, linesPer, dColWidths, y, rh, lineH, aligns, [0], TABLE_BODY_FONT, cellStyles);""",
    2,
)

# ── drawDptResultsTable call sites: pass the stored Result ──
src = rep(
    '        obs: String(o.observationResult || o.remarks || o.result || ""),',
    """        obs: String(o.observationResult || o.remarks || o.result || ""),
        res: String(o.resultStatus ?? ""),""",
    2,
)
src = rep(
    '        obs: String(o.observationResult || ""),',
    """        obs: String(o.observationResult || ""),
        res: String(o.result ?? ""),""",
    1,
)

open(PATH, "w").write(src)
print("all replacements applied OK")
