-- active-etf-table：每日 ETF 快照與每週集保資料
-- 套用到 twActiveETFs 的 Supabase（ref oiquoamqiqxwnuefmxpo）。**尚未套用，等使用者確認。**
-- 用量估計：etf_daily ~42 檔 × 250 天 ≈ 1 萬列/年（約 1~2 MB）；etf_holders_weekly 更小。

create table if not exists etf_daily (
  ticker       text not null,
  date         date not null,            -- MIS 資料日（交易日）
  name         text,
  units        bigint,                   -- 發行受益權單位數（單位；÷1000 = 張）
  units_diff   bigint,                   -- 與前日差異數（單位）
  nav_est      numeric(12,4),            -- 預估淨值
  close        numeric(12,4),            -- 成交價
  premium_pct  numeric(8,4),             -- 折溢價 %（MIS 提供）
  nav_prev     numeric(12,4),            -- 前一營業日公告淨值
  snap_time    text,                     -- MIS 快照時間 HH:MM:SS
  src          text not null default 'twse_mis',
  inserted_at  timestamptz not null default now(),
  primary key (ticker, date)
);

create table if not exists etf_holders_weekly (
  ticker          text not null,
  date            date not null,         -- 集保資料日（週五）
  holders         integer,               -- 受益人數（持股分級 17）
  total_shares    bigint,
  big_holder_pct  numeric(6,2),          -- 1000 張以上佔集保庫存比例 %（持股分級 15）
  src             text not null default 'tdcc',
  inserted_at     timestamptz not null default now(),
  primary key (ticker, date)
);

-- anon 只能讀；寫入由 service key（繞過 RLS）負責
alter table etf_daily         enable row level security;
alter table etf_holders_weekly enable row level security;
drop policy if exists etf_daily_read          on etf_daily;
drop policy if exists etf_holders_weekly_read on etf_holders_weekly;
create policy etf_daily_read          on etf_daily          for select using (true);
create policy etf_holders_weekly_read on etf_holders_weekly for select using (true);
