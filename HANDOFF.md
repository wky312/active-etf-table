# HANDOFF（換機接續用）

最後更新：2026-10-29

## 目標
1. 把 Excel「主動式ETF」sheet 做成網頁（**已完成本機預覽版**）。
2. 上架 Vercel，**公開網站**（repo 為 private）。
3. 改成每日自動更新，歷史資料存在**現有 twActiveETFs Supabase**（project ref `oiquoamqiqxwnuefmxpo`，2026-10-27 用量 169 MB，holding 46 MB / price 14 MB）。

## 目前進度
- `convert.py`：讀 xlsm 的「主動式ETF」sheet → `data.js`（`window.DATA`）。第 3–5 列是三個基準指數（加權／台灣50／高股息報酬指數），第 6 列起是 42 檔 ETF。股債別／大類別的合併儲存格已往下填滿。
- `index.html`：表格、排序、搜尋、股債別篩選、9 個欄位群組開關（「月報酬」預設收起）、基金名稱欄凍結、漲紅跌綠（台灣慣例）、深色模式。
- 欄位索引沿用 Excel 欄序（0 起算）：0 基金全名、1 簡稱、2 股債別、3 大類別、5 基金名稱、6 掛牌日、7–16 申贖/規模、17–24 集保/受益人數、25–30 價格/折溢價/成交量、31–37 配息、38–43 區間報酬、44–62 月報酬、63–68 持股結構、69–71 週轉率。4（子類別）已刪除。
- 已知：Excel 欄 35 的標題寫死「本月(6月)」，網頁照抄未改。

- **2026-10-29 自動更新管線已上線**：Supabase（twActiveETFs 共用，ref oiquoamqiqxwnuefmxpo）已建 `etf_daily`、`etf_holders_weekly`（RLS：anon 只讀；SQL 見 `supabase/migrations/0001_etf_tables.sql`，因 `apply_migration` 回「Invalid or expired requestState」，是用 `execute_sql` 套的，所以不在 Supabase migration 歷史裡）。GitHub secrets 已設 `SUPABASE_URL`、`SUPABASE_SERVICE_KEY`。Actions：`daily_mis.yml`（平日 UTC 10:30=台北 18:30）、`weekly_tdcc.yml`（週六 UTC 02:00）；兩者皆已手動 dispatch 成功，各寫入 42 筆（00980A 單位數／受益人數／1000張佔比與 Excel 對得上）。`scripts/` 的 TLS 為「先正常驗證，失敗才只放寬 X509_STRICT」，不關驗證。pytest 4 項通過。

- **2026-10-29 起點資料已匯入**（`scripts/seed_from_excel.py`，冪等，讀 `data.js`；表 `etf_seed` 見 `supabase/migrations/0002_etf_seed.sql`）：
  - `etf_seed`（42 檔，as_of=2026-10-27）：單位數、規模、週(10/19~10/23)／MTD／YTD 申貖起點與規模變動。
  - `etf_daily` 10/27（src=`excel_seed`，由 Excel 欄位還原）、10/28（src=`reconstructed`：10/29 的 c−d 減 10/27 單位數；淨值暫用 10/29 快照的前日淨值）。42 筆差異全為 50 萬單位整數倍，通過檢查。
  - `etf_holders_weekly` 基準人數 91 筆（src=`excel_seed`；日期 2026-10-08／09-18／2025-10-17，由 Excel 的週增減／MTD／YTD 反推）。
  - **已確認的語意**：Excel「前日申貖」=MIS 的 d（與前日差異），Excel 發行單位數=MIS 的 c（c 已含當日 d）；申貖金額=Σ 各日 d×當日快照的 h；規模=單位數×前日淨值；「MTD/YTD 規模」是規模**變動量**（不是申貖金額，Excel 沒有 YTD 申貖億）。
  - **已知缺口**：本週(10/26~10/30)缺 10/26 那天（Excel 只有 10/19~10/23 週合計與 10/27 前日，沒有 10/26 單日），下週起完整。Excel 對當月新上市者的 MTD 規模變動為 0，沿用。
  - **待辦**：今晚 18:30 排程寫入 10/29 最終快照後，重跑一次 `seed_from_excel.py` 以更新 10/28 還原值。
  - **建表工具**：Supabase MCP 的寫入工具（`apply_migration`／`execute_sql`）時常回「Invalid or expired requestState」；改用 twActiveETFs 的 `.env.local` 裡的 `DATABASE_URL`（session pooler）經 psycopg 執行 SQL 可行。

## 已驗證的資料源（2026-10-27 實測）

**TWSE MIS ETF 彙總檔** `https://mis.twse.com.tw/stock/data/all_etf.txt`（Referer `https://mis.twse.com.tw/stock/etf.jsp`）
- 42/42 檔都有，含債券型（D 結尾）。結構：`{"a1":[{"refURL":..., "msgArray":[{...}]}]}`，每家投信一組。
- 欄位：`a`代號 `b`名稱 `c`發行單位數(單位，÷1000=張) `d`與前日差異數 `e`預估淨值 `f`成交價 `g`折溢價% `h`前日淨值 `i`日期 `j`時間。型別混雜（字串／數字／帶逗號），要正規化。
- `h` 與 Excel 淨值一致；`c` 有 36 檔與 Excel（10/22）發行單位數相同，6 檔不同（00983A、00409A、00412A、00983D、00986D、00981D）疑為近日申贖，**未逐筆驗證**。
- **只有即時快照、無歷史** → 必須每天存快照才算得出週／MTD／YTD 申贖。

**TDCC 集保** `https://opendata.tdcc.com.tw/getOD.ashx?id=1-5`（smart.tdcc.com.tw 2026-11 起海外 IP 連不到，僅作備援）（CSV，utf-8-sig）
- 欄位：資料日期、證券代號、持股分級、人數、股數、占集保庫存數比例%。分級 15 = 1000 張以上佔比、17 = 合計（人數即受益人數）。
- 00980A 實測 71,314 人、17.63%，與 Excel 完全一致。每週只回最新一週 → 要每週存。

**單家投信 API（備援，不需要）**：野村／群益／摩根／復華有單位數+淨值，統一有淨資產，兆豐／富邦／台新在 HTML；第一金／國泰接口只回持股。參考 `C:\Users\WKY\CLAUDE\twActiveETFs\scripts\issuers\sources.py`。

**其他可用**：TWSE `MI_INDEX`、TPEX `dailyQuotes`（收盤價／成交量，見 `tw-market-data` skill）。TLS 眉角：先 verify，遇 SSLError 才對**唯讀公開端點**退 verify=False。

## 換週規則（台北時間）
- 週一 18:00 前：顯示**上一週**（例：10/19~10/23）。
- 週一 18:00 起：顯示**本週累計**（例：10/26~10/30，只有已發生的天數）。
- 週末：顯示剛結束的那一週，直到下週一 18:00。
- MTD／YTD／受益人數的日期標題用同一套規則自動產生（Excel 現在是手動改）。

## 待辦（依序）
1. **收盤後驗證** all_etf.txt（10/29 上午 10:25 看過：`i`=當日、`c` 已逐日更新，如 00980A 10/27→10/29 為 773,730,000→777,230,000；但 `c` 究竟含不含當日預計申贖 `d` 要收盤後才能判定）：18:00 後 `c`/`h` 是否為當日最終值、檔案是否仍有資料；並重對那 6 檔單位數差異。
2. 部署 Vercel 靜態版（若要先上，頁面仍讀 data.js）（先讓使用者看過 localhost；手動 `vercel --prod`；部署後 `gh repo edit --homepage <url>`）。
3. ~~Supabase 新增表~~ 已完成。尚缺：收盤價／成交量／近5日均量（TWSE MI_INDEX + TPEX）、`etf_meta`（配息等）。
4. ~~fetch_mis／fetch_tdcc＋Actions~~ 已完成。GH cron 可能延遲，需要準時再接 cron-job.org dispatch（`reliable-cron` skill）。
5. ~~用 Excel 數值當種子~~ 已完成（見上）。（發行單位數、YTD/MTD 起點）。
6. 前端改讀 Supabase（anon key）＋實作換週規則。持股結構可用 twActiveETFs 的 `holding` 表，但只涵蓋 20 檔股票型，且 `prate` 加總 83–98%（現金部位）。
7. 未探測：週轉率公式（對照 Excel）、配息（除息日／金額／年化）與三個報酬指數的自動來源。

## 慣例提醒
- 漲紅跌綠；對話用中文；Vercel 手動部署；新專案放 `C:\Users\WKY\CLAUDE\`。
- 這台電腦的 Python 在 `C:\Users\WKY\AppData\Local\Programs\Python\Python313`，Excel 原檔在 `C:\Users\WKY\Downloads\主動式ETF總表1151027.xlsm`（不在 repo，換機要自己帶）。
