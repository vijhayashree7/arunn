#!/usr/bin/env python3
"""Round 12 — Metro form UI: fixed-unit suffix (P/V/T UnitSuffixInput design)
and multi-image upload for the inspection photographs section."""
P = "src/components/views/metro-report-form-ui.tsx"
s = open(P).read()


def rep(old, new, count=1):
    global s
    n = s.count(old)
    assert n == count, f"expected {count}, found {n}: {old[:90]!r}"
    s = s.replace(old, new)


# ── 1. FieldInput unit: non-editable suffix INSIDE the field (P/V/T design) ──
# Shown only while the value is empty or a bare number, so a legacy value
# that already carries its unit ("10 MIN") can never be doubled.
rep('''  const input = (
    <Input
      type={type}
      inputMode={numericOnly ? "decimal" : undefined}
      value={value}
      placeholder={placeholder}
      onChange={(e) => onChange?.(numericOnly ? sanitizeNumericInput(e.target.value) : e.target.value)}
      readOnly={readOnly}
      className={`h-8 text-sm ${readOnly ? "cursor-not-allowed bg-zinc-50 text-zinc-600" : ""}`}
    />
  );
  return (
    <div className={`space-y-1 ${className ?? ""}`}>
      <Label className="text-xs font-semibold text-zinc-700">{label}</Label>
      {unit ? (
        <div className="flex items-center gap-2">
          <div className="min-w-0 flex-1">{input}</div>
          <span className="shrink-0 text-xs font-semibold text-zinc-500">{unit}</span>
        </div>
      ) : (
        input
      )}
    </div>
  );
}''',
    '''  // Unit suffix (mm / min / …) drawn inside the field, exactly like the
  // Piping/Vessel/Tank UnitSuffixInput: the user types only the number and
  // the suffix is non-editable. It hides when the value already carries
  // text of its own (e.g. a legacy "10 MIN"), so a unit can never double.
  const bare = /^\\d+(\\.\\d+)?$/.test(value.trim());
  const showUnit = !!unit && (value.trim() === "" || bare);
  const padClass = showUnit ? ((unit ?? "").length > 3 ? "pr-14" : "pr-10") : "";
  return (
    <div className={`space-y-1 ${className ?? ""}`}>
      <Label className="text-xs font-semibold text-zinc-700">{label}</Label>
      <div className="relative">
        <Input
          type={type}
          inputMode={numericOnly ? "decimal" : undefined}
          value={value}
          placeholder={placeholder}
          onChange={(e) => onChange?.(numericOnly ? sanitizeNumericInput(e.target.value) : e.target.value)}
          readOnly={readOnly}
          className={`h-8 text-sm ${padClass} ${readOnly ? "cursor-not-allowed bg-zinc-50 text-zinc-600" : ""}`}
        />
        {showUnit && unit ? (
          <span className="pointer-events-none absolute right-2 top-1/2 -translate-y-1/2 text-[10px] font-medium text-muted-foreground">
            {unit}
          </span>
        ) : null}
      </div>
    </div>
  );
}''')

# ── 2. usePhotoUpload: batch upload (sequential, ordered, resumable) ──
rep('''function usePhotoUpload(reportId: string, category: "INSPECTION" | "CERTIFICATE", onDone: () => void) {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [canRetry, setCanRetry] = useState(false);
  const lastAttempt = useRef<{ file: File; caption?: string } | null>(null);

  async function upload(file: File, caption?: string) {
    if (busy) return; // duplicate-click guard — one upload at a time
    setBusy(true);
    setError("");
    setCanRetry(false);
    lastAttempt.current = { file, caption };
    try {
      const form = new FormData();
      form.append("file", file);
      if (caption) form.append("caption", caption);
      form.append("category", category);
      await apiFetch(`/api/metro-inspections/${reportId}/photos`, {
        method: "POST",
        body: form,
      });
      lastAttempt.current = null;
      onDone();
    } catch (e) {
      // apiFetch throws a FetchError-shaped object (not an Error instance)
      // carrying the server's real message — show that instead of a
      // generic "Upload failed".
      const raw = e && typeof e === "object" && "message" in e ? String((e as { message: unknown }).message).trim() : "";
      setError(raw || "Upload failed — please try again");
      setCanRetry(true);
    } finally {
      setBusy(false);
    }
  }

  function retry() {
    const attempt = lastAttempt.current;
    if (attempt && !busy) void upload(attempt.file, attempt.caption);
  }

  return { inputRef, busy, error, canRetry, retry, upload, setError };
}''',
    '''function usePhotoUpload(reportId: string, category: "INSPECTION" | "CERTIFICATE", onDone: () => void) {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [canRetry, setCanRetry] = useState(false);
  const [progress, setProgress] = useState<{ done: number; total: number } | null>(null);
  const lastAttempt = useRef<{ file: File; caption?: string } | null>(null);
  // Remaining files when a batch upload failed midway — Retry resumes with
  // them (failed file first, rest in the original order).
  const queueRef = useRef<{ files: File[]; caption?: string } | null>(null);

  async function post(file: File, caption?: string) {
    const form = new FormData();
    form.append("file", file);
    if (caption) form.append("caption", caption);
    form.append("category", category);
    await apiFetch(`/api/metro-inspections/${reportId}/photos`, {
      method: "POST",
      body: form,
    });
  }

  /**
   * Upload one or more images, one after another in selection order.
   * Existing photos are never touched; the caller's refresh runs once after
   * the batch (so newly added images appear together, in order). If a file
   * fails, the batch stops, the error names the failed file and how many
   * succeeded, and Retry resumes with the failed file + the rest.
   */
  async function uploadMany(files: File[], caption?: string) {
    if (busy || files.length === 0) return; // duplicate-click guard — one batch at a time
    setBusy(true);
    setError("");
    setCanRetry(false);
    setProgress({ done: 0, total: files.length });
    let done = 0;
    for (let i = 0; i < files.length; i++) {
      try {
        await post(files[i], caption);
        done++;
        setProgress({ done, total: files.length });
      } catch (e) {
        // apiFetch throws a FetchError-shaped object (not an Error instance)
        // carrying the server's real message — show that instead of a
        // generic "Upload failed".
        const raw = e && typeof e === "object" && "message" in e ? String((e as { message: unknown }).message).trim() : "";
        setError(`${raw || "Upload failed"} — ${files[i].name} (${done}/${files.length} uploaded)`);
        queueRef.current = { files: files.slice(i), caption };
        setCanRetry(true);
        if (done > 0) onDone();
        setProgress(null);
        setBusy(false);
        return;
      }
    }
    queueRef.current = null;
    if (done > 0) onDone();
    setProgress(null);
    setBusy(false);
  }

  async function upload(file: File, caption?: string) {
    lastAttempt.current = { file, caption };
    await uploadMany([file], caption);
  }

  function retry() {
    if (busy) return;
    const queue = queueRef.current;
    if (queue) {
      void uploadMany(queue.files, queue.caption);
      return;
    }
    const attempt = lastAttempt.current;
    if (attempt) void upload(attempt.file, attempt.caption);
  }

  return { inputRef, busy, error, canRetry, retry, upload, uploadMany, progress, setError };
}''')

# ── 3. PhotoGalleryManager: multi-select input + batch progress on the button ──
rep('''        <input
          ref={inputRef}
          type="file"
          accept="image/jpeg,image/png,image/webp,image/gif"
          className="hidden"
          onChange={(e) => {
            const f = e.target.files?.[0];
            if (f) void upload(f, newCaption);
            e.target.value = "";
          }}
        />
        <Button
          type="button"
          size="sm"
          className="h-8 text-xs"
          disabled={busy || disabled}
          onClick={() => inputRef.current?.click()}
        >
          {busy ? <Loader2 className="mr-2 h-3.5 w-3.5 animate-spin" /> : <ImagePlus className="mr-2 h-3.5 w-3.5" />}
          Add photograph
        </Button>''',
    '''        <input
          ref={inputRef}
          type="file"
          accept="image/jpeg,image/png,image/webp,image/gif"
          multiple
          className="hidden"
          onChange={(e) => {
            // Multi-select: every chosen image is uploaded, in order.
            const files = Array.from(e.target.files ?? []);
            if (files.length) void uploadMany(files, newCaption);
            e.target.value = "";
          }}
        />
        <Button
          type="button"
          size="sm"
          className="h-8 text-xs"
          disabled={busy || disabled}
          onClick={() => inputRef.current?.click()}
        >
          {busy ? <Loader2 className="mr-2 h-3.5 w-3.5 animate-spin" /> : <ImagePlus className="mr-2 h-3.5 w-3.5" />}
          {progress ? `Uploading ${progress.done}/${progress.total}…` : "Add photograph"}
        </Button>''')

rep('''  const { inputRef, busy, error, canRetry, retry, upload } = usePhotoUpload(reportId, "INSPECTION", () => {
    setNewCaption("");
    onRefresh();
  });''',
    '''  const { inputRef, busy, error, canRetry, retry, uploadMany, progress } = usePhotoUpload(reportId, "INSPECTION", () => {
    setNewCaption("");
    onRefresh();
  });''')

open(P, "w").write(s)
print("form-ui: unit suffix + batch upload done")
