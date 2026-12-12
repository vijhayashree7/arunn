#!/usr/bin/env python3
"""Dump every non-empty cell of the RLA Calculation workbook: formula + cached value.
Also audit for broken references (#REF!) and cross-sheet links."""
import openpyxl

SRC = "/home/z/my-project/upload/RLA Calculation.xlsx"
wbf = openpyxl.load_workbook(SRC, data_only=False)
wbv = openpyxl.load_workbook(SRC, data_only=True)

for name in wbf.sheetnames:
    wsf, wsv = wbf[name], wbv[name]
    print(f"\n{'='*20} SHEET: {name} {'='*20}")
    n_ref = 0
    for row in wsf.iter_rows():
        for c in row:
            if c.value is None:
                continue
            v = wsv[c.coordinate].value
            f = c.value
            if isinstance(f, str) and f.startswith("="):
                if "#REF" in f:
                    n_ref += 1
                vs = "" if v is None else f"  ⇒ {v!r}"
                print(f"  {c.coordinate}: {f}{vs}")
            else:
                print(f"  {c.coordinate}: {f!r}")
    if n_ref:
        print(f"  !! {n_ref} formulas contain #REF!")
