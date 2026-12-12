#!/usr/bin/env python3
"""Round-4 MPT overhaul — data layer: prisma schema, API routes, form plumbing.

Adds Type of Instrument / Type of Magnetization to all three MPT field sets
(mpt*, vmpt*, tmpt*) and the Make / Product split for the piping MPT
consumables (mpt*). Lot Number / Expiry Date DB columns are KEPT for legacy
rows but dropped from the UI and PDF (separate script).
"""
import re, sys

FORM = "src/components/views/pipeline-report-form-view.tsx"
POST = "src/app/api/pipeline-inspections/route.ts"
PUT = "src/app/api/pipeline-inspections/[id]/route.ts"
SCHEMA = "prisma/schema.prisma"

def patch(path, replacements, label):
    s = open(path).read()
    for i, (old, new) in enumerate(replacements):
        if old not in s:
            print(f"[{label}] MISSING anchor #{i}: {old[:80]!r}")
            sys.exit(1)
        if s.count(old) != 1:
            print(f"[{label}] anchor #{i} not unique ({s.count(old)}x): {old[:80]!r}")
            sys.exit(1)
        s = s.replace(old, new)
    open(path, "w").write(s)
    print(f"[{label}] {len(replacements)} edits applied")

# ─── 1. Prisma schema ──────────────────────────────────────────────
schema_edits = [
    # Piping MPT: instrument type + magnetization after the serial-no field
    (
        "  mptInstrumentSerialNo             String? // Type of Instrument / SI.No\n",
        "  mptInstrumentSerialNo             String? // Instrument Serial No.\n"
        "  mptTypeOfInstrument               String? // Type of Instrument (Electromagnetic Yoke / Permanent Magnet Yoke / Magnetic Prod)\n"
        "  mptTypeOfMagnetization            String? // Type of Magnetization (AC / DC / HWDC / Permanent Magnet)\n",
    ),
    # Piping MPT: consumable Make / Product split after the legacy single fields
    (
        "  mptWetParticleIronInk             String? // Wet Particle Iron Ink (consumable)\n",
        "  mptWetParticleIronInk             String? // Wet Particle Iron Ink (consumable, legacy single text)\n"
        "  mptWhiteContrastMake              String? // White Contrast — Make\n"
        "  mptWhiteContrastProduct           String? // White Contrast — Product / Description\n"
        "  mptInkMake                        String? // Wet Magnetic Particle Ink / Suspension — Make\n"
        "  mptInkProduct                     String? // Wet Magnetic Particle Ink / Suspension — Product / Description\n",
    ),
    # Vessel MPT: instrument type + magnetization after the ink expiry column
    (
        "  vmptInkExpiry             String?  // Wet Particle Iron Ink — Expiry Date\n",
        "  vmptInkExpiry             String?  // Wet Particle Iron Ink — Expiry Date (legacy)\n"
        "  vmptTypeOfInstrument      String?  // Type of Instrument (Electromagnetic Yoke / Permanent Magnet Yoke / Magnetic Prod)\n"
        "  vmptTypeOfMagnetization   String?  // Type of Magnetization (AC / DC / HWDC / Permanent Magnet)\n",
    ),
    # Tank MPT: instrument type + magnetization after the serial-no field
    (
        "  tmptInstrumentSerialNo     String?\n",
        "  tmptInstrumentSerialNo     String?\n"
        "  tmptTypeOfInstrument       String?\n"
        "  tmptTypeOfMagnetization    String?\n",
    ),
]
patch(SCHEMA, schema_edits, "schema")

# ─── 2. API POST route ─────────────────────────────────────────────
def post_map(field):
    return f"      {field}: body.{field}?.trim() || null,\n"

post_edits = [
    (
        "      mptInstrumentSerialNo: body.mptInstrumentSerialNo?.trim() || null,\n",
        "      mptInstrumentSerialNo: body.mptInstrumentSerialNo?.trim() || null,\n"
        + post_map("mptTypeOfInstrument")
        + post_map("mptTypeOfMagnetization"),
    ),
    (
        "      mptWetParticleIronInk: body.mptWetParticleIronInk?.trim() || null,\n",
        "      mptWetParticleIronInk: body.mptWetParticleIronInk?.trim() || null,\n"
        + post_map("mptWhiteContrastMake")
        + post_map("mptWhiteContrastProduct")
        + post_map("mptInkMake")
        + post_map("mptInkProduct"),
    ),
    (
        "      tmptInstrumentSerialNo: body.tmptInstrumentSerialNo?.trim() || null,\n",
        "      tmptInstrumentSerialNo: body.tmptInstrumentSerialNo?.trim() || null,\n"
        + post_map("tmptTypeOfInstrument")
        + post_map("tmptTypeOfMagnetization"),
    ),
]
# vmpt POST anchor (same pattern as the other vmpt consumable maps)
s = open(POST).read()
m = re.search(r"^      vmptInkExpiry: body\.vmptInkExpiry\?\.trim\(\) \|\| null,\n", s, re.M)
if m:
    post_edits.append((m.group(0), m.group(0)
        + post_map("vmptTypeOfInstrument")
        + post_map("vmptTypeOfMagnetization")))
patch(POST, post_edits, "POST")

# ─── 3. API PUT route ──────────────────────────────────────────────
def put_map(field):
    return (f"      {field}: body.{field} !== undefined ? (body.{field}?.trim() || null) : existing.{field},\n")

put_edits = [
    (
        "      mptInstrumentSerialNo: body.mptInstrumentSerialNo !== undefined ? (body.mptInstrumentSerialNo?.trim() || null) : existing.mptInstrumentSerialNo,\n",
        "      mptInstrumentSerialNo: body.mptInstrumentSerialNo !== undefined ? (body.mptInstrumentSerialNo?.trim() || null) : existing.mptInstrumentSerialNo,\n"
        + put_map("mptTypeOfInstrument")
        + put_map("mptTypeOfMagnetization"),
    ),
    (
        "      mptWetParticleIronInk: body.mptWetParticleIronInk !== undefined ? (body.mptWetParticleIronInk?.trim() || null) : existing.mptWetParticleIronInk,\n",
        "      mptWetParticleIronInk: body.mptWetParticleIronInk !== undefined ? (body.mptWetParticleIronInk?.trim() || null) : existing.mptWetParticleIronInk,\n"
        + put_map("mptWhiteContrastMake")
        + put_map("mptWhiteContrastProduct")
        + put_map("mptInkMake")
        + put_map("mptInkProduct"),
    ),
    (
        "      tmptInstrumentSerialNo: body.tmptInstrumentSerialNo !== undefined ? (body.tmptInstrumentSerialNo?.trim() || null) : existing.tmptInstrumentSerialNo,\n",
        "      tmptInstrumentSerialNo: body.tmptInstrumentSerialNo !== undefined ? (body.tmptInstrumentSerialNo?.trim() || null) : existing.tmptInstrumentSerialNo,\n"
        + put_map("tmptTypeOfInstrument")
        + put_map("tmptTypeOfMagnetization"),
    ),
]
s = open(PUT).read()
m = re.search(r"^      vmptInkExpiry: body\.vmptInkExpiry !== undefined \? \(body\.vmptInkExpiry\?\.trim\(\) \|\| null\) : existing\.vmptInkExpiry,\n", s)
if m:
    put_edits.append((m.group(0), m.group(0)
        + put_map("vmptTypeOfInstrument")
        + put_map("vmptTypeOfMagnetization")))
patch(PUT, put_edits, "PUT")

# ─── 4. Form plumbing: interface + defaults + edit-load ────────────
def form_triple(anchor, fields, indent="  "):
    """Anchor appears in interface (a: string), defaults (a: ""), load (a: r.a ?? "")."""
    return [
        (f"{indent}{anchor}: string;\n",
         f"{indent}{anchor}: string;\n"
         + "".join(f"{indent}{f}: string;\n" for f in fields)),
        (f"{indent}{anchor}: \"\",\n",
         f"{indent}{anchor}: \"\",\n"
         + "".join(f"{indent}{f}: \"\",\n" for f in fields)),
        (f"{indent}{anchor}: r.{anchor} ?? \"\",\n",
         f"{indent}{anchor}: r.{anchor} ?? \"\",\n"
         + "".join(f"{indent}{f}: r.{f} ?? \"\",\n" for f in fields)),
    ]

form_edits = []
form_edits += form_triple("mptInstrumentSerialNo", ["mptTypeOfInstrument", "mptTypeOfMagnetization"])
form_edits += form_triple("mptWetParticleIronInk", ["mptWhiteContrastMake", "mptWhiteContrastProduct", "mptInkMake", "mptInkProduct"])
form_edits += form_triple("vmptInkExpiry", ["vmptTypeOfInstrument", "vmptTypeOfMagnetization"])
form_edits += form_triple("tmptInkExpiry", ["tmptTypeOfInstrument", "tmptTypeOfMagnetization"])
patch(FORM, form_edits, "form-plumbing")

print("ALL DATA-LAYER PATCHES OK")
