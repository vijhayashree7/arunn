#!/usr/bin/env python3
"""Batch D2 — preview (pipeline-report-detail-view.tsx), DPT sections only:
- purple/fuchsia DPT accents → the light-blue scheme that mirrors the PDF
  (light-blue header fills with dark text, navy headings, grey borders)
- DPT section headings render Title Case (uppercase class removed) so the
  preview matches the PDF body headings
- DPT photo gallery: no separate heading, 2-column chunks of six (matching
  the PDF page arrangement), caption-only display with "Figure N:" numbering,
  blank caption area when no caption was entered
"""
AP = []

def rep(s, old, new, n=1):
    global AP
    assert s.count(old) == n, f"anchor ({s.count(old)}x): {old[:90]!r}"
    s = s.replace(old, new, n)
    AP.append(old.strip().splitlines()[0][:64])
    return s

P = "src/components/views/pipeline-report-detail-view.tsx"
s = open(P, encoding="utf-8").read()

# ── 1. colour swaps (verified: purple/fuchsia exist ONLY in DPT gates) ──
swaps = [
    # section headings (h3) — navy text, light navy underline, Title Case
    ("text-purple-700 border-b border-purple-300", "text-[#1e3a5f] border-b border-[#1e3a5f]/30"),
    ("text-fuchsia-700 border-b border-fuchsia-300", "text-[#1e3a5f] border-b border-[#1e3a5f]/30"),
    # table header rows — light blue fill with dark text (as in the PDF)
    ("bg-purple-800 text-white", "bg-[#f1f4f9] text-[#1f2937]"),
    ("bg-fuchsia-800 text-white", "bg-[#f1f4f9] text-[#1f2937]"),
    # header cell borders — grey as in the PDF tables
    ("border-purple-900", "border-[#9ca3af]"),
    ("border-fuchsia-900", "border-[#9ca3af]"),
    # label cells — sampled light blue fill
    ("bg-purple-50", "bg-[#f1f4f9]"),
    ("bg-fuchsia-50", "bg-[#f1f4f9]"),
    # group separator rows (vessel/tank params)
    ("bg-purple-100", "bg-[#e6eef7]"),
    ("bg-fuchsia-100", "bg-[#e6eef7]"),
    ("text-purple-800", "text-[#1e3a5f]"),
    ("text-fuchsia-800", "text-[#1e3a5f]"),
    # equipment badges
    ("border-purple-400 text-purple-700", "border-[#1e3a5f]/40 text-[#1e3a5f]"),
    ("border-fuchsia-400 text-fuchsia-700", "border-[#1e3a5f]/40 text-[#1e3a5f]"),
]
for old, new in swaps:
    c = s.count(old)
    assert c > 0, f"no occurrences: {old}"
    s = s.replace(old, new)
    AP.append(f"{old} ×{c}")

# ── 2. Title Case: drop `uppercase` from the DPT h3 headings ──────────
c = s.count("text-xs font-bold uppercase text-[#1e3a5f]")
assert c >= 4, c
s = s.replace("text-xs font-bold uppercase text-[#1e3a5f]",
              "text-xs font-bold text-[#1e3a5f]")
AP.append(f"DPT h3 uppercase removed ×{c}")

# ── 3. DPT photo gallery: no heading, 2-col chunks of 6, caption-only ──
s = rep(s,
"""        {report.reportPhotos && report.reportPhotos.filter(p => p.category !== "PRIMARY").length > 0 && (() => {
          const galleryPhotos = report.reportPhotos.filter(p => p.category !== "PRIMARY");
          return (
            <div className="mt-6">
              <h3 className="mb-2 text-xs font-bold uppercase text-zinc-700 border-b border-zinc-300 pb-1">
                {report.reportType === "VESSEL_UTM"
                  ? "Photographs – During UT Thickness Measurement"
                  : "Inspection Photos"} ({galleryPhotos.length})
              </h3>
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
                {galleryPhotos.map((photo) => {
                  const rawUrl = `/api/pipeline-inspections/${report.id}/photos/${photo.id}/raw`;
                  return (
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
                    </div>
                  );
                })}""",
"""        {report.reportPhotos && report.reportPhotos.filter(p => p.category !== "PRIMARY").length > 0 && (() => {
          const galleryPhotos = report.reportPhotos.filter(p => p.category !== "PRIMARY");
          // DPT reports mirror the downloaded PDF gallery exactly: no
          // "Inspection Photographs" heading, a fixed 2-column × 3-row
          // arrangement (six photographs per group, additional groups flow
          // below — one per PDF page), and caption-only cells numbered
          // "Figure N:" (blank area when no caption was entered).
          const isDptGallery = ["PIPELINE_DPT", "VESSEL_DPT", "TANK_DPT"].includes(report.reportType);
          const chunks = isDptGallery
            ? Array.from({ length: Math.ceil(galleryPhotos.length / 6) }, (_, i) => galleryPhotos.slice(i * 6, i * 6 + 6))
            : [galleryPhotos];
          const captionFor = (photo: { caption?: string | null }, figureNo?: number) => {
            const cap = (photo.caption ?? "").trim();
            if (cap) return figureNo ? `Figure ${figureNo}: ${cap}` : cap;
            return isDptGallery ? "" : (photo.caption || "(no caption)");
          };
          return (
            <div className="mt-6">
              {!isDptGallery && (
                <h3 className="mb-2 text-xs font-bold text-zinc-700 border-b border-zinc-300 pb-1">
                  {report.reportType === "VESSEL_UTM"
                    ? "Photographs – During UT Thickness Measurement"
                    : "Inspection Photos"} ({galleryPhotos.length})
                </h3>
              )}
              {chunks.map((chunk, ci) => (
              <div key={ci} className={isDptGallery ? "grid grid-cols-2 gap-3" : "grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4"}>
                {chunk.map((photo, gi) => {
                  const rawUrl = `/api/pipeline-inspections/${report.id}/photos/${photo.id}/raw`;
                  const figureNo = isDptGallery ? ci * 6 + gi + 1 : undefined;
                  return (
                    <div key={photo.id} className="border border-zinc-300 rounded overflow-hidden">
                      {/* Caption ABOVE the image — same text and position as the PDF */}
                      <div className="px-1.5 pt-1.5" style={{ minHeight: "18px" }}>
                        <div className="text-[10px] font-medium truncate" title={photo.caption ?? ""}>
                          {captionFor(photo, figureNo)}
                        </div>
                      </div>
                      <div
                        className="relative mt-1 bg-zinc-50 cursor-zoom-in flex items-center justify-center"
                        style={{ minHeight: "100px", ...(isDptGallery ? { height: "150px" } : {}) }}
                        onClick={() => setLightbox({
                          url: rawUrl,
                          caption: captionFor(photo),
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
                    </div>
                  );
                })}
              </div>
              ))}""")

open(P, "w", encoding="utf-8").write(s)
print("detail-view DPT edits:", len(AP))
for a in AP:
    print("  ✓", a)
