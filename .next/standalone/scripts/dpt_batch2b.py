#!/usr/bin/env python3
"""Batch 2b (v2) — form + detail view edits with verified anchors."""
AP = []

def rep(s, old, new, n=1):
    global AP
    assert s.count(old) == n, f"anchor ({s.count(old)}x): {old[:80]!r}"
    s = s.replace(old, new, n)
    AP.append(old.strip().splitlines()[0][:60])
    return s

# ══════════════════════════════════════════════════════════════════
# FORM VIEW
# ══════════════════════════════════════════════════════════════════
P = "src/components/views/pipeline-report-form-view.tsx"
s = open(P, encoding="utf-8").read()

s = rep(s,
"""interface DptObservationRow {
  id?: string;
  serialNo: number;
  sortOrder: number;
  description: string;
  weldType: string;
  weldDimension: string;""",
"""interface DptObservationRow {
  id?: string;
  serialNo: number;
  sortOrder: number;
  description: string;
  weldType: string;
  /** Free-text weld type shown/edited when weldType === "Other". */
  customWeldType: string;
  weldDimension: string;""")

s = rep(s,
"""const WELD_TYPE_OPTIONS = ["Butt Weld", "Fillet Weld"];""",
"""// Options for the DPT results tables (PIPELINE_DPT / VESSEL_DPT /
// TANK_DPT). "Other" reveals a free-text input (row.customWeldType) whose
// value is displayed in the table, the report preview and the downloaded
// PDF instead of the literal "Other". WELD_TYPE_OPTIONS above stays for the
// non-DPT (MPT) tables, which are out of scope for this change.
const DPT_WELD_TYPE_OPTIONS = ["Butt Weld", "Fillet Weld", "Other"];""")

s = rep(s,
"""interface TankDetailRow {
  partDetails: string;
  idNo: string;
  weldType: string;
  weldDimension: string;""",
"""interface TankDetailRow {
  partDetails: string;
  idNo: string;
  weldType: string;
  /** Free-text weld type shown/edited when weldType === "Other". */
  customWeldType: string;
  weldDimension: string;""")

s = rep(s,
"""const EMPTY_TANK_DETAIL_ROW: TankDetailRow = {
  partDetails: "",
  idNo: "",
  weldType: "",
  weldDimension: "",""",
"""const EMPTY_TANK_DETAIL_ROW: TankDetailRow = {
  partDetails: "",
  idNo: "",
  weldType: "",
  customWeldType: "",
  weldDimension: "",""")

s = rep(s,
"""      return parsed.map((r: Record<string, unknown>) => ({
        partDetails: String(r.partDetails ?? ""),
        idNo: String(r.idNo ?? ""),
        weldType: String(r.weldType ?? ""),
        weldDimension: String(r.weldDimension ?? ""),""",
"""      return parsed.map((r: Record<string, unknown>) => ({
        partDetails: String(r.partDetails ?? ""),
        idNo: String(r.idNo ?? ""),
        weldType: String(r.weldType ?? ""),
        customWeldType: String(r.customWeldType ?? ""),
        weldDimension: String(r.weldDimension ?? ""),""")

s = rep(s,
"""          description: "",
          weldType: "",
          weldDimension: "",
          indicationType: "",
          indicationSize: "",
          result: "Accept",""",
"""          description: "",
          weldType: "",
          customWeldType: "",
          weldDimension: "",
          indicationType: "",
          indicationSize: "",
          result: "Accept",""")

s = rep(s,
"""            description: o.description ?? "",
            weldType: o.weldType ?? "",
            weldDimension: o.weldDimension ?? "",
            indicationType: o.indicationType ?? "",
            indicationSize: o.indicationSize ?? "",
            result: o.result === "Reject" ? "Reject" : "Accept",""",
"""            description: o.description ?? "",
            weldType: o.weldType ?? "",
            customWeldType: o.customWeldType ?? "",
            weldDimension: o.weldDimension ?? "",
            indicationType: o.indicationType ?? "",
            indicationSize: o.indicationSize ?? "",
            result: o.result === "Reject" ? "Reject" : "Accept",""")

# PIPING DPT: select + custom input + mm-suffix dimension (unique via WELD_TYPE_OPTIONS)
s = rep(s,
"""                      <Select
                        value={row.weldType || ""}
                        onValueChange={(v) => updateDptObservation(idx, { weldType: v })}
                      >
                        <SelectTrigger className="h-8 text-xs"><SelectValue placeholder="Select" /></SelectTrigger>
                        <SelectContent>
                          {WELD_TYPE_OPTIONS.map((w) => (
                            <SelectItem key={w} value={w}>{w}</SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                    </td>
                    <td className="border border-zinc-300 p-1">
                      <Input
                        className="h-8 text-xs"
                        value={row.weldDimension}
                        onChange={(e) => updateDptObservation(idx, { weldDimension: e.target.value })}
                        placeholder="e.g. 150 mm dia"
                      />
                    </td>""",
"""                      <Select
                        value={row.weldType || ""}
                        onValueChange={(v) => updateDptObservation(idx, { weldType: v, ...(v !== "Other" ? { customWeldType: "" } : {}) })}
                      >
                        <SelectTrigger className="h-8 text-xs"><SelectValue placeholder="Select" /></SelectTrigger>
                        <SelectContent>
                          {DPT_WELD_TYPE_OPTIONS.map((w) => (
                            <SelectItem key={w} value={w}>{w}</SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                      {row.weldType === "Other" && (
                        <Input
                          className="mt-1 h-7 text-xs"
                          value={row.customWeldType}
                          onChange={(e) => updateDptObservation(idx, { customWeldType: e.target.value })}
                          placeholder="Specify weld type"
                        />
                      )}
                    </td>
                    <td className="border border-zinc-300 p-1">
                      <UnitSuffixInput
                        unit="mm"
                        inputClassName="h-8 text-xs text-center"
                        value={row.weldDimension}
                        onChange={(v) => updateDptObservation(idx, { weldDimension: v })}
                        placeholder="e.g. 150"
                      />
                    </td>""")

# VESSEL DPT: custom input (unique via VESSEL_WELD_TYPE_OPTIONS)
s = rep(s,
"""                      <Select
                        value={row.weldType || ""}
                        onValueChange={(v) => updateDptObservation(idx, { weldType: v })}
                      >
                        <SelectTrigger className="h-8 text-xs"><SelectValue placeholder="Select" /></SelectTrigger>
                        <SelectContent>
                          {VESSEL_WELD_TYPE_OPTIONS.map((w) => (
                            <SelectItem key={w} value={w}>{w}</SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                    </td>""",
"""                      <Select
                        value={row.weldType || ""}
                        onValueChange={(v) => updateDptObservation(idx, { weldType: v, ...(v !== "Other" ? { customWeldType: "" } : {}) })}
                      >
                        <SelectTrigger className="h-8 text-xs"><SelectValue placeholder="Select" /></SelectTrigger>
                        <SelectContent>
                          {VESSEL_WELD_TYPE_OPTIONS.map((w) => (
                            <SelectItem key={w} value={w}>{w}</SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                      {row.weldType === "Other" && (
                        <Input
                          className="mt-1 h-7 text-xs"
                          value={row.customWeldType}
                          onChange={(e) => updateDptObservation(idx, { customWeldType: e.target.value })}
                          placeholder="Specify weld type"
                        />
                      )}
                    </td>""")

# TANK DPT: custom input (unique via updateTdptRow + TANK_WELD_TYPE_OPTIONS)
s = rep(s,
"""                      <Select
                        value={row.weldType || ""}
                        onValueChange={(v) => updateTdptRow(idx, { weldType: v })}
                      >
                        <SelectTrigger className="h-8 text-xs"><SelectValue placeholder="Select" /></SelectTrigger>
                        <SelectContent>
                          {TANK_WELD_TYPE_OPTIONS.map((w) => (
                            <SelectItem key={w} value={w}>{w}</SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                    </td>""",
"""                      <Select
                        value={row.weldType || ""}
                        onValueChange={(v) => updateTdptRow(idx, { weldType: v, ...(v !== "Other" ? { customWeldType: "" } : {}) })}
                      >
                        <SelectTrigger className="h-8 text-xs"><SelectValue placeholder="Select" /></SelectTrigger>
                        <SelectContent>
                          {TANK_WELD_TYPE_OPTIONS.map((w) => (
                            <SelectItem key={w} value={w}>{w}</SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                      {row.weldType === "Other" && (
                        <Input
                          className="mt-1 h-7 text-xs"
                          value={row.customWeldType}
                          onChange={(e) => updateTdptRow(idx, { customWeldType: e.target.value })}
                          placeholder="Specify weld type"
                        />
                      )}
                    </td>""")

open(P, "w", encoding="utf-8").write(s)
print("form-view edits:", len(AP))
for a in AP:
    print("  ✓", a)

# ══════════════════════════════════════════════════════════════════
# DETAIL VIEW
# ══════════════════════════════════════════════════════════════════
AP2: list = []

def rep2(s, old, new, n=1):
    global AP2
    assert s.count(old) == n, f"anchor ({s.count(old)}x): {old[:80]!r}"
    s = s.replace(old, new, n)
    AP2.append(old.strip().splitlines()[0][:60])
    return s

P = "src/components/views/pipeline-report-detail-view.tsx"
s = open(P, encoding="utf-8").read()

# 1. displayWeldType import
s = rep2(s,
"""import { formatWithUnit } from "@/lib/dpt-units";""",
"""import { displayWeldType, formatWithUnit } from "@/lib/dpt-units";""")

# 2. header preview: equipment heading between company name and title
s = rep2(s,
"""            <div
              className="font-bold text-black"
              style={{ fontSize: `${REPORT_TITLE_FONT_PT}pt`, lineHeight: 1.2 }}
            >
              {reportTitleFor(report.reportType)}
            </div>""",
"""            {equipmentHeadingFor(report.reportType) && (
              <div
                className="font-bold"
                style={{ fontSize: "12pt", color: "#1F3A5F", lineHeight: 1.2 }}
              >
                {equipmentHeadingFor(report.reportType)}
              </div>
            )}
            <div
              className="font-bold text-black"
              style={{ fontSize: `${REPORT_TITLE_FONT_PT}pt`, lineHeight: 1.2 }}
            >
              {reportTitleFor(report.reportType)}
            </div>""")

# 3. Tank DPT preview: custom weld type (unique via partDetails neighbour)
s = rep2(s,
"""                            <td className="border border-zinc-300 px-2 py-1">{row.partDetails || "—"}</td>
                            <td className="border border-zinc-300 px-2 py-1 text-center">{row.weldType || "—"}</td>""",
"""                            <td className="border border-zinc-300 px-2 py-1">{row.partDetails || "—"}</td>
                            <td className="border border-zinc-300 px-2 py-1 text-center">{displayWeldType(row.weldType, row.customWeldType) || "—"}</td>""")

# 4. Vessel DPT preview (24-space indent): custom weld type
s = rep2(s,
"""                        <td className="border border-zinc-300 px-2 py-1">{obs.description ?? "—"}</td>
                        <td className="border border-zinc-300 px-2 py-1 text-center">{obs.weldType ?? "—"}</td>
                        <td className="border border-zinc-300 px-2 py-1">{obs.weldDimension ?? "—"}</td>""",
"""                        <td className="border border-zinc-300 px-2 py-1">{obs.description ?? "—"}</td>
                        <td className="border border-zinc-300 px-2 py-1 text-center">{displayWeldType(obs.weldType, obs.customWeldType) ?? "—"}</td>
                        <td className="border border-zinc-300 px-2 py-1">{obs.weldDimension ?? "—"}</td>""")

# 5. Piping DPT preview (22-space indent): custom weld type + mm unit
s = rep2(s,
"""                      <td className="border border-zinc-300 px-2 py-1">{obs.description ?? "—"}</td>
                      <td className="border border-zinc-300 px-2 py-1 text-center">{obs.weldType ?? "—"}</td>
                      <td className="border border-zinc-300 px-2 py-1">{obs.weldDimension ?? "—"}</td>""",
"""                      <td className="border border-zinc-300 px-2 py-1">{obs.description ?? "—"}</td>
                      <td className="border border-zinc-300 px-2 py-1 text-center">{displayWeldType(obs.weldType, obs.customWeldType) ?? "—"}</td>
                      <td className="border border-zinc-300 px-2 py-1">{formatWithUnit(obs.weldDimension, "mm") || "—"}</td>""")

# 6. Photo preview: caption ABOVE the image (mirrors the PDF gallery)
s = rep2(s,
"""                  return (
                    <div key={photo.id} className="border border-zinc-300 rounded overflow-hidden">
                      <div
                        className="relative bg-zinc-50 cursor-zoom-in flex items-center justify-center"
                        style={{ minHeight: "100px" }}
                        onClick={() => setLightbox({
                          url: rawUrl,
                          caption: photo.caption || photo.fileName,
                        })}
                      >
                        <AuthImage
                          src={rawUrl}
                          alt={photo.caption || photo.fileName}
                          className="w-full h-auto max-h-[140px] object-contain"
                        />
                      </div>
                      <div className="p-1.5">
                        <div className="text-[10px] font-medium truncate" title={photo.caption ?? ""}>
                          {photo.caption || "(no caption)"}
                        </div>
                        <div className="flex items-center justify-between text-[8px] text-zinc-400 mt-0.5">
                          <span className="truncate" title={photo.fileName}>{photo.fileName}</span>
                          <span>{Math.round(photo.fileSize / 1024)}KB</span>
                        </div>
                      </div>
                    </div>""",
"""                  return (
                    <div key={photo.id} className="border border-zinc-300 rounded overflow-hidden">
                      {/* Caption ABOVE the image — same order as the PDF */}
                      <div className="px-1.5 pt-1.5">
                        <div className="text-[10px] font-medium truncate" title={photo.caption ?? ""}>
                          {photo.caption || "(no caption)"}
                        </div>
                      </div>
                      <div
                        className="relative mt-1 bg-zinc-50 cursor-zoom-in flex items-center justify-center"
                        style={{ minHeight: "100px" }}
                        onClick={() => setLightbox({
                          url: rawUrl,
                          caption: photo.caption || photo.fileName,
                        })}
                      >
                        <AuthImage
                          src={rawUrl}
                          alt={photo.caption || photo.fileName}
                          className="w-full h-auto max-h-[140px] object-contain"
                        />
                      </div>
                      <div className="p-1.5">
                        <div className="flex items-center justify-between text-[8px] text-zinc-400 mt-0.5">
                          <span className="truncate" title={photo.fileName}>{photo.fileName}</span>
                          <span>{Math.round(photo.fileSize / 1024)}KB</span>
                        </div>
                      </div>
                    </div>""")

open(P, "w", encoding="utf-8").write(s)
print("detail-view edits:", len(AP2))
for a in AP2:
    print("  ✓", a)
