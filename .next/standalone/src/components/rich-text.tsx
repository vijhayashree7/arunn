"use client";

// ─── Shared rich-text formatting for report narrative fields ───
// ONE component reused by every inspection module (Piping / Vessel / Tank ×
// UT Thickness / Weld Scan / DPT / MPT). Structured fields (dates, numbers,
// dropdowns, IDs, measurements) intentionally stay plain.
//
// STORAGE MODEL (backward compatible, no schema change):
//   Rich values are stored in the SAME text columns as
//   "RT1:" + JSON { segs: [{ t, b, i, u, c, h, j }] } — an ordered list of
//   text runs with bold/italic/underline flags, text colour (c), highlight
//   background (h) and paragraph alignment (j). Plain-text values (all
//   existing reports) never carry the "RT1:" prefix and are handled exactly
//   as before, so nothing about old data changes.
//
//   Alignment (j) is a PARAGRAPH property that rides on the runs of that
//   paragraph: j=true → justified, j=false → explicitly left-aligned,
//   absent → inherit the field's PDF default (narrative sections justify,
//   boxed fields left — identical to how those fields rendered before
//   alignment existed). The toolbar Justify button aligns the paragraph
//   containing the selection; text content is never modified.
//
// SAFETY: no HTML is ever stored or injected. The editor DOM is built ONLY
// from parsed runs, and serialization walks the DOM through a strict
// whitelist (b/i/u/span-with-style/br) extracting text + style flags only.
// Scripts, event handlers and unknown markup cannot survive a round trip.

import {
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
} from "react";
import {
  AlignCenter,
  AlignJustify,
  AlignLeft,
  AlignRight,
  Baseline,
  Bold,
  ChevronDown,
  Eraser,
  Highlighter,
  Italic,
  List,
  ListOrdered,
  Redo2,
  Underline,
  Undo2,
} from "lucide-react";

// ─── Storage helpers ──────────────────────────────────────────────────

export interface RichSeg {
  t: string;
  b?: boolean;
  i?: boolean;
  u?: boolean;
  c?: string;
  h?: string;
  /** Paragraph alignment of the run's paragraph: true = justified,
   *  false = explicitly left, "center" / "right" = those alignments,
   *  undefined = inherit the field default. The string values are additive —
   *  only fields that expose the extra alignment buttons can produce them,
   *  so every other module's stored data and rendering are unchanged. */
  j?: boolean | "center" | "right";
  /** Font-size multiplier relative to the field's 14 px editor base
   *  (quantised to 0.05; absent = default size). The PDF renderer scales
   *  its own base by the same factor. */
  s?: number;
  /** Paragraph list marker: "ul" = bulleted, "ol" = numbered (decimal).
   *  Rides on the runs of that paragraph like `j` does. */
  lb?: "ul" | "ol";
}

/** Editor base font size in px (text-sm) — size multipliers are relative
    to this so the PDF can scale its own 12 pt base by the same factor. */
export const RICH_BASE_PX = 14;

const RT_PREFIX = "RT1:";
const MAX_SEG_TEXT = 20000;
const MAX_SEGS = 4000;

/**
 * Relative luminance of a #RGB / #RRGGBB colour (0 = black, 1 = white).
 * Unparsable values return -1 so callers can reject them.
 */
export function richColourLuminance(hex: string): number {
  const m = /^#([0-9a-fA-F]{3,8})$/.exec(hex);
  if (!m) return -1;
  let v = m[1];
  if (v.length === 3 || v.length === 4) v = v.slice(0, 3).split("").map((ch) => ch + ch).join("");
  if (v.length < 6) return -1;
  const r = parseInt(v.slice(0, 2), 16) / 255;
  const g = parseInt(v.slice(2, 4), 16) / 255;
  const b = parseInt(v.slice(4, 6), 16) / 255;
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

// Sanity guards for segment colours: a DARK highlight renders as a solid
// black(ish) bar behind black text (text becomes invisible), and a NEAR-WHITE
// text colour is invisible on the white page. Pasted HTML can carry either
// (the toolbar palette cannot), so both are dropped at every layer — editor
// input, stored-data parse (preview) and the PDF renderer.
const HL_MIN_LUMINANCE = 0.5;   // highlights must be light
const TEXT_MAX_LUMINANCE = 0.85; // text must not be (near-)white

function safeHighlight(hex: string): string | undefined {
  const lum = richColourLuminance(hex);
  return hex.length === 7 && lum >= HL_MIN_LUMINANCE ? hex.toLowerCase() : undefined;
}

function safeTextColour(hex: string): string | undefined {
  const lum = richColourLuminance(hex);
  return hex.length === 7 && lum >= 0 && lum <= TEXT_MAX_LUMINANCE ? hex.toLowerCase() : undefined;
}

function normSegs(raw: unknown): RichSeg[] | null {
  if (!Array.isArray(raw) || raw.length === 0 || raw.length > MAX_SEGS) return null;
  const segs: RichSeg[] = [];
  for (const r of raw) {
    if (!r || typeof r !== "object") return null;
    const o = r as Record<string, unknown>;
    const t = typeof o.t === "string" ? o.t.slice(0, MAX_SEG_TEXT) : "";
    if (!t) continue;
    const seg: RichSeg = { t };
    if (o.b === true) seg.b = true;
    if (o.i === true) seg.i = true;
    if (o.u === true) seg.u = true;
    if (typeof o.c === "string") { const c = safeTextColour(o.c); if (c) seg.c = c; }
    if (typeof o.h === "string") { const h = safeHighlight(o.h); if (h) seg.h = h; }
    if (o.j === true) seg.j = true;
    else if (o.j === false) seg.j = false;
    else if (o.j === "center") seg.j = "center";
    else if (o.j === "right") seg.j = "right";
    if (typeof o.s === "number" && Number.isFinite(o.s) && o.s >= 0.6 && o.s <= 2.6) {
      const q = Math.round(o.s * 20) / 20;
      if (q !== 1) seg.s = q;
    }
    if (o.lb === "ul" || o.lb === "ol") seg.lb = o.lb;
    segs.push(seg);
  }
  return segs.length ? segs : null;
}

/** Parse a stored value into runs — null when the value is plain text. */
export function parseRich(value: string | null | undefined): RichSeg[] | null {
  if (!value || !value.startsWith(RT_PREFIX)) return null;
  try {
    const parsed = JSON.parse(value.slice(RT_PREFIX.length)) as { segs?: unknown };
    return normSegs(parsed?.segs);
  } catch {
    return null;
  }
}

/** Serialize runs into the stored "RT1:" representation. */
export function serializeRich(segs: RichSeg[]): string {
  return `${RT_PREFIX}${JSON.stringify({ segs })}`;
}

/** Plain text of a stored value (rich → concatenated runs; plain → as-is). */
export function richPlainOf(value: string | null | undefined): string {
  const segs = parseRich(value);
  if (segs) return segs.map((s) => s.t).join("");
  return value ?? "";
}

// ─── Palettes ─────────────────────────────────────────────────────────

export interface PaletteItem {
  name: string;
  value: string;
}

export const TEXT_COLOURS: PaletteItem[] = [
  { name: "Black", value: "#000000" },
  { name: "Dark Grey", value: "#374151" },
  { name: "Grey", value: "#6B7280" },
  { name: "Red", value: "#DC2626" },
  { name: "Dark Red", value: "#991B1B" },
  { name: "Green", value: "#16A34A" },
  { name: "Dark Green", value: "#166534" },
  { name: "Blue", value: "#2563EB" },
  { name: "Dark Blue", value: "#1E40AF" },
  { name: "Orange", value: "#EA580C" },
  { name: "Yellow", value: "#EAB308" },
  { name: "Purple", value: "#9333EA" },
  { name: "Brown", value: "#92400E" },
];

export const HIGHLIGHT_COLOURS: PaletteItem[] = [
  { name: "Yellow", value: "#FEF08A" },
  { name: "Green", value: "#BBF7D0" },
  { name: "Red", value: "#FECACA" },
  { name: "Blue", value: "#BFDBFE" },
  { name: "Orange", value: "#FED7AA" },
  { name: "Pink", value: "#FBCFE8" },
  { name: "Purple", value: "#DDD6FE" },
  { name: "Grey", value: "#E5E5E5" },
];

const TRANSPARENT_BG = new Set(["transparent", "rgba(0, 0, 0, 0)"]);

// ─── DOM ↔ runs (strict whitelist) ────────────────────────────────────

interface WalkStyle {
  b?: boolean;
  i?: boolean;
  u?: boolean;
  c?: string;
  h?: string;
  /** Paragraph alignment seen so far (block text-align): true = justify,
   *  false = explicitly left, "center" / "right" = those, undefined = not
   *  set. */
  j?: boolean | "center" | "right";
  /** Font-size multiplier seen so far (relative to RICH_BASE_PX). */
  s?: number;
  /** List marker seen so far (ul/ol paragraph). */
  lb?: "ul" | "ol";
}

/**
 * Normalize any CSS colour (named / #hex / rgb() / rgba()) to "#rrggbb"
 * so the stored representation — and the PDF renderer — always see hex.
 * Unrecognized colours are dropped (the run simply stays unstyled).
 */
function toHex(colour: string): string | null {
  const c = colour.trim().toLowerCase();
  if (/^#[0-9a-f]{6}$/.test(c)) return c;
  const m3 = c.match(/^#([0-9a-f]{3})$/);
  if (m3) return `#${m3[1][0]}${m3[1][0]}${m3[1][1]}${m3[1][1]}${m3[1][2]}${m3[1][2]}`;
  const rgb = c.match(/^rgba?\((\d+),\s*(\d+),\s*(\d+)(?:,\s*[\d.]+)?\)$/);
  if (rgb) {
    const [, r, g, b] = rgb;
    return `#${Number(r).toString(16).padStart(2, "0")}${Number(g).toString(16).padStart(2, "0")}${Number(b).toString(16).padStart(2, "0")}`;
  }
  return null;
}

function styleDelta(el: HTMLElement, cur: WalkStyle): WalkStyle {
  const next: WalkStyle = { ...cur };
  const tag = el.tagName.toLowerCase();
  // Paragraph alignment — only block elements carry it. execCommand("justifyFull")
  // writes text-align:justify on the block; our toggle writes text-align:left
  // explicitly when un-justifying, so both directions survive the walk.
  if (tag === "div" || tag === "p") {
    const ta = el.style.textAlign;
    if (ta === "justify") next.j = true;
    else if (ta === "left" || ta === "start") next.j = false;
    else if (ta === "center") next.j = "center";
    else if (ta === "right") next.j = "right";
  }
  if (tag === "b" || tag === "strong") next.b = true;
  if (tag === "i" || tag === "em") next.i = true;
  if (tag === "u") next.u = true;
  if (tag === "span" || tag === "font") {
    const st = el.style;
    if (st.color) {
      const hex = toHex(st.color);
      if (hex) next.c = safeTextColour(hex);
    }
    if (st.backgroundColor) {
      const hex = toHex(st.backgroundColor);
      // A dark pasted background would print as a black bar over the text —
      // only light (highlight-style) colours are kept.
      if (hex) next.h = safeHighlight(hex);
    }
    if (st.fontWeight === "bold" || st.fontWeight === "700" || st.fontWeight === "800" || st.fontWeight === "900") next.b = true;
    if (st.fontStyle === "italic") next.i = true;
    // execCommand writes text-decoration-line (longhand); the shorthand is
    // only set when our own editor HTML round-trips — check both.
    const deco = `${st.textDecoration || ""} ${st.textDecorationLine || ""}`;
    if (deco.includes("underline")) next.u = true;
    const fc = el.getAttribute("color");
    if (fc) {
      const hex = toHex(fc);
      if (hex) next.c = hex;
    }
  }
  // Font size — read the RESOLVED px size so both inline styles and
  // execCommand("fontSize") output (keyword sizes / legacy <font> maps)
  // normalise to the same multiplier. Runs already at the base size stay
  // unmarked, so plain text never carries a size.
  if (tag === "span" || tag === "font") {
    try {
      const px = Number.parseFloat(window.getComputedStyle(el).fontSize);
      if (Number.isFinite(px) && Math.abs(px - RICH_BASE_PX) > 0.6) {
        next.s = Math.round((px / RICH_BASE_PX) * 20) / 20;
      }
    } catch { /* detached nodes — ignore */ }
  }
  return next;
}

function domToSegsFrom(node: Node, style: WalkStyle, out: RichSeg[], isRoot: boolean, depth: number): void {
  if (depth > 40 || out.length > MAX_SEGS) return;
  if (node.nodeType === Node.TEXT_NODE) {
    const raw = (node.textContent ?? "").replace(/\u00a0/g, " ");
    if (raw) out.push({ t: raw, ...style });
    return;
  }
  if (node.nodeType !== Node.ELEMENT_NODE) return;
  const el = node as HTMLElement;
  const tag = el.tagName.toLowerCase();
  if (tag === "br") {
    out.push({ t: "\n", ...style });
    return;
  }
  // Block boundaries → a line break before each block except the first.
  if (!isRoot && (tag === "div" || tag === "p")) out.push({ t: "\n", ...style });
  // Lists — every <li> is one paragraph carrying the list marker (the same
  // way alignment rides on runs). Consecutive li paragraphs regenerate the
  // <ul>/<ol> on round-trip and let the PDF render hanging-indent items.
  if (tag === "ul" || tag === "ol") {
    const marker = tag === "ul" ? "ul" as const : "ol" as const;
    for (const child of Array.from(el.childNodes)) {
      const childTag = child.nodeType === Node.ELEMENT_NODE
        ? (child as HTMLElement).tagName.toLowerCase()
        : "";
      if (childTag !== "li") continue; // whitespace between items
      if (out.length > 0 && out[out.length - 1].t !== "\n") out.push({ t: "\n", ...style });
      domToSegsFrom(child, { ...style, lb: marker }, out, false, depth + 1);
    }
    return;
  }
  const childStyle = tag === "script" || tag === "style" ? style : styleDelta(el, style);
  if (tag === "script" || tag === "style") return; // never read hidden markup
  for (const child of Array.from(el.childNodes)) {
    domToSegsFrom(child, childStyle, out, false, depth + 1);
  }
}

/** Serialize the editor DOM into runs (strict whitelist — sanitized). */
export function domToRichSegs(root: HTMLElement): RichSeg[] {
  const out: RichSeg[] = [];
  let firstRootBlockSeen = false;
  for (const child of Array.from(root.childNodes)) {
    // Consecutive root-level block elements (Chrome creates sibling <div>s
    // when Enter is pressed inside justified/block content) are separate
    // paragraphs — emit the same boundary a nested block would.
    if (child.nodeType === Node.ELEMENT_NODE) {
      const tag = (child as HTMLElement).tagName.toLowerCase();
      if ((tag === "div" || tag === "p") && firstRootBlockSeen) {
        out.push({ t: "\n" });
      }
      if (tag === "div" || tag === "p") firstRootBlockSeen = true;
    }
    domToSegsFrom(child, {}, out, true, 0);
  }
  // Merge adjacent runs with identical formatting; drop leading/trailing
  // blank line runs produced by block boundaries.
  const merged: RichSeg[] = [];
  const sameStyle = (a: RichSeg, b: RichSeg) =>
    !!a.b === !!b.b && !!a.i === !!b.i && !!a.u === !!b.u && a.c === b.c && a.h === b.h &&
    (a.j ?? null) === (b.j ?? null) && (a.s ?? null) === (b.s ?? null) &&
    (a.lb ?? null) === (b.lb ?? null);
  for (const seg of out) {
    const prev = merged[merged.length - 1];
    if (prev && sameStyle(prev, seg)) prev.t += seg.t;
    else merged.push({ ...seg });
  }
  return merged.filter((s) => s.t.length > 0);
}

function escapeHtml(s: string): string {
  return s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}

// ─── Paragraph model (alignment) ─────────────────────────────────────

export interface RichPara {
  segs: RichSeg[];
  /** true = justified, false = explicitly left, "center" / "right" = those
   *  alignments, undefined = inherit the field default. */
  j?: boolean | "center" | "right";
  /** List marker of the paragraph (ul = bulleted, ol = numbered). */
  lb?: "ul" | "ol";
}

/**
 * Split runs into paragraphs at every line break ("\n" runs and "\n"
 * characters inside run text). Empty paragraphs are kept so blank lines
 * render exactly as they do in the flat representation. The paragraph's
 * alignment is read from its runs — the editor applies alignment to whole
 * paragraphs, so runs of one paragraph agree; hand-edited data resolves
 * as "any justify wins, else explicit left".
 */
export function groupRichParas(segs: RichSeg[]): RichPara[] {
  const paras: RichPara[] = [];
  let cur: RichPara = { segs: [] };
  const flush = () => {
    paras.push(cur);
    cur = { segs: [] };
  };
  for (const seg of segs) {
    const parts = seg.t.split("\n");
    parts.forEach((part, pi) => {
      if (pi > 0) flush();
      if (part) cur.segs.push({ ...seg, t: part });
    });
  }
  flush();
  for (const p of paras) {
    // Any justify wins; the first non-left explicit alignment (center /
    // right) sticks; a lone explicit left stays left.
    if (p.segs.some((s) => s.j === true)) p.j = true;
    else {
      const explicit = p.segs.find((s) => s.j !== undefined && s.j !== false);
      if (explicit) p.j = explicit.j;
      else if (p.segs.some((s) => s.j === false)) p.j = false;
    }
    const marker = p.segs.find((s) => s.lb);
    if (marker?.lb) p.lb = marker.lb;
  }
  return paras;
}

function segSpanHtml(seg: RichSeg): string {
  const styles: string[] = [];
  if (seg.b) styles.push("font-weight: 700");
  if (seg.i) styles.push("font-style: italic");
  if (seg.u) styles.push("text-decoration: underline");
  if (seg.c) styles.push(`color: ${seg.c}`);
  if (seg.h) styles.push(`background-color: ${seg.h}`);
  if (seg.s) styles.push(`font-size: ${Math.round(seg.s * RICH_BASE_PX)}px`);
  const body = escapeHtml(seg.t);
  return styles.length ? `<span style="${styles.join("; ")}">${body}</span>` : body;
}

/** Build safe inner HTML for the editor from parsed runs. */
export function segsToEditorHtml(segs: RichSeg[], defaultJustify = false): string {
  const paras = groupRichParas(segs);
  // Values without any explicit alignment or list render exactly like before
  // those features existed (flat runs + <br>), so nothing changes for
  // existing reports until a paragraph is actually formatted.
  if (!paras.some((p) => p.j !== undefined || p.lb)) {
    return segs.map(segSpanHtml).join("").replace(/\n/g, "<br>");
  }
  const alignOf = (p: RichPara) =>
    p.j === true ? "justify"
      : p.j === "center" ? "center"
      : p.j === "right" ? "right"
      : p.j === false ? "left"
      : defaultJustify ? "justify" : "left";
  const parts: string[] = [];
  let listOpen: "ul" | "ol" | null = null;
  const closeList = () => {
    if (listOpen) {
      parts.push(`</${listOpen}>`);
      listOpen = null;
    }
  };
  for (const p of paras) {
    if (p.lb) {
      if (listOpen !== p.lb) {
        closeList();
        parts.push(`<${p.lb}>`);
        listOpen = p.lb;
      }
      parts.push(`<li style="text-align: ${alignOf(p)}">${p.segs.map(segSpanHtml).join("") || "<br>"}</li>`);
    } else {
      closeList();
      parts.push(`<div style="text-align: ${alignOf(p)}">${p.segs.map(segSpanHtml).join("") || "<br>"}</div>`);
    }
  }
  closeList();
  return parts.join("");
}

// ─── Floating formatting toolbar ──────────────────────────────────────

type PaletteKind = "text" | "highlight" | null;

function ToolbarButton({
  onMouseDown,
  title,
  active,
  children,
  accent,
}: {
  onMouseDown: (e: React.MouseEvent) => void;
  title: string;
  active?: boolean;
  children: React.ReactNode;
  accent?: string;
}) {
  return (
    <button
      type="button"
      title={title}
      aria-label={title}
      onMouseDown={onMouseDown}
      className={`relative flex h-7 min-w-7 items-center justify-center rounded px-1.5 text-zinc-700 hover:bg-zinc-100 ${
        active ? "bg-zinc-100" : ""
      }`}
    >
      {children}
      {accent ? (
        <span
          aria-hidden
          className="absolute bottom-0.5 left-1/2 h-[3px] w-4 -translate-x-1/2 rounded-full"
          style={{ backgroundColor: accent }}
        />
      ) : null}
    </button>
  );
}

// ─── RichTextArea ─────────────────────────────────────────────────────

export interface RichTextAreaProps {
  value: string;
  onChange: (value: string) => void;
  placeholder?: string;
  rows?: number;
  className?: string;
  id?: string;
  /** Field default for paragraphs WITHOUT an explicit alignment — mirrors
   *  the PDF: narrative sections justify, boxed fields left. */
  defaultJustify?: boolean;
  /** Show the explicit Left / Centre / Right alignment buttons next to
   *  Justify. Opt-in: fields that don't pass it render EXACTLY the same
   *  toolbar as before (the other modules are untouched). */
  showAlignButtons?: boolean;
}

export function RichTextArea({
  value,
  onChange,
  placeholder,
  rows = 3,
  className,
  id,
  defaultJustify = false,
  showAlignButtons = false,
}: RichTextAreaProps) {
  const editorRef = useRef<HTMLDivElement | null>(null);
  const lastEmitted = useRef<string>("");
  const [toolbarPos, setToolbarPos] = useState<{ x: number; y: number } | null>(null);
  const [palette, setPalette] = useState<PaletteKind>(null);
  const [justifyActive, setJustifyActive] = useState(false);
  const [alignOfBlock, setAlignOfBlock] = useState<"left" | "center" | "right" | "justify" | null>(null);
  const [lastTextColour, setLastTextColour] = useState<string>("#DC2626");
  const [lastHighlight, setLastHighlight] = useState<string>("#FEF08A");
  // Derived from the prop — no effect-state mirroring (keeps renders calm);
  // typing flows through onChange → parent state → prop, so this tracks.
  const isEmpty = richPlainOf(value ?? "").trim() === "";

  // External value → editor DOM. Only rewrite when the incoming value is
  // not what this editor last emitted (keeps the caret stable while typing).
  useEffect(() => {
    const el = editorRef.current;
    if (!el) return;
    const incoming = value ?? "";
    if (incoming !== lastEmitted.current) {
      const segs = parseRich(incoming);
      el.innerHTML = segs
        ? segsToEditorHtml(segs, defaultJustify)
        : escapeHtml(incoming).replace(/\n/g, "<br>");
      lastEmitted.current = incoming;
    }
  }, [value, defaultJustify]);


  const emitChange = useCallback(() => {
    const el = editorRef.current;
    if (!el) return;
    const segs = domToRichSegs(el);
    const out = segs.length ? serializeRich(segs) : "";
    lastEmitted.current = out;
    onChange(out);
  }, [onChange]);

  // ─── Paste: force plain text in the destination formatting ───
  // Content pasted from websites, PDFs or Word must never carry its own
  // font (e.g. Times New Roman) into the editor: ALL markup and inline
  // styles are stripped and only the text content is inserted, so the run
  // renders with the field's own Calibri styling and formatting. Line and
  // paragraph breaks from the source are preserved as <br>. (The strict
  // serializer would drop font-family at save time anyway — this makes the
  // visible editor match immediately and keeps saved values clean.)
  const onPaste = useCallback((e: React.ClipboardEvent<HTMLDivElement>) => {
    e.preventDefault();
    const text = e.clipboardData.getData("text/plain");
    if (!text) return;
    const escaped = text.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
    const html = escaped.split(/\r\n|\r|\n/).join("<br>");
    document.execCommand("insertHTML", false, html);
    emitChange();
  }, [emitChange]);

  const exec = useCallback(
    (cmd: string, val?: string) => {
      const el = editorRef.current;
      if (!el) return;
      el.focus();
      document.execCommand("styleWithCSS", false, "true");
      document.execCommand(cmd, false, val);
      emitChange();
    },
    [emitChange],
  );

  // Innermost block element (div/p) between the caret and the editor root —
  // null when the content is inline-only (flat legacy rendering).
  const blockOfSelection = (el: HTMLElement, sel: Selection): HTMLElement | null => {
    if (!sel.anchorNode) return null;
    let n: HTMLElement | null =
      sel.anchorNode.nodeType === Node.ELEMENT_NODE
        ? (sel.anchorNode as HTMLElement)
        : sel.anchorNode.parentElement;
    let block: HTMLElement | null = null;
    while (n && n !== el) {
      const tag = n.tagName;
      if (tag === "DIV" || tag === "P") block = n;
      n = n.parentElement;
    }
    return block;
  };

  // Floating toolbar positioning — mouse AND keyboard selections both
  // fire document selectionchange. Only editable rich-text areas trigger
  // it (the selection must be inside this contentEditable and collapsed-
  // free); dropdowns / buttons / plain inputs never match.
  useEffect(() => {
    const onSelChange = () => {
      const el = editorRef.current;
      if (!el) return setToolbarPos(null);
      const sel = window.getSelection();
      if (!sel || sel.rangeCount === 0 || sel.isCollapsed || !el.contains(sel.anchorNode) || !el.contains(sel.focusNode)) {
        setToolbarPos(null);
        setPalette(null);
        setJustifyActive(false);
        return;
      }
      const block = blockOfSelection(el, sel);
      const ta = block?.style.textAlign;
      setJustifyActive(ta === "justify");
      setAlignOfBlock(ta === "justify" || ta === "center" || ta === "right" || ta === "left" ? ta : null);
      const rect = sel.getRangeAt(0).getBoundingClientRect();
      if (!rect || (!rect.width && !rect.height)) return setToolbarPos(null);
      const top = rect.top - 44;
      setToolbarPos({
        x: Math.max(8, Math.min(rect.left + rect.width / 2 - 150, window.innerWidth - 310)),
        y: top > 8 ? top : rect.bottom + 8,
      });
    };
    document.addEventListener("selectionchange", onSelChange);
    return () => document.removeEventListener("selectionchange", onSelChange);
  }, []);

  const applyTextColour = (colour: string) => {
    setLastTextColour(colour);
    setPalette(null);
    exec("foreColor", colour);
  };

  const applyHighlight = (colour: string | null) => {
    if (colour) setLastHighlight(colour);
    setPalette(null);
    exec("hiliteColor", colour ?? "transparent");
  };

  const clearFormatting = () => {
    exec("removeFormat");
    // removeFormat clears bold/italic/underline/colour; strip any residual
    // highlight spans explicitly.
    exec("hiliteColor", "transparent");
    // Clear any font-size spans inside the selection by wrapping the range
    // at the base size (the walk drops runs already at the base size).
    applyFontSize(RICH_BASE_PX);
    setPalette(null);
  };

  /** Apply an exact font size to the current selection by wrapping the
      extracted range contents in one span (multi-node ranges fragment the
      browser re-inserts as separate spans — the strict walk only reads
      computed px, so both cases serialise identically). Collapsed
      selections do nothing: size is a selection formatting like colours. */
  const applyFontSize = (px: number) => {
    const el = editorRef.current;
    if (!el) return;
    el.focus();
    const sel = window.getSelection();
    if (!sel || sel.rangeCount === 0 || sel.isCollapsed) return;
    const range = sel.getRangeAt(0);
    if (!el.contains(range.commonAncestorContainer)) return;
    const span = document.createElement("span");
    span.style.fontSize = `${px}px`;
    try {
      span.appendChild(range.extractContents());
      range.insertNode(span);
      sel.removeAllRanges();
      const r2 = document.createRange();
      r2.selectNodeContents(span);
      sel.addRange(r2);
    } catch {
      return;
    }
    emitChange();
  };

  /** Set an exact paragraph alignment (left / center / right / justify) on
   *  the paragraph containing the selection. Same explicit-style approach as
   *  the justify toggle so every top-level block serialises its alignment. */
  const setParagraphAlign = (target: "left" | "center" | "right" | "justify") => {
    const el = editorRef.current;
    if (!el) return;
    exec(target === "justify" ? "justifyFull" : target === "center" ? "justifyCenter" : target === "right" ? "justifyRight" : "justifyLeft");
    // Chrome's justifyLeft may simply REMOVE the text-align style instead of
    // writing text-align:left — but the serialization walk only records an
    // explicit alignment from the style attribute. Make alignment explicit on
    // EVERY top-level paragraph: the one(s) under the selection get the
    // toggled alignment, the untouched ones get the field default (mirrors
    // the PDF so editor, reopened report and export always agree).
    const sel = window.getSelection();
    const range = sel && sel.rangeCount > 0 ? sel.getRangeAt(0) : null;
    const untouchedAlign = defaultJustify ? "justify" : "left";
    for (const child of Array.from(el.children)) {
      if (child.tagName !== "DIV" && child.tagName !== "P") continue;
      const block = child as HTMLElement;
      const selected = range ? range.intersectsNode(block) : false;
      block.style.textAlign = selected ? target : untouchedAlign;
    }
    setJustifyActive(target === "justify");
    setAlignOfBlock(target);
    setPalette(null);
    emitChange();
  };

  const onKeyDown = (e: React.KeyboardEvent) => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "j") {
      e.preventDefault();
      setParagraphAlign(justifyActive ? "left" : "justify");
    }
  };

  const openPalette = (kind: Exclude<PaletteKind, null>) => {
    setPalette((p) => (p === kind ? null : kind));
  };

  const paletteItems = palette === "text" ? TEXT_COLOURS : HIGHLIGHT_COLOURS;

  return (
    <div className={`relative ${className ?? ""}`}>
      <div
        id={id}
        ref={editorRef}
        contentEditable
        suppressContentEditableWarning
        role="textbox"
        aria-multiline="true"
        aria-label={placeholder}
        data-richtext="true"
        onInput={emitChange}
        onPaste={onPaste}
        onKeyDown={onKeyDown}
        onBlur={() => window.setTimeout(() => setPalette(null), 120)}
        className="w-full whitespace-pre-wrap break-words rounded-md border border-input bg-transparent px-3 py-2 text-sm shadow-sm placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring disabled:cursor-not-allowed disabled:opacity-50"
        style={{ minHeight: `${rows * 1.5}rem` }}
      />
      {isEmpty && placeholder ? (
        <div className="pointer-events-none absolute left-3 top-2 select-none text-sm text-muted-foreground">
          {placeholder}
        </div>
      ) : null}

      {toolbarPos ? (
        <div
          className="fixed z-50 flex items-center gap-0.5 rounded-lg border border-zinc-200 bg-white p-1 shadow-lg"
          style={{ left: toolbarPos.x, top: toolbarPos.y }}
          onMouseDown={(e) => e.preventDefault()}
        >
          <ToolbarButton title="Bold (Ctrl+B)" onMouseDown={() => exec("bold")}>
            <Bold className="h-3.5 w-3.5" strokeWidth={3} />
          </ToolbarButton>
          <ToolbarButton title="Italic (Ctrl+I)" onMouseDown={() => exec("italic")}>
            <Italic className="h-3.5 w-3.5" />
          </ToolbarButton>
          <ToolbarButton title="Underline (Ctrl+U)" onMouseDown={() => exec("underline")}>
            <Underline className="h-3.5 w-3.5" />
          </ToolbarButton>
          {showAlignButtons && (
            <>
              <ToolbarButton
                title="Align left"
                active={alignOfBlock === "left"}
                onMouseDown={() => setParagraphAlign("left")}
              >
                <AlignLeft className="h-3.5 w-3.5" />
              </ToolbarButton>
              <ToolbarButton
                title="Centre"
                active={alignOfBlock === "center"}
                onMouseDown={() => setParagraphAlign("center")}
              >
                <AlignCenter className="h-3.5 w-3.5" />
              </ToolbarButton>
              <ToolbarButton
                title="Align right"
                active={alignOfBlock === "right"}
                onMouseDown={() => setParagraphAlign("right")}
              >
                <AlignRight className="h-3.5 w-3.5" />
              </ToolbarButton>
            </>
          )}
          <ToolbarButton
            title="Justify — align to both edges (Ctrl+J)"
            active={justifyActive}
            onMouseDown={() => setParagraphAlign(justifyActive ? "left" : "justify")}
          >
            <AlignJustify className="h-3.5 w-3.5" />
          </ToolbarButton>
          <ToolbarButton
            title="Bulleted list"
            onMouseDown={() => exec("insertUnorderedList")}
          >
            <List className="h-3.5 w-3.5" />
          </ToolbarButton>
          <ToolbarButton
            title="Numbered list"
            onMouseDown={() => exec("insertOrderedList")}
          >
            <ListOrdered className="h-3.5 w-3.5" />
          </ToolbarButton>
          <select
            title="Font size"
            aria-label="Font size"
            defaultValue=""
            onMouseDown={(e) => e.stopPropagation()}
            onChange={(e) => {
              const v = e.target.value;
              if (v) applyFontSize(Number(v));
              e.currentTarget.value = "";
            }}
            className="h-7 rounded border border-zinc-300 bg-white px-1 text-xs text-zinc-700"
          >
            <option value="">Size</option>
            <option value={16}>16 px</option>
            <option value={18}>18 px</option>
            <option value={20}>20 px</option>
            <option value={24}>24 px</option>
            <option value={RICH_BASE_PX}>Default</option>
          </select>
          <span className="mx-0.5 h-5 w-px bg-zinc-200" />
          <div className="relative">
            <ToolbarButton title="Text colour" onMouseDown={() => openPalette("text")} accent={lastTextColour}>
              <span className="flex items-center">
                <Baseline className="h-3.5 w-3.5" style={{ color: lastTextColour }} />
                <ChevronDown className="h-3 w-3 text-zinc-500" />
              </span>
            </ToolbarButton>
          </div>
          <div className="relative">
            <ToolbarButton title="Highlight colour" onMouseDown={() => openPalette("highlight")} accent={lastHighlight}>
              <span className="flex items-center">
                <Highlighter className="h-3.5 w-3.5" style={{ color: "#CA8A04" }} />
                <ChevronDown className="h-3 w-3 text-zinc-500" />
              </span>
            </ToolbarButton>
          </div>
          <ToolbarButton title="Clear formatting" onMouseDown={clearFormatting}>
            <Eraser className="h-3.5 w-3.5" />
          </ToolbarButton>
          <span className="mx-0.5 h-5 w-px bg-zinc-200" />
          <ToolbarButton title="Undo (Ctrl+Z)" onMouseDown={() => exec("undo")}>
            <Undo2 className="h-3.5 w-3.5" />
          </ToolbarButton>
          <ToolbarButton title="Redo (Ctrl+Y)" onMouseDown={() => exec("redo")}>
            <Redo2 className="h-3.5 w-3.5" />
          </ToolbarButton>

          {palette ? (
            <div className="absolute left-0 top-9 z-50 w-[248px] rounded-lg border border-zinc-200 bg-white p-2 shadow-xl">
              <div className="mb-1.5 flex flex-wrap gap-1.5">
                {paletteItems.map((item) => (
                  <button
                    key={item.value}
                    type="button"
                    title={item.name}
                    aria-label={`${palette === "text" ? "Text colour" : "Highlight"} ${item.name}`}
                    onMouseDown={(e) => {
                      e.preventDefault();
                      if (palette === "text") applyTextColour(item.value);
                      else applyHighlight(item.value);
                    }}
                    className="h-6 w-6 rounded border border-zinc-300 transition hover:scale-110"
                    style={{ backgroundColor: item.value }}
                  />
                ))}
              </div>
              <div className="mt-1.5 flex items-center justify-between gap-2 border-t border-zinc-100 pt-1.5">
                <label className="flex cursor-pointer items-center gap-1.5 text-xs text-zinc-600 hover:text-zinc-900">
                  <input
                    type="color"
                    className="h-5 w-5 cursor-pointer rounded border border-zinc-300 bg-white p-0"
                    onChange={(e) =>
                      palette === "text" ? applyTextColour(e.target.value) : applyHighlight(e.target.value)
                    }
                  />
                  Custom…
                </label>
                {palette === "highlight" ? (
                  <button
                    type="button"
                    onMouseDown={(e) => {
                      e.preventDefault();
                      applyHighlight(null);
                    }}
                    className="text-xs text-zinc-600 underline hover:text-zinc-900"
                  >
                    Remove highlight
                  </button>
                ) : null}
              </div>
            </div>
          ) : null}
        </div>
      ) : null}
    </div>
  );
}

// ─── RichTextDisplay (preview / read-only rendering) ──────────────────

export function RichTextDisplay({
  value,
  className,
  defaultJustify = false,
}: {
  value: string;
  className?: string;
  /** Field default for paragraphs WITHOUT an explicit alignment — mirrors
   *  the PDF (narrative sections justify, boxed fields left). */
  defaultJustify?: boolean;
}) {
  const segs = useMemo(() => parseRich(value), [value]);
  const paras = useMemo(() => (segs ? groupRichParas(segs) : null), [segs]);
  if (!segs || !paras) {
    // Plain text — render exactly like the previous plain rendering.
    return <span className={`whitespace-pre-wrap ${className ?? ""}`}>{value}</span>;
  }
  // Values without any explicit alignment or list render exactly like before
  // those features existed, so existing reports are unchanged.
  if (!paras.some((p) => p.j !== undefined || p.lb)) {
    return (
      <span className={`whitespace-pre-wrap ${className ?? ""}`}>
        {segs.map((seg, idx) => (
          <RichRunSpan key={idx} seg={seg} />
        ))}
      </span>
    );
  }
  let olCounter = 0;
  return (
    <span className={`whitespace-pre-wrap ${className ?? ""}`}>
      {paras.map((p, idx) => {
        const align =
          p.j === true ? "justify" : p.j === false ? "left" : defaultJustify ? "justify" : "left";
        if (p.lb) {
          olCounter = p.lb === "ol" ? olCounter + 1 : 0;
          const marker = p.lb === "ul" ? "•" : `${olCounter}.`;
          return (
            <span
              key={idx}
              style={{ display: "block", textAlign: align, paddingLeft: "1.25rem", textIndent: "-1.25rem" }}
            >
              <span className="inline-block w-[1.25rem]">{marker}</span>
              {p.segs.map((seg, si) => (
                <RichRunSpan key={si} seg={seg} />
              ))}
            </span>
          );
        }
        return (
          <span key={idx} style={{ display: "block", textAlign: align }}>
            {p.segs.map((seg, si) => (
              <RichRunSpan key={si} seg={seg} />
            ))}
          </span>
        );
      })}
    </span>
  );
}

/** One styled run of the read-only display (shared by both rendering paths). */
function RichRunSpan({ seg }: { seg: RichSeg }) {
  const style: React.CSSProperties = {};
  if (seg.b) style.fontWeight = 700;
  if (seg.i) style.fontStyle = "italic";
  if (seg.u) style.textDecoration = "underline";
  if (seg.c) style.color = seg.c;
  if (seg.h) style.backgroundColor = seg.h;
  if (seg.s) style.fontSize = `${Math.round(seg.s * RICH_BASE_PX)}px`;
  return <span style={style}>{seg.t}</span>;
}
