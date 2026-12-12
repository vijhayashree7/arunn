import openpyxl
wb = openpyxl.load_workbook('/home/z/my-project/upload/RLA Calculation.xlsx', data_only=False)
wbv = openpyxl.load_workbook('/home/z/my-project/upload/RLA Calculation.xlsx', data_only=True)
out = []
for ws in wb.worksheets:
    wsv = wbv[ws.title]
    out.append(f"\n{'='*80}\nSHEET: {ws.title}\n{'='*80}")
    for row in ws.iter_rows():
        for c in row:
            if c.value is not None:
                v = wsv.cell(row=c.row, column=c.column).value
                coord = c.coordinate
                if str(c.value).startswith('='):
                    out.append(f"{coord}: FORMULA {c.value}  => {v}")
                else:
                    out.append(f"{coord}: {c.value!r}")
text = '\n'.join(out)
open('/home/z/my-project/scripts/xlsx_dump.txt','w').write(text)
print("chars:", len(text))
print(text[:1500])
