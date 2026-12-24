"""
Tiny SQLite key/value cache with per-entry TTL, shared by the enrichment,
floor-plan and AI-advisor modules. No Streamlit dependency.
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import sqlite3
import time
from contextlib import closing
from pathlib import Path
from typing import Any, Optional

log = logging.getLogger("kv_cache")

DEFAULT_TTL = 24 * 3600


def db_path() -> Path:
    return Path(os.environ.get("APP_KV_CACHE_DB", Path(__file__).parent / "data" / "app_cache.db"))


def make_key(*parts: Any) -> str:
    return hashlib.sha1(json.dumps(parts, sort_keys=True, default=str).encode()).hexdigest()


def _db() -> sqlite3.Connection:
    p = db_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(p, timeout=30)
    con.execute("CREATE TABLE IF NOT EXISTS kv (ns TEXT, key TEXT, ts REAL, value TEXT, PRIMARY KEY(ns, key))")
    return con


def get(ns: str, key: str, ttl: float = DEFAULT_TTL, allow_stale: bool = False) -> Optional[Any]:
    try:
        with closing(_db()) as con:
            row = con.execute("SELECT ts, value FROM kv WHERE ns=? AND key=?", (ns, key)).fetchone()
    except sqlite3.Error as exc:
        log.warning("kv read failed: %s", exc)
        return None
    if not row or (not allow_stale and time.time() - row[0] > ttl):
        return None
    return json.loads(row[1])


def put(ns: str, key: str, value: Any) -> None:
    try:
        with closing(_db()) as con, con:
            con.execute("INSERT OR REPLACE INTO kv VALUES (?,?,?,?)", (ns, key, time.time(), json.dumps(value, default=str)))
    except sqlite3.Error as exc:
        log.warning("kv write failed: %s", exc)
