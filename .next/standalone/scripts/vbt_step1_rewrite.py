#!/usr/bin/env python3
"""Rewrite the VBT Step-1 renderer to the exact Vessel UT pattern:
Report Header card (client scope=standard + Plant Location dropdowns),
UT-labelled tank fields, UT primary-photo dropzone, UT drawing tile grid,
and the UT bottom nav bar (Save Draft + Proceed to Next)."""
import io

P = "src/components/views/vbt-report-form-view.tsx"
src = io.open(P, encoding="utf-8").read()

def must_replace(old, new, count=1):
    global src
    n = src.count(old)
    assert n == count, f"expected {count} occurrence(s), found {n}: {old[:90]!r}"
    src = src.replace(old, new)

# ── 1. parent helper: primary-photo upload (replace-pool) ──
must_replace(
    """  async function saveCaption(category: string, photoId: string, caption: string) {""",
    """  // Primary photo: one slot — the API replaces the previous image, and
  // the local pool is set to the single new record. Returns success so the
  // UT-style drop zone can show its error state.
  async function uploadPrimary(file: File, reportId: string): Promise<boolean> {
    try {
      const fd = new FormData();
      fd.append("file", file);
      fd.append("caption", "");
      fd.append("category", "PRIMARY");
      const token = typeof window !== "undefined" ? window.localStorage.getItem("ira_session_token") : null;
      const res = await fetch(`/api/vbt/${reportId}/photos`, {
        method: "POST",
        body: fd,
        credentials: "include",
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      if (!res.ok) {
        const body = await res.json().catch(() => ({}));
        throw new Error(body?.error ?? "Upload failed");
      }
      const photo = await res.json();
      setPhotos((ps) => ({
        ...ps,
        PRIMARY: [{ id: photo.id, fileName: photo.fileName, category: "PRIMARY", caption: photo.caption ?? "" }],
      }));
      toast.success(`Uploaded "${file.name}"`);
      return true;
    } catch (e) {
      toast.error(`Failed to upload "${file.name}": ${(e as Error).message}`);
      return false;
    }
  }

  async function handlePrimaryFile(file: File): Promise<boolean> {
    if (!editingVbtReportId) {
      pendingUploads.current.push({ category: "PRIMARY", file });
      toast.info("Files will be uploaded when the report is saved.");
      return true;
    }
    return uploadPrimary(file, editingVbtReportId);
  }

  async function saveCaption(category: string, photoId: string, caption: string) {""",
)

# ── 2. Report Header card — UT field layout + shadcn Selects ──
must_replace(
    """        <Card>
          <CardHeader>
            <CardTitle className="text-base">Report Details</CardTitle>
          </CardHeader>
          <CardContent className="grid grid-cols-1 gap-3 md:grid-cols-3">
            <div className="space-y-2">
              <Label>Client *</Label>
              <select
                className="flex h-9 w-full rounded-md border border-input bg-transparent px-3 py-1 text-sm shadow-sm focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring"
                value={clientId}
                onChange={(e) => { setClientId(e.target.value); setPlantId(""); }}
              >
                <option value="">Select client</option>
                {clients.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
              </select>
            </div>
            <div className="space-y-2">
              <Label>Plant / Site</Label>
              <select
                className="flex h-9 w-full rounded-md border border-input bg-transparent px-3 py-1 text-sm shadow-sm focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring"
                value={plantId}
                onChange={(e) => setPlantId(e.target.value)}
              >
                <option value="">Select plant</option>
                {plants.map((p) => <option key={p.id} value={p.id}>{p.name}{p.location ? ` · ${p.location}` : ""}</option>)}
              </select>
            </div>
            <div className="space-y-2">
              <Label>Location / Unit details *</Label>
              <Input value={location} onChange={(e) => setLocation(e.target.value)} placeholder="e.g. Visakhapatnam" className="text-sm" />
            </div>
            <div className="space-y-2">
              <Label>Report No. *</Label>
              <Input value={reportNumber} onChange={(e) => setReportNumber(e.target.value)} placeholder="e.g. ATL/VBT/CIL-VZG/MAY-2025/01" className="text-sm" />
            </div>
            <div className="space-y-2">
              <Label>Inspection Date</Label>
              <Input type="date" value={inspectionDate} onChange={(e) => setInspectionDate(e.target.value)} className="text-sm" />
            </div>
            <div className="space-y-2">
              <Label>Inspector Name</Label>
              <Input value={inspectorName} onChange={(e) => setInspectorName(e.target.value)} placeholder="e.g. Akhil" className="text-sm" />
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Tank Block (cover page + every report page header)</CardTitle>
          </CardHeader>
          <CardContent className="grid grid-cols-1 gap-3 md:grid-cols-3">
            <div className="space-y-2">
              <Label>Equipment / Tank Name</Label>
              <Input value={form.tankName} onChange={(e) => updateForm({ tankName: e.target.value })} placeholder="e.g. PHOSPHORIC ACID STORAGE TANK" className="text-sm" />
            </div>
            <div className="space-y-2">
              <Label>Tank No.</Label>
              <Input value={form.tankNo} onChange={(e) => updateForm({ tankNo: e.target.value })} placeholder="e.g. FB-1921 A" className="text-sm" />
            </div>
            <div className="space-y-2">
              <Label>Unit</Label>
              <Input value={form.unit} onChange={(e) => updateForm({ unit: e.target.value })} placeholder="e.g. VPT" className="text-sm" />
            </div>
          </CardContent>
        </Card>""",
    """        <Card>
          <CardHeader>
            <CardTitle className="text-base">Report Header</CardTitle>
          </CardHeader>
          <CardContent className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
            <div className="space-y-2">
              <Label>Report Number *</Label>
              <Input
                value={reportNumber}
                onChange={(e) => setReportNumber(e.target.value.toUpperCase())}
                placeholder="e.g. ATL/VBT/CIL-VZG/MAY-2025/01"
              />
            </div>
            <div className="space-y-2">
              <Label>Client *</Label>
              <Select value={clientId} onValueChange={onClientChange}>
                <SelectTrigger><SelectValue placeholder="Select client" /></SelectTrigger>
                <SelectContent>
                  {clients.map((c) => (
                    <SelectItem key={c.id} value={c.id}>{c.name}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-2">
              <Label>Plant Location *</Label>
              <Select
                value={plantId}
                onValueChange={onPlantChange}
                disabled={!clientId}
              >
                <SelectTrigger><SelectValue placeholder="Select plant" /></SelectTrigger>
                <SelectContent>
                  {plantsForClient.map((p) => (
                    <SelectItem key={p.id} value={p.id}>
                      {p.name} {p.location ? `· ${p.location}` : ""}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-2">
              <Label>Inspection Date</Label>
              <Input type="date" value={inspectionDate} onChange={(e) => setInspectionDate(e.target.value)} className="text-sm" />
            </div>
            <div className="space-y-2">
              <Label>Inspector Name</Label>
              <Input value={inspectorName} onChange={(e) => setInspectorName(e.target.value)} placeholder="e.g. Akhil" className="text-sm" />
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Equipment / Tank Details</CardTitle>
          </CardHeader>
          <CardContent className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
            <div className="space-y-2 sm:col-span-2">
              <Label>Equipment / Tank Description</Label>
              <Input value={form.tankName} onChange={(e) => updateForm({ tankName: e.target.value })} placeholder="e.g. PHOSPHORIC ACID STORAGE TANK" className="text-sm" />
            </div>
            <div className="space-y-2">
              <Label>Equipment Identification No.</Label>
              <Input value={form.tankNo} onChange={(e) => updateForm({ tankNo: e.target.value })} placeholder="e.g. FB-1921 A" className="text-sm" />
            </div>
            <div className="space-y-2">
              <Label>Unit Name</Label>
              <Input value={form.unit} onChange={(e) => updateForm({ unit: e.target.value })} placeholder="e.g. VPT" className="text-sm" />
            </div>
          </CardContent>
        </Card>""",
)

# ── 3. Primary photo card — UT dropzone uploader ──
must_replace(
    """        {/* ─── PRIMARY INSPECTION PHOTOGRAPH — the same Step-1 slot as the
                Vessel UT form: one replaceable photo printed on the front
                page (category PRIMARY). Its caption prints in the caption
                strip above the photograph. ─── */}
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Primary Inspection Photograph</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            <div className="flex items-center justify-between">
              <p className="text-xs text-muted-foreground">
                Printed on the report front page. One photo — uploading a new one replaces the previous.
              </p>
              <label className="cursor-pointer">
                <input type="file" accept="image/jpeg,image/png,image/webp,image/gif" className="hidden"
                  onChange={(e) => { void handleFiles("PRIMARY", e.target.files); e.target.value = ""; }} />
                <Button size="sm" asChild>
                  <span><Camera className="mr-2 h-4 w-4" />{(photos.PRIMARY ?? []).length > 0 ? "Replace Photo" : "Upload Photo"}</span>
                </Button>
              </label>
            </div>
            {(photos.PRIMARY ?? []).length > 0 ? (
              (photos.PRIMARY ?? []).map((p) => (
                <div key={p.id} className="space-y-2">
                  <div className="relative flex max-h-[420px] items-center justify-center overflow-hidden rounded border bg-zinc-50">
                    <AuthImage
                      src={`/api/vbt/${editingVbtReportId}/photos/${p.id}`}
                      alt={p.caption || "Primary inspection photograph"}
                      className="max-h-[420px] w-auto max-w-full object-contain"
                    />
                    <button
                      onClick={() => void removePhoto("PRIMARY", p.id)}
                      className="absolute top-2 right-2 rounded-full bg-red-600 p-1.5 text-white hover:bg-red-700"
                      title="Remove photo"
                    >
                      <X className="h-4 w-4" />
                    </button>
                  </div>
                  <Input
                    type="text"
                    className="h-8 text-sm"
                    value={p.caption}
                    onChange={(e) => {
                      const v = e.target.value;
                      setPhotos((ps) => ({
                        ...ps,
                        PRIMARY: (ps.PRIMARY ?? []).map((x) => x.id === p.id ? { ...x, caption: v } : x),
                      }));
                    }}
                    onBlur={() => void saveCaption("PRIMARY", p.id, p.caption)}
                    placeholder="Caption printed above the photograph (optional)"
                  />
                </div>
              ))
            ) : (
              <div className="rounded-md border border-dashed p-8 text-center text-sm text-muted-foreground">
                <Camera className="mx-auto mb-2 h-8 w-8 text-muted-foreground" />
                The primary inspection photograph will appear here after upload.
              </div>
            )}
          </CardContent>
        </Card>""",
    """        {/* ─── PRIMARY INSPECTION PHOTOGRAPH — the same Step-1 slot and
                upload UI as the Vessel UT form (drag-and-drop, Replace /
                Remove). One photo, printed on the front page. ─── */}
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Primary Inspection Photograph</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            <VbtPrimaryPhotoUploader
              reportId={editingVbtReportId ?? null}
              photo={(photos.PRIMARY ?? [])[0] ?? null}
              onUpload={handlePrimaryFile}
              onRemove={async () => {
                const p = (photos.PRIMARY ?? [])[0];
                if (p) await removePhoto("PRIMARY", p.id);
              }}
              onCaption={(v) => {
                setPhotos((ps) => ({
                  ...ps,
                  PRIMARY: (ps.PRIMARY ?? []).map((x) => ({ ...x, caption: v })),
                }));
              }}
              onCaptionBlur={() => {
                const p = (photos.PRIMARY ?? [])[0];
                if (p) void saveCaption("PRIMARY", p.id, p.caption);
              }}
              queuedNote={!editingVbtReportId}
            />
          </CardContent>
        </Card>""",
)

# ── 4. Drawing card — UT dashed "Add more" tile grid ──
must_replace(
    """          <CardContent className="space-y-3">
            <div className="flex items-center justify-between">
              <p className="text-xs text-muted-foreground">Upload the tank bottom plate drawing — printed full-width with its aspect ratio preserved.</p>
              <label className="cursor-pointer">
                <input type="file" accept="image/jpeg,image/png,image/webp,image/gif" className="hidden"
                  onChange={(e) => { void handleFiles("DRAWING", e.target.files); e.target.value = ""; }} />
                <Button size="sm" asChild>
                  <span><Upload className="mr-2 h-4 w-4" />{(photos.DRAWING ?? []).length > 0 ? "Add Drawing" : "Upload Drawing"}</span>
                </Button>
              </label>
            </div>
            {(photos.DRAWING ?? []).length > 0 ? (
              <div className="space-y-3">
                {(photos.DRAWING ?? []).map((p, idx) => (
                  <div key={p.id} className="relative inline-block w-full">
                    <div className="flex items-center justify-center max-h-[420px] overflow-hidden rounded border bg-zinc-50">
                      <AuthImage
                        src={`/api/vbt/${editingVbtReportId}/photos/${p.id}`}
                        alt={p.caption || `Drawing ${idx + 1}`}
                        className="max-h-[420px] w-auto max-w-full object-contain"
                      />
                    </div>
                    <button
                      onClick={() => void removePhoto("DRAWING", p.id)}
                      className="absolute top-2 right-2 rounded-full bg-red-600 p-1.5 text-white hover:bg-red-700"
                      title="Remove drawing"
                    >
                      <X className="h-4 w-4" />
                    </button>
                    <div className="mt-1.5 flex items-center gap-2">
                      <span className="shrink-0 text-xs font-semibold text-zinc-600">Drawing {idx + 1}</span>
                      <Input
                        type="text"
                        className="h-7 text-xs"
                        value={p.caption}
                        onChange={(e) => {
                          const v = e.target.value;
                          setPhotos((ps) => ({
                            ...ps,
                            DRAWING: (ps.DRAWING ?? []).map((x) => x.id === p.id ? { ...x, caption: v } : x),
                          }));
                        }}
                        onBlur={() => void saveCaption("DRAWING", p.id, p.caption)}
                        placeholder={`Drawing ${idx + 1} — caption (optional)`}
                      />
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div className="rounded-md border border-dashed p-8 text-center text-sm text-muted-foreground">
                <Upload className="mx-auto mb-2 h-8 w-8 text-muted-foreground" />
                The drawing will appear here after upload.
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    );
  }""",
    """          <CardContent className="space-y-3">
            {(photos.DRAWING ?? []).length > 0 ? (
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
                {(photos.DRAWING ?? []).map((p, idx) => (
                  <div key={p.id} className="space-y-1.5">
                    <div className="relative overflow-hidden rounded border bg-zinc-50">
                      <AuthImage
                        src={`/api/vbt/${editingVbtReportId}/photos/${p.id}`}
                        alt={p.caption || `Drawing ${idx + 1}`}
                        className="aspect-square w-full object-contain"
                      />
                      <button
                        onClick={() => void removePhoto("DRAWING", p.id)}
                        className="absolute top-2 right-2 rounded-full bg-red-600 p-1 text-white hover:bg-red-700"
                        title="Remove drawing"
                      >
                        <X className="h-3 w-3" />
                      </button>
                    </div>
                    <Input
                      type="text"
                      className="h-7 text-xs"
                      value={p.caption}
                      onChange={(e) => {
                        const v = e.target.value;
                        setPhotos((ps) => ({
                          ...ps,
                          DRAWING: (ps.DRAWING ?? []).map((x) => x.id === p.id ? { ...x, caption: v } : x),
                        }));
                      }}
                      onBlur={() => void saveCaption("DRAWING", p.id, p.caption)}
                      placeholder={`Drawing ${idx + 1} — caption`}
                    />
                  </div>
                ))}
                <label className="cursor-pointer">
                  <input type="file" accept="image/jpeg,image/png,image/webp,image/gif" multiple className="hidden"
                    onChange={(e) => { void handleFiles("DRAWING", e.target.files); e.target.value = ""; }} />
                  <div className="border-2 border-dashed border-zinc-300 rounded-md aspect-square flex flex-col items-center justify-center text-muted-foreground hover:border-amber-400 hover:text-amber-700 transition-colors">
                    <Plus className="h-6 w-6" />
                    <span className="text-xs mt-1">Add more</span>
                  </div>
                </label>
              </div>
            ) : (
              <label className="cursor-pointer block">
                <input type="file" accept="image/jpeg,image/png,image/webp,image/gif" multiple className="hidden"
                  onChange={(e) => { void handleFiles("DRAWING", e.target.files); e.target.value = ""; }} />
                <div className="border-2 border-dashed border-zinc-300 rounded-md p-8 text-center transition-colors hover:border-amber-400 hover:bg-zinc-50">
                  <Upload className="mx-auto h-10 w-10 text-muted-foreground mb-3" />
                  <p className="text-sm font-medium text-zinc-700">
                    Drag and drop the drawing here, or add multiple drawings
                  </p>
                  <p className="text-xs text-muted-foreground mt-1">
                    or <span className="text-amber-700 underline">click to select files</span>
                  </p>
                </div>
              </label>
            )}
          </CardContent>
        </Card>

        {/* Step 1 navigation (after header + photo + drawings) — the Vessel
            UT bar: Save Draft + Proceed to Next */}
        <div className="flex flex-wrap items-center gap-2">
          <Button variant="ghost" onClick={() => void saveHeader()} disabled={saving}>
            {saving ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <Save className="mr-2 h-4 w-4" />}
            Save Draft
          </Button>
          <Button onClick={() => void proceedToNext()} disabled={saving}>
            Proceed to Next <ArrowRight className="ml-2 h-4 w-4" />
          </Button>
          {error && <span className="text-sm text-red-600">{error}</span>}
        </div>
      </div>
    );
  }""",
)

io.open(P, "w", encoding="utf-8").write(src)
print("Step 1 rewritten OK")
