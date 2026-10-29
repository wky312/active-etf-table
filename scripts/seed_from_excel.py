"""把 Excel 的累計值當起點匯入（讀 convert.py 產出的 data.js，不需要 Excel 檔）。

Excel 製作日 = 2026-10-27（其「前日申貖」等於當日 MIS 的 d、發行單位數等於當日 MIS 的 c）：
  1. etf_seed            ：單位數、規模、週(10/19~10/23)/MTD/YTD 累計起點
  2. etf_daily (10/27)   ：由 Excel 欄位還原當日快照（src='excel_seed'）
  3. etf_holders_weekly  ：由週增減/MTD/YTD 人數反推的基準日人數（src='excel_seed'）
  4. etf_daily (10/28)   ：MIS 沒有那天的快照，用 10/27 單位數與 10/29 的 c、d 還原（src='reconstructed'）

用法：python scripts/seed_from_excel.py [--dry-run]   （冪等，可重跑）
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from common import select, upsert

AS_OF = "2026-10-27"
NEXT_DAY, MIS_DAY = "2026-10-28", "2026-10-29"
WK_LABEL = "2026-10-19~2026-10-23"
# 受益人數基準日（Excel 標題：週增減 10/8~10/22、MTD 9/18~10/22、YTD 2025/10/17~2026/10/22）
HOLDER_BASES = [("2026-10-08", 19), ("2026-09-18", 20), ("2025-10-17", 21)]


def load() -> list[dict]:
    txt = (Path(__file__).resolve().parent.parent / "data.js").read_text(encoding="utf-8")
    return json.loads(txt[len("window.DATA="):].rstrip(";"))["etfs"]


def num(e, i):
    v = e.get(str(i))
    return v if isinstance(v, (int, float)) else None


def build(etfs: list[dict]):
    seed, daily, holders = [], [], []
    for e in etfs:
        t = str(e["5"])[:6]
        units = int(round(num(e, 22) * 1000)) if num(e, 22) is not None else None
        nav = num(e, 26)
        seed.append({
            "ticker": t, "as_of": AS_OF, "units": units, "scale_yi": num(e, 16),
            "wk_label": WK_LABEL, "wk_basket": num(e, 9), "wk_amt_yi": num(e, 10),
            "mtd_basket": num(e, 11), "mtd_amt_yi": num(e, 12), "mtd_scale_chg_yi": num(e, 13),
            "ytd_basket": num(e, 14), "ytd_scale_chg_yi": num(e, 15),
        })
        amt = num(e, 8) or 0
        diff = int(round(amt * 1e8 / nav / 1000) * 1000) if nav and amt else 0
        prem = num(e, 27)
        daily.append({
            "ticker": t, "date": AS_OF, "name": e.get("1"), "units": units, "units_diff": diff,
            "nav_prev": nav, "close": num(e, 25),
            "premium_pct": round(prem * 100, 4) if prem is not None else None,
            "src": "excel_seed",
        })
        now = num(e, 18)
        for base_date, idx in HOLDER_BASES:
            chg = num(e, idx)
            if now is not None and chg is not None and now - chg > 0:
                holders.append({"ticker": t, "date": base_date, "holders": int(now - chg), "src": "excel_seed"})
    return seed, daily, holders


def reconstruct(daily_seed: list[dict]) -> list[dict]:
    """10/28 單位數 = 10/29 的 c − 10/29 的 d；10/28 差異 = 與 10/27 單位數之差。
    淨值暫用 10/29 快照的前日淨值(=10/28 淨值)，與 Excel 的「d × 當日快照 h」慣例差一天，誤差極小。"""
    base = {r["ticker"]: r for r in daily_seed}
    out = []
    for r in select("etf_daily", f"date=eq.{MIS_DAY}&select=ticker,units,units_diff,nav_prev"):
        b = base.get(r["ticker"])
        if not b or r["units"] is None or r["units_diff"] is None or b["units"] is None:
            continue
        u28 = r["units"] - r["units_diff"]
        out.append({"ticker": r["ticker"], "date": NEXT_DAY, "units": u28, "units_diff": u28 - b["units"],
                    "nav_prev": r["nav_prev"], "src": "reconstructed"})
    return out


def main() -> int:
    dry = "--dry-run" in sys.argv
    seed, daily, holders = build(load())
    upsert("etf_seed", seed, "ticker", dry)
    upsert("etf_daily", daily, "ticker,date", dry)
    upsert("etf_holders_weekly", holders, "ticker,date", dry)
    if not dry:
        rec = reconstruct(daily)
        upsert("etf_daily", rec, "ticker,date")
        print(f"seed={len(seed)} daily(10/27)={len(daily)} holders_base={len(holders)} reconstructed(10/28)={len(rec)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
