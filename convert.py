import openpyxl, warnings, json, datetime, sys, os
warnings.filterwarnings("ignore")
SRC = sys.argv[1] if len(sys.argv) > 1 else r"C:\Users\WKY\Downloads\主動式ETF總表1151027.xlsm"
wb = openpyxl.load_workbook(SRC, data_only=True)
ws = wb["主動式ETF"]
rows = list(ws.iter_rows(min_row=1, max_row=ws.max_row, values_only=True))

def clean(v):
    if isinstance(v, (datetime.datetime, datetime.date)):
        return v.strftime("%Y-%m-%d")
    if isinstance(v, str):
        v = v.strip()
        return None if v in ("", "-") else v
    return v

# 合併儲存格(股債別/大類別/子類別)往下填滿
merged = {}
for rng in ws.merged_cells.ranges:
    if rng.min_col in (3, 4, 5):
        merged[(rng.min_row, rng.min_col)] = (rng.max_row, ws.cell(rng.min_row, rng.min_col).value)

hdr = rows[1]
cols = []
for i, h in enumerate(hdr):
    label = {0: "基金全名", 1: "簡稱"}.get(i) or clean(h)
    if isinstance(label, str):
        label = " ".join(label.split())
    cols.append({"i": i, "label": label if label is not None else f"col{i}"})

def fill(r, c):  # r,c 皆 1-based
    for (r0, c0), (r1, v) in merged.items():
        if c0 == c and r0 <= r <= r1:
            return v
    return ws.cell(r, c).value

etfs, bench = [], []
for ri in range(3, ws.max_row + 1):
    row = rows[ri - 1]
    if not row or all(x is None for x in row):
        continue
    rec = {c["i"]: clean(row[c["i"]]) for c in cols if c["i"] < len(row)}
    for ci in (3, 4, 5):
        rec[ci - 1] = clean(fill(ri, ci))
    (bench if ri <= 5 else etfs).append(rec)

# 整欄皆空(例如2025YTD、尾端兩個日期欄)的不輸出
cols = [c for c in cols if c["i"] != 4 and any(e.get(c["i"]) is not None for e in etfs + bench)]
out = {"asof": os.path.basename(SRC), "columns": cols, "etfs": etfs, "bench": bench}
open("data.js", "w", encoding="utf-8").write("window.DATA=" + json.dumps(out, ensure_ascii=False) + ";")
print(len(cols), "cols", len(etfs), "etfs", len(bench), "bench")
print("dropped empty cols; kept idx:", [c["i"] for c in cols][-3:])
