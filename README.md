# active-etf-table

主動式 ETF 總表網頁版。把每週手動維護的 Excel（`主動式ETF總表*.xlsm` 的「主動式ETF」sheet，42 檔、約 70 欄）呈現成可排序、可搜尋的網頁，漲紅跌綠。

目前是**靜態版**：Excel → `data.js` → `index.html`。之後會改成每日自動抓公開資料（見 `HANDOFF.md`）。

## 怎麼跑

```bash
# 1. 用 Excel 產生 data.js（需要 openpyxl）
pip install openpyxl
python convert.py "C:\path\to\主動式ETF總表XXXX.xlsm"

# 2. 直接雙擊開 index.html（不需伺服器）
```

- 只讀「主動式ETF」sheet 的儲存格值（`data_only`），不執行巨集。
- 整欄皆空的欄位（例如 2025YTD）與「子類別」欄不輸出。
- 原始 Excel 不進 repo（`.gitignore` 已排除），只提交轉出的 `data.js`。

## 部署

純靜態站，Vercel 不需 build。依慣例手動 `vercel --prod`（git push 不會自動觸發）。

## Secrets

目前沒有。之後自動更新會需要（寫入用 service key 只放 GitHub Actions secrets，前端只用 anon key）：

- `SUPABASE_URL`
- `SUPABASE_SERVICE_KEY`
- `SUPABASE_ANON_KEY`

## 接續作業

換電腦請先讀 [`HANDOFF.md`](HANDOFF.md)。
