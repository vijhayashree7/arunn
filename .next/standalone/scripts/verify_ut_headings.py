#!/usr/bin/env python3
"""Verify the UT heading corrections (Pipeline/Vessel/Tank UT forms) by
rendering PDFs directly through gen-worker.ts with synthetic payloads:
  1. Shortened headings: Nom. THK. / Min. THK. / Comp. Type / Comp. ID /
     Sch. — old long headings and (%) must be gone.
  2. One common "Clock Position Readings" band (no unit suffix) over the
     12/3/6/9 columns; consistent capital-O "O'clock" everywhere.
  3. UT drawings heading "UT Drawings" in the PDF TOC (UT types only).
Renders: PIPELINE_THICKNESS (portrait+landscape), VESSEL_UTM (horizontal +
vertical), TANK_UTM, and a PIPELINE_THICKNESS with a linked drawing.
"""
import json
import re as _re
import subprocess
import sys
import tempfile
import os

OUT = "/tmp/render"
WORKER = "src/lib/pdf/gen-worker.ts"
failures = []


def check(label, cond, extra=""):
    print(("PASS  " if cond else "FAIL  ") + label + (f"  [{extra}]" if extra and not cond else ""))
    if not cond:
        failures.append(label)


def render(name, report, measurements=None, linked=None, orientation="portrait"):
    payload = {
        "report": report,
        "measurements": measurements or [],
        "photos": [],
        "linkedDrawings": linked or [],
        "orientation": orientation,
    }
    r = subprocess.run(["bun", WORKER], input=json.dumps(payload).encode(),
                       capture_output=True, timeout=180)
    if r.returncode != 0 or not r.stdout.startswith(b"%PDF"):
        print(f"  !! {name} render failed rc={r.returncode}: {r.stderr.decode()[:300]}")
        return None
    path = f"{OUT}/{name}.pdf"
    open(path, "wb").write(r.stdout)
    txt = subprocess.run(["pdftotext", "-layout", path, "-"],
                         capture_output=True).stdout.decode("utf8", "ignore")
    raw = subprocess.run(["pdftotext", path, "-"],
                         capture_output=True).stdout.decode("utf8", "ignore")
    return txt, raw


# A small white PNG as a fake drawing page.
png = os.path.join(OUT, "ut_drawing_test.png")
subprocess.run(["python3", "-c",
                "from PIL import Image, ImageDraw; "
                "im = Image.new('RGB', (600, 400), 'white'); "
                "d = ImageDraw.Draw(im); d.rectangle([10, 10, 590, 390], outline='black'); "
                "d.text((60, 60), 'TEST DRAWING D-001', fill='black'); im.save('" + png + "')"],
               check=True)

VUTM_ROW = {
    "moc": "Carbon Steel", "componentType": "Shell", "componentId": "S-1",
    "nominalThickness": "10.00", "size": "1", "schedule": "SCH 40",
    "c12": ["8.50"], "c3": ["8.40"], "c6": ["8.30"], "c9": ["8.20"],
    "result": "Accept",
}
TUTM_ROW = dict(VUTM_ROW, componentType="Plate", componentId="P-1")
PIPE_M = {
    "pipeSizeInch": "1", "pipeSchedule": "SCH 40", "nominalThicknessMm": 10.52,
    "componentTypeCode": "ST", "pointNo": "P-1",
    "northMm": 8.50, "eastMm": 8.40, "southMm": 8.30, "westMm": 8.20,
    "observedMinimumMm": 8.20, "findingsComments": "ok",
}

BASE = {
    "reportNumber": "UT-TEST",
    "clientName": "Test Client",
    "location": "Test Yard",
    "inspectorName": "Test Inspector",
    "pipelineDescription": "Test Pipeline",
    "inspectionDate": "2026-12-09",
    "createdAt": "2026-12-09T08:00:00.000Z",
    "client": {"id": "c1", "name": "Test Client", "logoPath": None},
    "plant": {"id": "p1", "name": "Test Plant", "location": "Test Yard"},
}

# ── 1. PIPELINE_THICKNESS portrait ──
txt = render("ut_pipe_portrait", dict(BASE, reportType="PIPELINE_THICKNESS"),
             measurements=[PIPE_M])
if txt is None:
    sys.exit(1)
txt, raw = txt
check("PIPE: 'Clock Position Readings' common band (raw), no unit suffix",
      _re.search(r"Clock\s+Position\s+Readings", raw) and "(mm)" not in raw)
check("PIPE: four 'O'clock' labels (capital O)",
      all(_re.search(rf"{h}\s+O'clock", raw) for h in (12, 3, 6, 9)))
check("PIPE: 'Nom.' + 'THK.' headings", "Nom." in txt and "THK." in txt)
check("PIPE: old 'Nominal Thickness' gone", "Nominal Thickness" not in txt)
check("PIPE: old 'Component Type' gone", "Component Type" not in txt)
check("PIPE: long 'Observed Minimum' heading gone", "Observed Minimum" not in txt)
check("PIPE: 'Sch.' present, full 'Schedule' heading gone",
      "Sch." in txt and not any(ln.strip() == "Schedule" for ln in txt.splitlines()))

# ── 2. PIPELINE_THICKNESS landscape ──
txtL, _rawL = render("ut_pipe_landscape", dict(BASE, reportType="PIPELINE_THICKNESS"),
              measurements=[PIPE_M], orientation="landscape")
check("PIPE-L: clock band fragments present (raw; page header interleaves), no unit suffix",
      _rawL and all(w in _rawL for w in ("Clock", "Position", "Readings")) and "(mm)" not in _rawL)
check("PIPE-L: shortened headings", txtL and "Nominal Thickness" not in txtL and "Component Type" not in txtL)

# ── 3. VESSEL_UTM horizontal ──
txtV, _rawV = render("ut_vessel_h", dict(BASE, reportType="VESSEL_UTM",
                                  vutmShellRows=json.dumps([VUTM_ROW]), vesselOrientation="HORIZONTAL"))
if txtV is not None:
    check("VESSEL-H: 'Clock Position Readings' band (wrap-tolerant, no unit)",
          bool(_re.search(r"Clock\s+Position\s+Readings", txtV)) and "(mm)" not in _rawV)
    check("VESSEL-H: four 'O'clock' labels (capital O)",
          all(_re.search(rf"{h}\s+O'clock", _rawV) for h in (12, 3, 6, 9)))
    check("VESSEL-H: 'Nom. THK.' / 'Min. THK.'", "Nom." in txtV and "Min." in txtV and "THK." in txtV)
    check("VESSEL-H: old long headings gone",
          "Nominal Thickness" not in txtV and "Minimum Thickness" not in txtV and "Component Type" not in txtV)
    check("VESSEL-H: 'Comp. Type' / 'Comp. ID'", "Comp." in txtV and "ID" in txtV)
    _iw, _il = _rawV.find("Wall"), _rawV.find("Loss")
    check("VESSEL-H: Wall Loss without (%)", _iw >= 0 and _il > _iw and "%" not in _rawV[_iw:_il])
    check("VESSEL-H: no stray lowercase 'o'clock'", "o'clock" not in _rawV)
else:
    check("VESSEL-H rendered", False)

# ── 4. VESSEL_UTM vertical (directions) ──
txtVv, _rawVv = render("ut_vessel_v", dict(BASE, reportType="VESSEL_UTM",
                                   vutmShellRows=json.dumps([VUTM_ROW]), vesselOrientation="VERTICAL"))
check("VESSEL-V: 'Direction Readings (mm)' band", txtVv and "Direction Readings (mm)" in txtVv)

# ── 5. TANK_UTM ──
txtT, _rawT = render("ut_tank", dict(BASE, reportType="TANK_UTM", tutmPlateRows=json.dumps([TUTM_ROW])))
if txtT is not None:
    check("TANK: 'Clock Position Readings' band (wrap-tolerant, no unit)",
          bool(_re.search(r"Clock\s+Position\s+Readings", txtT)) and "(mm)" not in _rawT)
    check("TANK: four 'O'clock' labels (capital O; first label wraps in extraction)",
          _rawT.count("O'clock") >= 4 and "o'clock" not in _rawT)
    check("TANK: 'Sch.' heading, no full 'Schedule'", "Sch." in txtT and not any(ln.strip() == "Schedule" for ln in txtT.splitlines()))
    check("TANK: 'Nom. THK.' / 'Min. THK.'", "THK." in txtT and "Nominal Thickness" not in txtT and "Minimum Thickness" not in txtT)
    check("TANK: 'Comp. Type' / 'Comp. ID'", "Comp." in txtT)
    _iw, _il = _rawT.find("Wall"), _rawT.find("Loss")
    check("TANK: Wall Loss without (%)", _iw >= 0 and _il > _iw and "%" not in _rawT[_iw:_il])
else:
    check("TANK rendered", False)

# ── 6. UT Drawings heading (TOC) ──
txtD, _rawD = render("ut_pipe_drawings", dict(BASE, reportType="PIPELINE_THICKNESS"),
              measurements=[PIPE_M],
              linked=[{"title": "D-001 Iso", "drawingNumber": "D-001", "drawingType": "Isometric",
                       "fileName": "ut_drawing_test.png", "filePath": png}])
check("PIPE+drawings: 'UT Drawings' TOC entry", txtD and "UT Drawings" in txtD, "missing")

print()
if failures:
    print("RESULT: FAIL —", len(failures))
    for f in failures:
        print("  -", f)
    sys.exit(1)
print("RESULT: PASS")
