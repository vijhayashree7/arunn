"use client";

// ─── Metro form shared controls ───
// Small labelled inputs/selects/textareas used by the four Metro report
// forms, plus the persistent photo manager (unlimited gallery) and the
// WPQT dedicated single-photo box. Photos upload straight to the Metro
// photos API (files persisted under storage/photos/ — never browser
// memory), the same architecture the pipeline modules use.
import { useRef, useState } from "react";
import { CalendarIcon, ImagePlus, Loader2, RefreshCw, Trash2, Upload, X } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Calendar } from "@/components/ui/calendar";
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from "@/components/ui/popover";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { apiFetch } from "@/lib/api-client";

export interface MetroPhotoItem {
  id: string;
  fileName: string;
  filePath: string;
  caption: string | null;
  category: string;
  sortOrder: number;
}

// Digits-and-one-decimal filter for numeric measurement fields — applied
// to typed AND pasted text (paste is just an onChange event). Legacy saved
// values still display as loaded; only new input is restricted.
export function sanitizeNumericInput(value: string): string {
  const firstDot = value.indexOf(".");
  const whole = value.slice(0, firstDot < 0 ? value.length : firstDot + 1).replace(/[^0-9]/g, "");
  const rest = firstDot < 0 ? "" : value.slice(firstDot + 1).replace(/[^0-9]/g, "");
  return whole + (firstDot < 0 ? "" : "." + rest);
}

export function FieldInput({
  label,
  value,
  onChange,
  placeholder,
  className,
  type = "text",
  readOnly = false,
  numericOnly = false,
  unit,
}: {
  label: string;
  value: string;
  onChange?: (v: string) => void;
  placeholder?: string;
  className?: string;
  type?: string;
  // Fixed / auto-filled field (e.g. the synchronized Report Header values in
  // General Report Information) — displayed like a field but not editable.
  readOnly?: boolean;
  // Strict numeric field: rejects letters / text while typing or pasting.
  numericOnly?: boolean;
  // Fixed unit shown beside the input (e.g. "min") — display only, the user
  // types just the numeric value and cannot edit the unit.
  unit?: string;
}) {
  // Unit suffix (mm / min / …) drawn inside the field, exactly like the
  // Piping/Vessel/Tank UnitSuffixInput: the user types only the number and
  // the suffix is non-editable. It hides when the value already carries
  // text of its own (e.g. a legacy "10 MIN"), so a unit can never double.
  const bare = /^\d+(\.\d+)?$/.test(value.trim());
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
}


// ─── Calendar date picker ─────────────────────────────────────────────
// Every Metro date field uses this control: a proper calendar picker
// (popover + react-day-picker), never a plain text input. Values are
// stored as yyyy-MM-dd strings — the same format the native date inputs
// produced — so saving, persistence and PDF generation are unchanged.
// Legacy saved values in other formats are parsed for the calendar and
// shown verbatim when they cannot be parsed (existing data preserved).

const MONTHS = ["jan", "feb", "mar", "apr", "may", "jun",
  "jul", "aug", "sep", "oct", "nov", "dec"];

/** Parse the value formats Metro fields may hold (new picker values and
 *  legacy free text) into a Date for the calendar. */
function parseMetroDate(value: string): Date | undefined {
  const s = (value ?? "").trim();
  if (!s) return undefined;
  let m = /^(\d{4})-(\d{1,2})-(\d{1,2})$/.exec(s); // yyyy-MM-dd
  if (m) return new Date(+m[1], +m[2] - 1, +m[3]);
  m = /^(\d{1,2})[.\/-](\d{1,2})[.\/-](\d{4})$/.exec(s); // dd.mm.yyyy etc.
  if (m) return new Date(+m[3], +m[2] - 1, +m[1]);
  m = /^(\d{1,2})[.\/-]([A-Za-z]{3,})[.\/-](\d{4})$/.exec(s); // 26-May-2026
  if (m) {
    const mo = MONTHS.indexOf(m[2].slice(0, 3).toLowerCase());
    if (mo >= 0) return new Date(+m[3], mo, +m[1]);
  }
  const d = new Date(s);
  return isNaN(d.getTime()) ? undefined : d;
}

function toMetroIsoDate(d: Date): string {
  const dd = String(d.getDate()).padStart(2, "0");
  const mm = String(d.getMonth() + 1).padStart(2, "0");
  return `${d.getFullYear()}-${mm}-${dd}`;
}

function formatMetroDate(value: string): string {
  const d = parseMetroDate(value);
  if (!d) return value;
  return `${String(d.getDate()).padStart(2, "0")}-` +
    `${d.toLocaleString("en-GB", { month: "short" })}-${d.getFullYear()}`;
}

export function FieldDate({
  label,
  value,
  onChange,
  className,
  disabled = false,
}: {
  label: string;
  value: string;
  onChange?: (v: string) => void;
  className?: string;
  disabled?: boolean;
}) {
  const [open, setOpen] = useState(false);
  const parsed = parseMetroDate(value);
  return (
    <div className={`space-y-1 ${className ?? ""}`}>
      <Label className="text-xs font-semibold text-zinc-700">{label}</Label>
      <Popover open={open} onOpenChange={setOpen}>
        <PopoverTrigger asChild>
          <Button
            type="button"
            variant="outline"
            disabled={disabled}
            className={`h-8 w-full justify-start text-left text-sm font-normal ${value ? "" : "text-zinc-400"}`}
          >
            <CalendarIcon className="mr-2 h-3.5 w-3.5 shrink-0 text-zinc-500" />
            {value ? formatMetroDate(value) : "Pick a date"}
          </Button>
        </PopoverTrigger>
        <PopoverContent className="w-auto p-0" align="start">
          <Calendar
            mode="single"
            selected={parsed}
            defaultMonth={parsed}
            captionLayout="dropdown"
            onSelect={(d) => {
              onChange?.(d ? toMetroIsoDate(d) : "");
              setOpen(false);
            }}
          />
          {value ? (
            <div className="flex justify-end border-t px-1 py-1">
              <Button
                type="button"
                size="sm"
                variant="ghost"
                className="h-7 text-xs text-red-600"
                onClick={() => {
                  onChange?.("");
                  setOpen(false);
                }}
              >
                <X className="mr-1 h-3 w-3" /> Clear
              </Button>
            </div>
          ) : null}
        </PopoverContent>
      </Popover>
    </div>
  );
}

export function FieldSelect({
  label,
  value,
  options,
  onChange,
  allowOther,
  otherValue,
  onOtherChange,
  otherLabel = "Please specify",
  className,
  placeholder = "Select…",
}: {
  label: string;
  value: string;
  options: readonly string[];
  onChange: (v: string) => void;
  allowOther?: boolean;
  otherValue?: string;
  onOtherChange?: (v: string) => void;
  otherLabel?: string;
  className?: string;
  placeholder?: string;
}) {
  const isOther = allowOther && !options.includes(value) && value !== "";
  return (
    <div className={`space-y-1 ${className ?? ""}`}>
      <Label className="text-xs font-semibold text-zinc-700">{label}</Label>
      <Select
        value={value}
        onValueChange={(v) => {
          if (v === "__other__") onChange("Other");
          else onChange(v);
        }}
      >
        <SelectTrigger className="h-8 text-sm">
          <SelectValue placeholder={placeholder} />
        </SelectTrigger>
        <SelectContent>
          {options.map((o) => (
            <SelectItem key={o} value={o}>
              {o}
            </SelectItem>
          ))}
          {allowOther ? <SelectItem value="__other__">Other…</SelectItem> : null}
        </SelectContent>
      </Select>
      {allowOther && (isOther || value === "Other") ? (
        <Input
          value={otherValue ?? ""}
          placeholder={otherLabel}
          onChange={(e) => onOtherChange?.(e.target.value)}
          className="h-8 text-sm"
        />
      ) : null}
    </div>
  );
}

export function FieldTextarea({
  label,
  value,
  onChange,
  placeholder,
  rows = 2,
  className,
}: {
  label: string;
  value: string;
  onChange: (v: string) => void;
  placeholder?: string;
  rows?: number;
  className?: string;
}) {
  return (
    <div className={`space-y-1 ${className ?? ""}`}>
      <Label className="text-xs font-semibold text-zinc-700">{label}</Label>
      <Textarea
        rows={rows}
        value={value}
        placeholder={placeholder}
        onChange={(e) => onChange(e.target.value)}
        className="text-sm"
      />
    </div>
  );
}

/** Shared upload hook — surfaces the server's real error message, keeps
 * the failed attempt around for a Retry button, and ignores accidental
 * repeated clicks while an upload is in flight. */

// Large inspection photos are the main upload bottleneck (phone cameras
// produce 4-10 MB JPEGs). Downscale once in the browser before upload:
// longest edge ≤ 2200 px, JPEG quality 0.86 — visually identical in the
// report but ~10× smaller, so uploads finish dramatically faster. Small
// files, GIFs and images the browser cannot decode (e.g. HEIC) are sent
// unchanged.
const SHRINK_THRESHOLD = 1.2 * 1024 * 1024;
const SHRINK_MAX_EDGE = 2200;

async function shrinkImage(file: File): Promise<File> {
  if (file.size <= SHRINK_THRESHOLD || file.type === "image/gif") return file;
  try {
    const bitmap = await createImageBitmap(file);
    const scale = Math.min(1, SHRINK_MAX_EDGE / Math.max(bitmap.width, bitmap.height));
    const w = Math.max(1, Math.round(bitmap.width * scale));
    const h = Math.max(1, Math.round(bitmap.height * scale));
    const canvas = document.createElement("canvas");
    canvas.width = w;
    canvas.height = h;
    const ctx = canvas.getContext("2d");
    if (!ctx) return file;
    // Flatten onto white so transparent PNGs never turn black.
    ctx.fillStyle = "#ffffff";
    ctx.fillRect(0, 0, w, h);
    ctx.drawImage(bitmap, 0, 0, w, h);
    bitmap.close();
    const blob = await new Promise<Blob | null>((resolve) =>
      canvas.toBlob((b) => resolve(b), "image/jpeg", 0.86));
    // Only swap when the re-encode actually helps; otherwise keep the original.
    if (!blob || blob.size >= file.size) return file;
    const base = file.name.replace(/\.[^.]+$/, "") || "photo";
    return new File([blob], `${base}.jpg`, { type: "image/jpeg" });
  } catch {
    return file; // undecodable — upload the original untouched
  }
}

function usePhotoUpload(reportId: string, category: "INSPECTION" | "CERTIFICATE", onDone: () => void) {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [canRetry, setCanRetry] = useState(false);
  const [progress, setProgress] = useState<{ done: number; total: number; current?: string } | null>(null);
  const lastAttempt = useRef<{ file: File; caption?: string } | null>(null);
  // Remaining files when a batch upload failed midway — Retry resumes with
  // them (failed file first, rest in the original order).
  const queueRef = useRef<{ files: File[]; caption?: string } | null>(null);

  async function post(file: File, caption?: string) {
    const out = await shrinkImage(file);
    const form = new FormData();
    form.append("file", out, out.name);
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
    setProgress({ done: 0, total: files.length, current: files[0].name });
    let done = 0;
    for (let i = 0; i < files.length; i++) {
      try {
        // Strictly sequential on purpose: the server orders photos by
        // arrival, so parallel uploads could scramble the selection order.
        setProgress({ done, total: files.length, current: files[i].name });
        await post(files[i], caption);
        done++;
        setProgress({ done, total: files.length, current: files[i].name });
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
}

/** Error row shared by the three photo components — message + Retry. */
function UploadErrorRow({ error, canRetry, busy, onRetry }: {
  error: string;
  canRetry: boolean;
  busy: boolean;
  onRetry: () => void;
}) {
  if (!error) return null;
  return (
    <div className="flex flex-wrap items-center gap-2 text-xs text-red-600">
      <span>{error}</span>
      {canRetry ? (
        <Button type="button" size="sm" variant="outline" className="h-6 px-2 text-[11px]" disabled={busy} onClick={onRetry}>
          {busy ? <Loader2 className="mr-1 h-3 w-3 animate-spin" /> : <RefreshCw className="mr-1 h-3 w-3" />}
          Retry upload
        </Button>
      ) : null}
    </div>
  );
}

export function PhotoInputButton({
  reportId,
  category,
  caption,
  label,
  onUploaded,
}: {
  reportId: string;
  category: "INSPECTION" | "CERTIFICATE";
  caption?: string;
  label: string;
  onUploaded: () => void;
}) {
  const { inputRef, busy, error, canRetry, retry, upload } = usePhotoUpload(reportId, category, onUploaded);
  return (
    <div className="space-y-1">
      <input
        ref={inputRef}
        type="file"
        accept="image/jpeg,image/png,image/webp,image/gif"
        className="hidden"
        onChange={(e) => {
          const f = e.target.files?.[0];
          if (f) void upload(f, caption);
          e.target.value = "";
        }}
      />
      <Button
        type="button"
        size="sm"
        variant="outline"
        className="h-8 text-xs"
        disabled={busy}
        onClick={() => inputRef.current?.click()}
      >
        {busy ? <Loader2 className="mr-2 h-3.5 w-3.5 animate-spin" /> : <ImagePlus className="mr-2 h-3.5 w-3.5" />}
        {label}
      </Button>
      <UploadErrorRow error={error} canRetry={canRetry} busy={busy} onRetry={retry} />
    </div>
  );
}

export function CertPhotoBox({
  reportId,
  photo,
  onRefresh,
}: {
  reportId: string;
  photo: MetroPhotoItem | null;
  onRefresh: () => void;
}) {
  const { inputRef, busy, error, canRetry, retry, upload } = usePhotoUpload(reportId, "CERTIFICATE", onRefresh);
  const [removing, setRemoving] = useState(false);
  return (
    <div className="space-y-2">
      <Label className="text-xs font-semibold text-zinc-700">Photograph</Label>
      <input
        ref={inputRef}
        type="file"
        accept="image/jpeg,image/png,image/webp,image/gif"
        className="hidden"
        onChange={(e) => {
          const f = e.target.files?.[0];
          if (f) void upload(f);
          e.target.value = "";
        }}
      />
      <div className="flex h-44 w-full items-center justify-center rounded border-2 border-dashed border-zinc-300 bg-zinc-50 p-2">
        {photo ? (
           
          <img
            src={`/api/metro-inspections/${reportId}/photos/${photo.id}/raw`}
            alt="Welder photograph"
            loading="lazy"
            decoding="async"
            className="max-h-full max-w-full object-contain"
          />
        ) : (
          <span className="text-xs text-zinc-400">Single photograph box — one image only</span>
        )}
      </div>
      <div className="flex items-center gap-2">
        <Button
          type="button"
          size="sm"
          variant="outline"
          className="h-7 text-xs"
          disabled={busy}
          onClick={() => inputRef.current?.click()}
        >
          {busy ? <Loader2 className="mr-2 h-3 w-3 animate-spin" /> : <Upload className="mr-2 h-3 w-3" />}
          {photo ? "Replace photo" : "Upload photo"}
        </Button>
        {photo ? (
          <Button
            type="button"
            size="sm"
            variant="ghost"
            className="h-7 text-xs text-red-600"
            disabled={removing}
            onClick={async () => {
              setRemoving(true);
              try {
                await apiFetch(`/api/metro-inspections/${reportId}/photos/${photo.id}`, {
                  method: "DELETE",
                });
                onRefresh();
              } finally {
                setRemoving(false);
              }
            }}
          >
            {removing ? <Loader2 className="mr-1 h-3 w-3 animate-spin" /> : <Trash2 className="mr-1 h-3 w-3" />}
            Remove
          </Button>
        ) : null}
      </div>
      <UploadErrorRow error={error} canRetry={canRetry} busy={busy} onRetry={retry} />
    </div>
  );
}

export function PhotoGalleryManager({
  reportId,
  photos,
  onRefresh,
  disabled,
}: {
  reportId: string;
  photos: MetroPhotoItem[];
  onRefresh: () => void;
  disabled?: boolean;
}) {
  const [newCaption, setNewCaption] = useState("");
  const { inputRef, busy, error, canRetry, retry, uploadMany, progress } = usePhotoUpload(reportId, "INSPECTION", () => {
    setNewCaption("");
    onRefresh();
  });

  async function saveCaption(photoId: string, caption: string) {
    await apiFetch(`/api/metro-inspections/${reportId}/photos/${photoId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ caption }),
    });
    onRefresh();
  }

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-end gap-3">
        <div className="space-y-1">
          <Label className="text-xs font-semibold text-zinc-700">Caption for next photo</Label>
          <Input
            value={newCaption}
            placeholder="e.g. Overall view of the weld area"
            onChange={(e) => setNewCaption(e.target.value)}
            className="h-8 w-64 text-sm"
          />
        </div>
        <input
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
          {progress ? `Uploading ${progress.done}/${progress.total}${progress.current ? ` — ${progress.current}` : ""}…` : "Add photograph"}
        </Button>
        <span className="text-xs text-muted-foreground">
          {photos.length} photo{photos.length === 1 ? "" : "s"} — no limit
        </span>
        <Button
          type="button"
          size="sm"
          variant="ghost"
          className="h-8 text-xs"
          onClick={onRefresh}
          title="Refresh photo list"
        >
          <RefreshCw className="h-3.5 w-3.5" />
        </Button>
      </div>
      <UploadErrorRow error={error} canRetry={canRetry} busy={busy} onRetry={retry} />
      {photos.length === 0 ? (
        <div className="rounded-md border border-dashed border-zinc-300 p-4 text-center text-xs text-muted-foreground">
          No photographs uploaded yet.
        </div>
      ) : (
        <div className="grid grid-cols-2 gap-3 md:grid-cols-3 lg:grid-cols-4">
          {photos.map((p) => (
            <div key={p.id} className="space-y-1.5 rounded-md border bg-white p-2">
              { }
              <img
                src={`/api/metro-inspections/${reportId}/photos/${p.id}/raw`}
                alt={p.caption || p.fileName}
                loading="lazy"
                decoding="async"
                className="max-h-36 w-full rounded object-contain"
              />
              <Input
                defaultValue={p.caption ?? ""}
                placeholder="Caption"
                className="h-7 text-xs"
                onBlur={(e) => {
                  const v = e.target.value;
                  if (v !== (p.caption ?? "")) void saveCaption(p.id, v);
                }}
              />
              <Button
                type="button"
                size="sm"
                variant="ghost"
                className="h-6 w-full text-xs text-red-600"
                disabled={disabled}
                onClick={async () => {
                  await apiFetch(`/api/metro-inspections/${reportId}/photos/${p.id}`, { method: "DELETE" });
                  onRefresh();
                }}
              >
                <Trash2 className="mr-1 h-3 w-3" /> Remove
              </Button>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
