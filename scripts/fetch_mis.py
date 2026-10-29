"""抓 TWSE MIS ETF 彙總檔，把主動式 ETF 當日快照存進 etf_daily。

來源 all_etf.txt 只有即時快照（無歷史），所以每天要存一份。
欄位：a代號 b名稱 c發行單位數(單位) d與前日差異數 e預估淨值 f成交價 g折溢價% h前日淨值 i日期 j時間
同一天重跑會覆蓋（PK ticker,date），所以收盤後那次會是最終值。

用法：python scripts/fetch_mis.py [--dry-run]
"""
from __future__ import annotations

import sys

from common import ACTIVE_RE, public_get, to_num, upsert

URL = "https://mis.twse.com.tw/stock/data/all_etf.txt"
REFERER = "https://mis.twse.com.tw/stock/etf.jsp"


def norm_date(i) -> str | None:
    s = str(i or "").strip()
    return f"{s[:4]}-{s[4:6]}-{s[6:8]}" if len(s) == 8 and s.isdigit() else None


def parse(payload: dict) -> list[dict]:
    rows: dict[str, dict] = {}
    for grp in payload.get("a1") or []:
        for e in grp.get("msgArray") or []:
            t = str(e.get("a") or "").strip().upper()
            d = norm_date(e.get("i"))
            if not ACTIVE_RE.match(t) or not d:
                continue
            units = to_num(e.get("c"))
            rows[t] = {
                "ticker": t,
                "date": d,
                "name": e.get("b"),
                "units": int(units) if units is not None else None,
                "units_diff": int(to_num(e.get("d"))) if to_num(e.get("d")) is not None else None,
                "nav_est": to_num(e.get("e")),
                "close": to_num(e.get("f")),
                "premium_pct": to_num(e.get("g")),
                "nav_prev": to_num(e.get("h")),
                "snap_time": str(e.get("j") or "")[:8] or None,
                "src": "twse_mis",
            }
    return list(rows.values())


def main() -> int:
    dry = "--dry-run" in sys.argv
    rows = parse(public_get(URL, REFERER).json())
    if len(rows) < 30:  # 正常 42 檔；太少代表格式變了或來源異常，不要寫進去
        print(f"ERROR: only {len(rows)} active ETFs parsed", file=sys.stderr)
        return 1
    n = upsert("etf_daily", rows, "ticker,date", dry)
    print(f"etf_daily: {n} rows, date={rows[0]['date']}, snap={rows[0]['snap_time']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
