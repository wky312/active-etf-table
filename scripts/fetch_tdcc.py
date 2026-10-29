"""抓集保 TDCC 股權分散表，存主動式 ETF 的受益人數與 1000 張以上佔比。

來源每週只回最新一週。持股分級 15 = 1000 張以上；17 = 合計（人數 = 受益人數）。
（00980A 實測 71,314 人 / 17.63%，與 Excel 一致。）

用法：python scripts/fetch_tdcc.py [--dry-run]
"""
from __future__ import annotations

import csv
import io
import sys

from common import ACTIVE_RE, public_get, to_num, upsert

URL = "https://smart.tdcc.com.tw/opendata/getOD.ashx?id=1-5"


def parse(text: str) -> list[dict]:
    per: dict[str, dict] = {}
    for r in csv.reader(io.StringIO(text)):
        if len(r) < 6 or not r[0].strip().isdigit():
            continue
        d, t, lvl = r[0].strip(), r[1].strip().upper(), r[2].strip()
        if not ACTIVE_RE.match(t) or lvl not in ("15", "17"):
            continue
        rec = per.setdefault(t, {"ticker": t, "date": f"{d[:4]}-{d[4:6]}-{d[6:8]}", "src": "tdcc"})
        if lvl == "17":
            rec["holders"] = int(to_num(r[3]) or 0)
            rec["total_shares"] = int(to_num(r[4]) or 0)
        else:
            rec["big_holder_pct"] = to_num(r[5])
    return [v for v in per.values() if "holders" in v]


def main() -> int:
    dry = "--dry-run" in sys.argv
    text = public_get(URL).content.decode("utf-8-sig", errors="replace")
    rows = parse(text)
    if len(rows) < 30:
        print(f"ERROR: only {len(rows)} active ETFs parsed", file=sys.stderr)
        return 1
    n = upsert("etf_holders_weekly", rows, "ticker,date", dry)
    print(f"etf_holders_weekly: {n} rows, date={rows[0]['date']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
