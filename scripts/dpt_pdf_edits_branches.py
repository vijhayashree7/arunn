#!/usr/bin/env python3
"""DPT redesign phase 4b — rewire the 9 Piping/Vessel/Tank DPT PDF sections
to the shared 10pt renderers. Span replacements with unique anchors."""
P = "src/lib/pdf/pipeline-report.ts"
s = open(P, encoding="utf-8").read()
orig_len = len(s)
applied = []

def replace_span(start_anchor, end_anchor, new_text, label, from_index=0, include_end=False):
    global s
    i = s.find(start_anchor, from_index)
    assert i != -1, f"start missing: {label}"
    j = s.find(end_anchor, i + len(start_anchor))
    assert j != -1, f"end missing: {label}"
    if include_end:
        j += len(end_anchor)
    s = s[:i] + new_text + s[j:]
    applied.append(label)
    return i

PROC_ROWS_DPT = """      const procedureRows: Array<[string, string | null]> = [
        ["Date of Examination", dptReport.dptDateOfExamination
          ? new Date(dptReport.dptDateOfExamination).toISOString().slice(0, 10)
          : null],
        ["Testing Standard", dptReport.dptTestingStandard],
        ["Acceptance Criteria", dptReport.dptAcceptanceCriteria],
        ["Surface Preparation", dptReport.dptSurfacePreparation],
        ["Surface Temperature", dptReport.dptSurfaceTemperature],
        ["Penetrant Type", dptReport.dptPenetrantType],
        ["Penetrant Process", dptReport.dptPenetrantProcess],
        ["Method of Pre-cleaning", dptReport.dptMethodOfPreCleaning],
        ["Drying Time After Pre-cleaning", dptReport.dptDryingTimeAfterPreCleaning],
        ["Method of Applying Penetrant", dptReport.dptMethodOfApplyingPenetrant],
        ["Penetrating Time", dptReport.dptPenetratingTime],
        ["Method of Removing Excess Penetrant", dptReport.dptMethodOfRemovingExcessPenetrant],
        ["Method of Applying Developer", dptReport.dptMethodOfApplyingDeveloper],
        ["Development Time", dptReport.dptDevelopmentTime],
        ["Interpretation Time", dptReport.dptInterpretationTime],
        ["Lighting Equipment", dptReport.dptLightingEquipment],
        ["Post Cleaning", dptReport.dptPostCleaning],
      ];
      y = drawDptProcedureTable(doc, procedureRows, `${pdptBranch.sub("Dye Penetrant Procedure")} DYE PENETRANT PROCEDURE`, "#3a1d4a", y, pageW, pageMaxY, addNewPage);"""

PROC_ROWS_VDPT = """      const procedureRows: Array<[string, string | null]> = [
        ["Date of Examination", vdptReport.dptDateOfExamination
          ? new Date(vdptReport.dptDateOfExamination).toISOString().slice(0, 10)
          : null],
        ["Testing Standard", vdptReport.dptTestingStandard],
        ["Acceptance Criteria", vdptReport.dptAcceptanceCriteria],
        ["Surface Preparation", vdptReport.dptSurfacePreparation],
        ["Surface Temperature", vdptReport.dptSurfaceTemperature],
        ["Penetrant Type", vdptReport.dptPenetrantType],
        ["Penetrant Process", vdptReport.dptPenetrantProcess],
        ["Method of Pre-cleaning", vdptReport.dptMethodOfPreCleaning],
        ["Drying Time After Pre-cleaning", vdptReport.dptDryingTimeAfterPreCleaning],
        ["Method of Applying Penetrant", vdptReport.dptMethodOfApplyingPenetrant],
        ["Penetrating Time", vdptReport.dptPenetratingTime],
        ["Method of Removing Excess Penetrant", vdptReport.dptMethodOfRemovingExcessPenetrant],
        ["Method of Applying Developer", vdptReport.dptMethodOfApplyingDeveloper],
        ["Development Time", vdptReport.dptDevelopmentTime],
        ["Interpretation Time", vdptReport.dptInterpretationTime],
        ["Lighting Equipment", vdptReport.dptLightingEquipment],
        ["Post Cleaning", vdptReport.dptPostCleaning],
      ];
      y = drawDptProcedureTable(doc, procedureRows, `${vdptBranch.sub("Dye Penetrant Testing Parameters")} Dye Penetrant Testing Parameters`, "#3a1d4a", y, pageW, pageMaxY, addNewPage);"""

PROC_ROWS_TDPT = """      const procedureRows: Array<[string, string | null]> = [
        ["Date of Examination", tdptReport.tdptDateOfExamination
          ? new Date(tdptReport.tdptDateOfExamination).toISOString().slice(0, 10)
          : null],
        ["Testing Standard", tdptReport.tdptTestingStandard],
        ["Acceptance Criteria", tdptReport.tdptAcceptanceCriteria],
        ["Surface Preparation", tdptReport.tdptSurfacePreparation],
        ["Surface Temperature", tdptReport.tdptSurfaceTemperature],
        ["Penetrant Type", tdptReport.tdptPenetrantType],
        ["Penetrant Process", tdptReport.tdptPenetrantProcess],
        ["Method of Pre-cleaning", tdptReport.tdptMethodOfPreCleaning],
        ["Drying Time After Pre-cleaning", tdptReport.tdptDryingTimeAfterPreCleaning],
        ["Method of Applying Penetrant", tdptReport.tdptMethodOfApplyingPenetrant],
        ["Penetrating Time", tdptReport.tdptPenetratingTime],
        ["Method of Removing Excess Penetrant", tdptReport.tdptMethodOfRemovingExcessPenetrant],
        ["Method of Applying Developer", tdptReport.tdptMethodOfApplyingDeveloper],
        ["Development Time", tdptReport.tdptDevelopmentTime],
        ["Interpretation Time", tdptReport.tdptInterpretationTime],
        ["Lighting Equipment", tdptReport.tdptLightingEquipment],
        ["Post Cleaning", tdptReport.tdptPostCleaning],
      ];
      y = drawDptProcedureTable(doc, procedureRows, `${tdptBranch.sub("Dye Penetrant Testing Parameters")} Dye Penetrant Testing Parameters`, tdptAccent, y, pageW, pageMaxY, addNewPage);"""

CONS_ROWS_PDPT = """      const consumableRows: Array<[string, string | null, string | null]> = [
        ["Solvent", dptReport.dptSolventMake, dptReport.dptSolventProduct ?? dptReport.dptSolventCleaner],
        ["Penetrant", dptReport.dptPenetrantMake, dptReport.dptPenetrantProduct ?? dptReport.dptPenetrant],
        ["Developer", dptReport.dptDeveloperMake, dptReport.dptDeveloperProduct ?? dptReport.dptDeveloper],
      ];
      y = drawDptConsumablesTable(doc, consumableRows, `${pdptBranch.sub("Consumable Details")} Consumable Details`, "#3a1d4a", y, pageW, pageMaxY, addNewPage, contentTopY);"""

CONS_ROWS_VDPT = """      const consumableRows: Array<[string, string | null, string | null]> = [
        ["Solvent", vdptReport.vdptSolventMake, vdptReport.vdptSolventProduct],
        ["Penetrant", vdptReport.vdptPenetrantMake, vdptReport.vdptPenetrantProduct],
        ["Developer", vdptReport.vdptDeveloperMake, vdptReport.vdptDeveloperProduct],
      ];
      y = drawDptConsumablesTable(doc, consumableRows, `${vdptBranch.sub("Consumable Details")} Consumable Details`, "#3a1d4a", y, pageW, pageMaxY, addNewPage, contentTopY);"""

CONS_ROWS_TDPT = """      const consumableRows: Array<[string, string | null, string | null]> = [
        ["Solvent", tdptReport.tdptSolventMake, tdptReport.tdptSolventProduct],
        ["Penetrant", tdptReport.tdptPenetrantMake, tdptReport.tdptPenetrantProduct],
        ["Developer", tdptReport.tdptDeveloperMake, tdptReport.tdptDeveloperProduct],
      ];
      y = drawDptConsumablesTable(doc, consumableRows, `${tdptBranch.sub("Consumable Details")} Consumable Details`, tdptAccent, y, pageW, pageMaxY, addNewPage, contentTopY);"""

def results_call(rows_expr, branch, heading, empty_text, accent):
    return """    y = drawDptResultsTable(
      doc,
      """ + rows_expr + """,
      `${""" + branch + """.sub(""" + heading + """)} """ + heading.strip('"') + """`,
      """ + accent + """,
      \"""" + empty_text + """\",
      y, pageW, pageMaxY, addNewPage, contentTopY,
    );"""

# ─── 1-3. PIPELINE_DPT ───
replace_span("      const procRowH_local = 18;", "      y += 8;\n    }", PROC_ROWS_DPT, "piping procedure → helper")
replace_span("      const consRowH_local = 18;", "      y += 10;\n    }", CONS_ROWS_PDPT, "piping consumables → helper")
replace_span(
    "    const dptObs = dptReport.dptObservations ?? report.dptObservations ?? [];",
    '  } else if (reportType === "VESSEL_DPT") {',
"""    const dptObs = dptReport.dptObservations ?? report.dptObservations ?? [];
    // Redesigned 10 pt results table (see drawDptResultsTable). Legacy
    // observation rows fall back to remarks / result for the Observation
    // & Result cell — no saved data is dropped.
    y = drawDptResultsTable(
      doc,
      (dptObs as Array<Record<string, unknown>>).map((o, i) => ({
        serialNo: (o.serialNo as number) ?? i + 1,
        part: String(o.description ?? ""),
        weld: String(o.weldType ?? ""),
        dim: String(o.weldDimension ?? ""),
        indType: String(o.indicationType ?? ""),
        size: String(o.indicationSize ?? ""),
        obs: String(o.observationResult || o.remarks || o.result || ""),
      })),
      `${pdptBranch.sub("DPT Inspection Results")} DPT Inspection Results`,
      "#3a1d4a",
      "No DPT observations recorded.",
      y, pageW, pageMaxY, addNewPage, contentTopY,
    );
  } else if (reportType === "VESSEL_DPT") {""",
    "piping results → helper", include_end=True)

# ─── 4-6. VESSEL_DPT ───
vdpt_idx = s.find("const vdptBranch = makeTocBranch")
assert vdpt_idx != -1
replace_span("      const procRowH = 18;", "      y += 8;\n    }", PROC_ROWS_VDPT, "vessel procedure → helper", from_index=vdpt_idx)
vdpt_cons = s.find("const vdptBranch = makeTocBranch")  # recompute (string shifted)
replace_span("      const consHeaderH = 36;", "      y += 10;\n    }", CONS_ROWS_VDPT, "vessel consumables → helper", from_index=vdpt_cons)
replace_span(
    "      const vdptObs = vdptReport.dptObservations ?? report.dptObservations ?? [];",
    '  } else if (reportType === "VESSEL_MPT") {',
"""    const vdptObs = vdptReport.dptObservations ?? report.dptObservations ?? [];
    // Redesigned 10 pt results table — new column set with Weld Dimension
    // and Type of Indication; legacy rows fall back to remarks / result
    // for the Observation & Result cell.
    y = drawDptResultsTable(
      doc,
      (vdptObs as Array<Record<string, unknown>>).map((o, i) => ({
        serialNo: (o.serialNo as number) ?? i + 1,
        part: String(o.description ?? ""),
        weld: String(o.weldType ?? ""),
        dim: String(o.weldDimension ?? ""),
        indType: String(o.indicationType ?? ""),
        size: String(o.indicationSize ?? ""),
        obs: String(o.observationResult || o.remarks || o.result || ""),
      })),
      `${vdptBranch.sub("Dye Penetrant Testing Details")} Dye Penetrant Testing Details`,
      "#3a1d4a",
      "No DPT details recorded.",
      y, pageW, pageMaxY, addNewPage, contentTopY,
    );
  } else if (reportType === "VESSEL_MPT") {""",
    "vessel results → helper", include_end=True)

# ─── 7-9. TANK_DPT ───
tdpt_idx = s.find("const tdptAccent")
assert tdpt_idx != -1
replace_span("      const procRowH = 18;", "      y += 8;\n    }", PROC_ROWS_TDPT, "tank procedure → helper", from_index=tdpt_idx)
tdpt_idx2 = s.find("const tdptAccent")
replace_span("      const consHeaderH = 36;", "      y += 10;\n    }", CONS_ROWS_TDPT, "tank consumables → helper", from_index=tdpt_idx2)
replace_span(
    "      let tdptObs: Array<Record<string, string>> = [];",
    '  } else if (reportType === "TANK_MPT") {',
"""    let tdptObs: Array<Record<string, string>> = [];
    try {
      const parsed = JSON.parse(tdptReport.tdptObservationRows ?? "[]");
      if (Array.isArray(parsed)) tdptObs = parsed;
    } catch {}
    // Redesigned 10 pt results table — new column set with Type of Weld
    // and Type of Indication. Legacy idNo values stay stored in the JSON
    // but are no longer a displayed column.
    y = drawDptResultsTable(
      doc,
      tdptObs.map((o, i) => ({
        serialNo: i + 1,
        part: String(o.partDetails ?? ""),
        weld: String(o.weldType ?? ""),
        dim: String(o.weldDimension ?? ""),
        indType: String(o.indicationType ?? ""),
        size: String(o.indicationSize ?? ""),
        obs: String(o.observationResult || ""),
      })),
      `${tdptBranch.sub("Dye Penetrant Testing Details")} Dye Penetrant Testing Details`,
      tdptAccent,
      "No DPT details recorded.",
      y, pageW, pageMaxY, addNewPage, contentTopY,
    );
  } else if (reportType === "TANK_MPT") {""",
    "tank results → helper", include_end=True)

open(P, "w", encoding="utf-8").write(s)
print("PHASE 4b OK —", len(applied), "edits applied")
for a in applied:
    print("  ✓", a)
print(f"size {orig_len} → {len(s)}")
