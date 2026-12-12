#!/usr/bin/env python3
"""Insert the VbtPrimaryPhotoUploader component (UT-style dropzone) before
VbtReportFormView in vbt-report-form-view.tsx."""
import io

P = "src/components/views/vbt-report-form-view.tsx"
COMPONENT = '''// ─── Primary Inspection Photograph uploader — the same UI as the Vessel
// UT form's primary-photo block: drag-and-drop drop zone (click to select),
// uploading/error states, then a preview card with Replace Photo / Remove
// Photo and the caption field. Posts to the VBT photos endpoint with the
// PRIMARY category (single slot — the API replaces the previous photo).
function VbtPrimaryPhotoUploader({
  reportId,
  photo,
  onUpload,
  onRemove,
  onCaption,
  onCaptionBlur,
  queuedNote,
}: {
  reportId: string | null;
  photo: VbtPhotoRow | null;
  onUpload: (file: File) => Promise<boolean>;
  onRemove: () => Promise<void>;
  onCaption: (caption: string) => void;
  onCaptionBlur: () => void;
  queuedNote: boolean;
}) {
  const ACCEPTED_TYPES = "image/png,image/jpeg,image/webp,image/gif";
  const ACCEPTED_EXTS = [".png", ".jpg", ".jpeg", ".webp", ".gif"];
  const [dragOver, setDragOver] = useState(false);
  const [uploadStatus, setUploadStatus] = useState<"idle" | "uploading" | "error">("idle");
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [previewKey, setPreviewKey] = useState(0);

  async function handleFile(file: File) {
    if (!file.type.startsWith("image/")) {
      setUploadError(`"${file.name}" is not an image file. Allowed: PNG, JPG, JPEG, WebP, GIF.`);
      setUploadStatus("error");
      return;
    }
    if (!ACCEPTED_EXTS.some((ext) => file.name.toLowerCase().endsWith(ext))) {
      setUploadError(`"${file.name}" has an unsupported extension. Allowed: ${ACCEPTED_EXTS.join(", ")}.`);
      setUploadStatus("error");
      return;
    }
    if (file.size > 10 * 1024 * 1024) {
      setUploadError(`"${file.name}" is larger than 10 MB.`);
      setUploadStatus("error");
      return;
    }
    setUploadStatus("uploading");
    setUploadError(null);
    const ok = await onUpload(file);
    if (ok) {
      setUploadStatus("idle");
      setPreviewKey((k) => k + 1);
    } else {
      setUploadError("The upload failed — click the drop zone to try again.");
      setUploadStatus("error");
    }
  }

  if (photo) {
    // ─── Photo uploaded: preview card + Replace / Remove (UT STATE C) ───
    return (
      <div className="space-y-3">
        <div className="flex flex-wrap items-start gap-4">
          <div
            className="border rounded-md overflow-hidden bg-zinc-50"
            style={{ maxWidth: "360px", minWidth: "240px" }}
          >
            <AuthImage
              key={previewKey}
              src={`/api/vbt/${reportId}/photos/${photo.id}`}
              alt="Primary inspection photo"
              className="w-full h-auto max-h-[260px] object-contain"
            />
          </div>
          <div className="flex flex-col gap-3 flex-1 min-w-0">
            <div className="flex items-start gap-2 text-emerald-700">
              <CheckCircle2 className="h-4 w-4 shrink-0 mt-0.5" />
              <div className="text-xs">
                <p className="font-semibold">Photo uploaded successfully</p>
              </div>
            </div>
            <div className="flex flex-wrap gap-2">
              <label className="cursor-pointer">
                <input
                  type="file"
                  accept={ACCEPTED_TYPES}
                  className="hidden"
                  onChange={(e) => {
                    const f = e.target.files?.[0];
                    e.target.value = "";
                    if (f) void handleFile(f);
                  }}
                  disabled={uploadStatus === "uploading"}
                />
                <Button size="sm" variant="outline" asChild disabled={uploadStatus === "uploading"}>
                  <span>
                    {uploadStatus === "uploading" ? (
                      <>
                        <Loader2 className="mr-2 h-4 w-4 animate-spin" /> Uploading…
                      </>
                    ) : (
                      <>
                        <RefreshCw className="mr-2 h-4 w-4" /> Replace Photo
                      </>
                    )}
                  </span>
                </Button>
              </label>
              <Button
                size="sm"
                variant="outline"
                className="text-red-600 hover:text-red-700"
                onClick={() => void onRemove()}
                disabled={uploadStatus === "uploading"}
              >
                <Trash2 className="mr-2 h-4 w-4" /> Remove Photo
              </Button>
            </div>
            <Input
              type="text"
              className="h-8 text-sm"
              value={photo.caption}
              onChange={(e) => onCaption(e.target.value)}
              onBlur={onCaptionBlur}
              placeholder="Caption printed above the photograph (optional)"
            />
            {uploadStatus === "error" && uploadError && (
              <div className="rounded-md border border-red-200 bg-red-50 p-2 text-xs text-red-700 flex items-start gap-2">
                <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" />
                <div className="flex-1">
                  <p className="font-semibold">Upload failed</p>
                  <p className="mt-0.5">{uploadError}</p>
                </div>
                <button
                  onClick={() => { setUploadStatus("idle"); setUploadError(null); }}
                  className="text-red-500 hover:text-red-700 shrink-0"
                  title="Dismiss"
                >
                  <X className="h-3 w-3" />
                </button>
              </div>
            )}
          </div>
        </div>
      </div>
    );
  }

  // ─── No photo yet: drag-and-drop zone (UT STATE B) ───
  return (
    <div className="space-y-3">
      <label className="cursor-pointer block">
        <input
          type="file"
          accept={ACCEPTED_TYPES}
          className="hidden"
          onChange={(e) => {
            const f = e.target.files?.[0];
            e.target.value = "";
            if (f) void handleFile(f);
          }}
          disabled={uploadStatus === "uploading"}
        />
        <div
          className={`border-2 border-dashed rounded-md p-8 text-center transition-colors ${
            dragOver
              ? "border-amber-500 bg-amber-50"
              : uploadStatus === "error"
                ? "border-red-300 bg-red-50"
                : "border-zinc-300 hover:border-amber-400 hover:bg-zinc-50"
          } ${uploadStatus === "uploading" ? "opacity-60 pointer-events-none" : ""}`}
          onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
          onDragLeave={() => setDragOver(false)}
          onDrop={(e) => {
            e.preventDefault();
            setDragOver(false);
            const f = e.dataTransfer.files?.[0];
            if (f) void handleFile(f);
          }}
        >
          {uploadStatus === "uploading" ? (
            <>
              <Loader2 className="mx-auto h-10 w-10 text-amber-600 mb-3 animate-spin" />
              <p className="text-sm font-medium text-zinc-700">Uploading photo…</p>
              <p className="text-xs text-muted-foreground mt-1">Please wait a moment</p>
            </>
          ) : uploadStatus === "error" ? (
            <>
              <AlertCircle className="mx-auto h-10 w-10 text-red-500 mb-3" />
              <p className="text-sm font-medium text-red-700">Upload failed</p>
              <p className="text-xs text-red-600 mt-1 max-w-sm mx-auto">{uploadError}</p>
              <p className="text-xs text-muted-foreground mt-3">Click here to try again</p>
            </>
          ) : (
            <>
              <Upload className="mx-auto h-10 w-10 text-muted-foreground mb-3" />
              <p className="text-sm font-medium text-zinc-700">
                Drag and drop the primary photo here
              </p>
              <p className="text-xs text-muted-foreground mt-1">
                or <span className="text-amber-700 underline">click to select a file</span>
              </p>
              <div className="mt-4 flex items-center justify-center gap-2 text-[10px] text-muted-foreground">
                <Badge variant="outline" className="text-[10px] font-normal">PNG</Badge>
                <Badge variant="outline" className="text-[10px] font-normal">JPG</Badge>
                <Badge variant="outline" className="text-[10px] font-normal">JPEG</Badge>
                <Badge variant="outline" className="text-[10px] font-normal">WebP</Badge>
                <Badge variant="outline" className="text-[10px] font-normal">GIF</Badge>
                <span className="text-muted-foreground">·</span>
                <span>Max 10 MB</span>
              </div>
              {queuedNote && (
                <p className="mt-3 text-xs text-amber-700">
                  The photo will be uploaded automatically when the report is saved.
                </p>
              )}
            </>
          )}
        </div>
      </label>
      {uploadStatus === "error" && uploadError && (
        <div className="rounded-md border border-red-200 bg-red-50 p-2 text-xs text-red-700 flex items-start gap-2">
          <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" />
          <div className="flex-1">
            <p className="font-semibold">Could not upload the photo</p>
            <p className="mt-0.5">{uploadError}</p>
            <p className="mt-1 text-muted-foreground">
              Fix the issue above and click the drop zone to try again.
            </p>
          </div>
          <button
            onClick={() => { setUploadStatus("idle"); setUploadError(null); }}
            className="text-red-500 hover:text-red-700 shrink-0"
            title="Dismiss"
          >
            <X className="h-3 w-3" />
          </button>
        </div>
      )}
    </div>
  );
}

'''

src = io.open(P, encoding="utf-8").read()
marker = "export function VbtReportFormView() {"
assert src.count(marker) == 1, f"marker count = {src.count(marker)}"
assert "VbtPrimaryPhotoUploader" not in src, "uploader already present"
src = src.replace(marker, COMPONENT + marker, 1)
io.open(P, "w", encoding="utf-8").write(src)
print("inserted VbtPrimaryPhotoUploader OK")
