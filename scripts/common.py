"""共用工具：唯讀公開端點抓取（TLS 退讓）與 Supabase REST upsert。"""
from __future__ import annotations

import json
import os
import re
import ssl
from datetime import datetime, timedelta, timezone

import requests
from requests.adapters import HTTPAdapter
from urllib3.poolmanager import PoolManager

TPE = timezone(timedelta(hours=8))
# 主動式 ETF：00xxxA(股票型) / 00xxxD(債券型)。新上市的會自動納入，不用維護清單。
ACTIVE_RE = re.compile(r"^00\d{3}[AD]$")
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0"


def today_tpe() -> str:
    return datetime.now(TPE).strftime("%Y-%m-%d")


def to_num(v):
    """'1,234'、'12.5'、12、'-'、''、None -> float | None。"""
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).replace(",", "").strip()
    if s in ("", "-", "--"):
        return None
    try:
        return float(s)
    except ValueError:
        return None


class _RelaxedStrictAdapter(HTTPAdapter):
    """部分公開站憑證缺 Subject Key Identifier，OpenSSL 3.x 的 VERIFY_X509_STRICT 會擋。
    只關掉 STRICT 這一項；憑證鏈與主機名稱仍照常驗證（CERT_REQUIRED + check_hostname）。"""

    def init_poolmanager(self, connections, maxsize, block=False, **kw):
        ctx = ssl.create_default_context()
        ctx.verify_flags &= ~ssl.VERIFY_X509_STRICT
        kw["ssl_context"] = ctx
        self.poolmanager = PoolManager(num_pools=connections, maxsize=maxsize, block=block, **kw)


def public_get(url: str, referer: str | None = None, timeout: int = 60) -> requests.Response:
    """先正常驗證；遇憑證驗證失敗才改用「放寬 STRICT 旗標」重試（仍驗證憑證鏈與主機名）。"""
    h = {"User-Agent": UA}
    if referer:
        h["Referer"] = referer
    s = requests.Session()
    try:
        r = s.get(url, headers=h, timeout=timeout)
    except requests.exceptions.SSLError as e:
        if "CERTIFICATE_VERIFY_FAILED" not in str(e):
            raise
        s.mount("https://", _RelaxedStrictAdapter())
        r = s.get(url, headers=h, timeout=timeout)
    r.raise_for_status()
    return r


def upsert(table: str, rows: list[dict], on_conflict: str, dry_run: bool = False) -> int:
    """以 service key 走 PostgREST upsert（merge-duplicates）。dry_run 只印不寫。"""
    if not rows:
        return 0
    if dry_run:
        print(f"[dry-run] {table}: {len(rows)} rows, sample:", json.dumps(rows[0], ensure_ascii=False))
        return len(rows)
    url = os.environ["SUPABASE_URL"].rstrip("/")
    key = os.environ["SUPABASE_SERVICE_KEY"]
    r = requests.post(
        f"{url}/rest/v1/{table}?on_conflict={on_conflict}",
        headers={
            "apikey": key,
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            "Prefer": "resolution=merge-duplicates,return=minimal",
        },
        data=json.dumps(rows),
        timeout=60,
    )
    if r.status_code >= 300:
        raise RuntimeError(f"upsert {table} failed {r.status_code}: {r.text[:300]}")
    return len(rows)


def select(table: str, query: str) -> list[dict]:
    """以 service key 走 PostgREST 讀取，例如 select('etf_daily', 'date=eq.2026-10-29&select=*')。"""
    url = os.environ["SUPABASE_URL"].rstrip("/")
    key = os.environ["SUPABASE_SERVICE_KEY"]
    r = requests.get(f"{url}/rest/v1/{table}?{query}",
                     headers={"apikey": key, "Authorization": f"Bearer {key}"}, timeout=60)
    if r.status_code >= 300:
        raise RuntimeError(f"select {table} failed {r.status_code}: {r.text[:300]}")
    return r.json()
