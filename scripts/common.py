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


class _LegacySSLAdapter(HTTPAdapter):
    """部分公開站憑證缺 Subject Key Identifier，OpenSSL 3.x 嚴格模式會擋。
    僅用於唯讀公開行情端點、host 為常數；帶 key 的 Supabase 請求絕不走這條。"""

    def init_poolmanager(self, connections, maxsize, block=False, **kw):
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        try:
            ctx.set_ciphers("DEFAULT@SECLEVEL=1")
        except ssl.SSLError:
            pass
        kw["ssl_context"] = ctx
        self.poolmanager = PoolManager(num_pools=connections, maxsize=maxsize, block=block, **kw)


def public_get(url: str, referer: str | None = None, timeout: int = 60) -> requests.Response:
    """先正常驗證；只有憑證鏈驗證失敗才退讓重試（其餘 SSL 問題照常拋出）。"""
    h = {"User-Agent": UA}
    if referer:
        h["Referer"] = referer
    s = requests.Session()
    try:
        r = s.get(url, headers=h, timeout=timeout)
    except requests.exceptions.SSLError as e:
        if "CERTIFICATE_VERIFY_FAILED" not in str(e):
            raise
        s.mount("https://", _LegacySSLAdapter())
        r = s.get(url, headers=h, timeout=timeout, verify=False, allow_redirects=False)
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
