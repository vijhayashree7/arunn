#!/usr/bin/env python3
"""Generate the RFET API routes from the ECT routes.

RFET is a front-page-only module for now, so the transformation is:
- ect → rfet (model, relation names, route entity labels, audit messages)
- ECT form helpers → RFET form helpers
- photo categories reduced to the minimal front-page set
  (PRIMARY + SIGN_*) — no ECT-specific pools are copied.
"""
import re
from pathlib import Path

SRC = Path("/home/z/my-project/src/app/api/ect")
DST = Path("/home/z/my-project/src/app/api/rfet")

# (old, new) applied in order to every file
COMMON = [
    ("ECT (Eddy Current Testing)", "RFET (Remote Field Electromagnetic Testing)"),
    ("Seventh main report module. Lives in its own table (EctInspection), fully\n// independent from PipelineInspection (Piping / Vessel / Tank),\n// MetroInspection, RlaAssessment, VbtInspection and RfetInspection — none\n// of those are touched.",
     "Eighth module entry — FRONT PAGE + NAVIGATION ONLY for now (the RFET\n// technical specification is pending the client's reference document).\n// Lives in its own table (RfetInspection), fully independent from\n// PipelineInspection, MetroInspection, RlaAssessment, VbtInspection and\n// EctInspection — none of those are touched, and nothing ECT-specific is\n// copied here."),
    ("EctInspection", "RfetInspection"),
    ("ectInspection", "rfetInspection"),
    ("EctPhoto", "RfetPhoto"),
    ("ECT_TYPES", "RFET_TYPES"),
    ("defaultEctFormState", "defaultRfetFormState"),
    ("normalizeEctFormState", "normalizeRfetFormState"),
    ("@/lib/ect-form", "@/lib/rfet-form"),
    ("generateEctReportPdf", "generateRfetReportPdf"),
    ("@/lib/pdf/ect-report", "@/lib/pdf/rfet-report"),
    ("ect_ECT_", "rfet_RFET_"),
    ("[ECT PDF]", "[RFET PDF]"),
    ("ECT report", "RFET report"),
    ("ECT image", "RFET image"),
    ("an ECT report", "an RFET report"),
    ("an ECT report", "an RFET report"),
]

PHOTO_BLOCK_OLD = '''const PHOTO_CATEGORIES = [
  "PRIMARY",
  "TUBESHEET",
  "TUBE_LAYOUT",
  "CALIBRATION_RESULT",
  "INSTRUMENT",
  "CERT_ECT_L3",
  "CERT_ECT_L2",
  "CERT_ECT_INSTRUMENT",
  "SIGN_PREPARED",
  "SIGN_REVIEWED",
  "SIGN_APPROVED",
] as const;'''
PHOTO_BLOCK_NEW = '''const PHOTO_CATEGORIES = [
  "PRIMARY",
  "SIGN_PREPARED",
  "SIGN_REVIEWED",
  "SIGN_APPROVED",
] as const;'''

PHOTO_DOC_OLD = '''// ─── RFET report photos: list + upload ───
// One endpoint for every RFET image pool, keyed by category:
//   PRIMARY            — front-page inspection photograph (single; re-upload
//                        replaces — the standard front-page photo slot)
//   TUBESHEET          — tube sheet photographs (gallery, unlimited; one
//                        photograph per PDF page in the report)
//   TUBE_LAYOUT        — tube layout & tube-by-tube results image (single,
//                        full PDF page)
//   CALIBRATION_RESULT — calibration tube results image (single, half page)
//   INSTRUMENT         — instrument image shown in the Instrument Used table
//                        (single; replaces)
//   CERT_ECT_L3        — ASNT NDT – ECT Level-3 certificates (gallery)
//   CERT_ECT_L2        — ECT Level-2 certificates (gallery)
//   CERT_ECT_INSTRUMENT— ECT instrument calibration certificates (gallery)
//   SIGN_PREPARED / SIGN_REVIEWED / SIGN_APPROVED — cover signature scans
//                        (single each; re-upload replaces)'''
PHOTO_DOC_NEW = '''// ─── RFET report photos: list + upload ───
// Minimal front-page pools only (the RFET technical sections are pending):
//   PRIMARY            — front-page inspection photograph (single; re-upload
//                        replaces — the standard front-page photo slot)
//   SIGN_PREPARED / SIGN_REVIEWED / SIGN_APPROVED — cover signature scans
//                        (single each; re-upload replaces)
// No ECT-specific image pools are copied into RFET.'''

SINGLE_OLD = '''  const singleImageCategories: string[] = [
    "PRIMARY", "TUBE_LAYOUT", "CALIBRATION_RESULT", "INSTRUMENT",
    "SIGN_PREPARED", "SIGN_REVIEWED", "SIGN_APPROVED",
  ];'''
SINGLE_NEW = '''  const singleImageCategories: string[] = [
    "PRIMARY", "SIGN_PREPARED", "SIGN_REVIEWED", "SIGN_APPROVED",
  ];'''

DEFAULT_CAT_OLD = ': "TUBESHEET";'
DEFAULT_CAT_NEW = ': "PRIMARY";'

GALLERY_COMMENT_OLD = "// Optional ?category= filter (default: the TUBESHEET gallery pool)."
GALLERY_COMMENT_NEW = "// Optional ?category= filter (default: the PRIMARY pool)."


def transform(text: str, path: Path) -> str:
    for old, new in COMMON:
        text = text.replace(old, new)
    if path.name == "route.ts" and "photos" in str(path.parent.parent.name):
        pass  # top-level photos dir handled below
    return text


def main() -> None:
    copied = 0
    for src_file in SRC.rglob("*.ts"):
        rel = src_file.relative_to(SRC)
        text = src_file.read_text()
        for old, new in COMMON:
            text = text.replace(old, new)
        if len(rel.parts) >= 2 and rel.parts[-2] == "photos" and rel.name == "route.ts":
            text = text.replace(PHOTO_DOC_OLD, PHOTO_DOC_NEW)
            text = text.replace(PHOTO_BLOCK_OLD, PHOTO_BLOCK_NEW)
            text = text.replace(SINGLE_OLD, SINGLE_NEW)
            text = text.replace(DEFAULT_CAT_OLD, DEFAULT_CAT_NEW)
            text = text.replace(GALLERY_COMMENT_OLD, GALLERY_COMMENT_NEW)
        # sanity: no ECT-specific identifiers may survive in RFET routes
        for banned in ("TUBESHEET", "CERT_ECT", "EctInspection", "ectInspection", "ect-report", "EctPhoto"):
            assert banned not in text, f"{rel}: banned token {banned} survived"
        out = DST / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text)
        copied += 1
        print(f"  {rel}")
    print(f"RFET routes written: {copied}")


if __name__ == "__main__":
    main()
