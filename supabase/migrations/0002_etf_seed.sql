-- Excel 累計值起點（as_of = Excel 製作當日的 MIS 快照日，2026-10-27）。
-- 之後 MTD/YTD/週 = 起點 + as_of 之後每日快照的累加；跨月/跨年後起點自然失效。
create table if not exists etf_seed (
  ticker              text primary key,
  as_of               date not null,
  units               bigint,           -- 發行單位數(單位)，Excel 張 ×1000
  scale_yi            numeric(14,4),    -- 最新規模(億)
  wk_label            text,             -- 例 2026-10-19~2026-10-23
  wk_basket           integer,
  wk_amt_yi           numeric(14,5),
  mtd_basket          integer,
  mtd_amt_yi          numeric(14,5),
  mtd_scale_chg_yi    numeric(14,5),    -- MTD 規模變動(億)；Excel 對當月新上市者為 0
  ytd_basket          integer,
  ytd_scale_chg_yi    numeric(14,5),    -- YTD 規模變動(億)
  inserted_at         timestamptz not null default now()
);
alter table etf_seed enable row level security;
drop policy if exists etf_seed_read on etf_seed;
create policy etf_seed_read on etf_seed for select using (true);
