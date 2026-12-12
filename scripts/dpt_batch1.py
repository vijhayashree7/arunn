#!/usr/bin/env python3
"""Batch 1: logo assets, schema customWeldType, shared libs, API field."""
import os, shutil, glob

# ── 1. Logo replacement ─────────────────────────────────────────────
SRC = "upload/arun tech.png"
# PDF + preview header logo (served by /api/settings/service-logo)
for old in glob.glob("storage/logos/service-company.*"):
    os.remove(old)
    print("removed old service logo:", old)
shutil.copyfile(SRC, "storage/logos/service-company.png")
print("service-company.png ← arun tech.png")
# App UI logo (login, sidebar, dashboards)
shutil.copyfile(SRC, "public/aruntech-logo.png")
print("public/aruntech-logo.png ← arun tech.png")
from PIL import Image
for p in ("storage/logos/service-company.png", "public/aruntech-logo.png"):
    print(p, Image.open(p).size)

# ── 2. Schema: DptObservation.customWeldType ────────────────────────
P = "prisma/schema.prisma"
s = open(P, encoding="utf-8").read()
if "customWeldType" in s:
    print("schema: customWeldType already present")
    old = None
else:
    old = "  weldType              String?  // Type of Weld (Butt Weld, Fillet Weld, etc.)\n"
new = ("  weldType              String?  // Type of Weld (Butt Weld, Fillet Weld, Other — custom value in customWeldType)\n"
       "  customWeldType        String?  // Free-text weld type when weldType = \"Other\" (DPT redesign)\n")
if old:
    assert s.count(old) == 1
    s = s.replace(old, new, 1)
    open(P, "w", encoding="utf-8").write(s)
    print("schema: customWeldType added")

# ── 3. dpt-units.ts: displayWeldType helper ─────────────────────────
P = "src/lib/dpt-units.ts"
s = open(P, encoding="utf-8").read()
if "displayWeldType" in s:
    print("dpt-units.ts: displayWeldType already present")
    old = None
else:
    old = """export function formatWithUnit("""
new = """/**
 * Display value for the "Type of Weld" column/field. When the user picked
 * "Other" and typed a custom weld type, the custom text is shown INSTEAD of
 * the literal "Other" (in the form table, the report preview and the
 * downloaded PDF). Falls back to the raw selection so nothing is hidden.
 */
export function displayWeldType(
  weldType: string | null | undefined,
  customWeldType: string | null | undefined,
): string {
  const wt = (weldType ?? "").trim();
  const custom = (customWeldType ?? "").trim();
  if (wt === "Other" && custom !== "") return custom;
  return wt;
}

export function formatWithUnit("""
if old:
    assert s.count(old) == 1
    s = s.replace(old, new, 1)
    open(P, "w", encoding="utf-8").write(s)
    print("dpt-units.ts: displayWeldType added")

# ── 4. report-frontpage.ts: equipment headings ──────────────────────
P = "src/lib/report-frontpage.ts"
s = open(P, encoding="utf-8").read()
old = """export function reportTitleFor(reportType: string | null | undefined): string {"""
new = """/**
 * Equipment-category heading shown in the report header between the
 * company name and the report title:
 *   Piping reports  → "Process Piping"
 *   Vessel reports  → "Process Vessel"
 *   Tank reports    → "Process Tank"
 * Metro reports are NOT covered by this map (they keep their own header).
 */
export const REPORT_TYPE_EQUIPMENT_HEADING: Record<string, string> = {
  PIPELINE_THICKNESS: "Process Piping",
  PIPELINE_VISUAL: "Process Piping",
  PIPELINE_CONDITION: "Process Piping",
  PIPELINE_DPT: "Process Piping",
  PIPELINE_MPT: "Process Piping",
  PIPELINE_WELD_SCAN: "Process Piping",
  VESSEL_DPT: "Process Vessel",
  VESSEL_MPT: "Process Vessel",
  VESSEL_WELD_SCAN: "Process Vessel",
  VESSEL_UTM: "Process Vessel",
  TANK_DPT: "Process Tank",
  TANK_MPT: "Process Tank",
  TANK_WELD_SCAN: "Process Tank",
  TANK_UTM: "Process Tank",
};

export function equipmentHeadingFor(reportType: string): string | null {
  return REPORT_TYPE_EQUIPMENT_HEADING[reportType] ?? null;
}

export function reportTitleFor(reportType: string): string {"""
assert s.count(old) == 1
s = s.replace(old, new, 1)
open(P, "w", encoding="utf-8").write(s)
print("report-frontpage.ts: equipment headings added")

# ── 5. dpt-observations API: accept customWeldType ──────────────────
P = "src/app/api/pipeline-inspections/[id]/dpt-observations/route.ts"
s = open(P, encoding="utf-8").read()
old = "      weldType: body.weldType?.trim() || null,\n"
new = ("      weldType: body.weldType?.trim() || null,\n"
       "      customWeldType: body.customWeldType?.trim() || null,\n")
assert s.count(old) == 1
s = s.replace(old, new, 1)
open(P, "w", encoding="utf-8").write(s)
print("dpt-observations POST: customWeldType accepted")

P2 = "src/app/api/pipeline-inspections/[id]/dpt-observations/[obsId]/route.ts"
if os.path.exists(P2):
    s = open(P2, encoding="utf-8").read()
    if "customWeldType" not in s:
        old = "weldType: body.weldType?.trim() ?? existing.weldType,\n"
        new = ("weldType: body.weldType?.trim() ?? existing.weldType,\n"
               "      customWeldType: body.customWeldType?.trim() ?? existing.customWeldType,\n")
        assert s.count(old) == 1, "PUT anchor"
        s = s.replace(old, new, 1)
        open(P2, "w", encoding="utf-8").write(s)
        print("dpt-observations PUT: customWeldType accepted")
    else:
        print("dpt-observations PUT: already has customWeldType")
else:
    print("NOTE: no PUT route file found — check update path")
