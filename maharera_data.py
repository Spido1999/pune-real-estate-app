"""
Dynamic MahaRERA data layer (no Streamlit dependency, fully unit-testable).

Data source: the public project search of the official MahaRERA portal
(https://maharera.maharashtra.gov.in/projects-search-result). It lists ~49,800
Maharashtra projects (~13,000 in Pune district), 10 per page, with server-side
filters for name, pincode, district, registered/revoked and completion date.

Strategy
  1. SQLite cache (24h TTL) -> instant repeat loads, survives reruns.
  2. Live portal fetch: page 1 gives the exact total, remaining pages are
     fetched concurrently with retry + exponential backoff.
  3. If the portal is unreachable: serve stale cache, else bundled sample data.

Notes on portal limitations (verified): the listing exposes no price, project
type or completion date, and the completion-date filter is an exact-date match.
"on or before" is therefore built from exact month-end date queries and the
date is tagged onto each result.
"""
from __future__ import annotations

import calendar
import hashlib
import html
import json
import logging
import os
import random
import re
import sqlite3
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

import pandas as pd
import requests

log = logging.getLogger("maharera")

BASE_URL = "https://maharera.maharashtra.gov.in"
SEARCH_PATH = "/projects-search-result"
MAHARASHTRA_STATE_ID = "27"
PUNE_DISTRICT_ID = "521"
PAGE_SIZE = 10
CACHE_TTL_SECONDS = 24 * 3600
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
)
DB_PATH = Path(os.environ.get("MAHARERA_CACHE_DB", Path(__file__).parent / "data" / "maharera_cache.db"))

DISTRICTS = {"Pune": PUNE_DISTRICT_ID, "All Maharashtra": "0"}

_CARD_SPLIT = re.compile(r'<div class="row shadow p-3 mb-5 bg-body rounded">')
_REG_RE = re.compile(r"#\s*(P[A-Z0-9]{10,})")
_NAME_RE = re.compile(r'<h4 class="title4">\s*(?:<strong>)?(.*?)(?:</strong>)?\s*</h4>', re.S)
_PROMOTER_RE = re.compile(r'<p class="darkBlue bold\s*">(.*?)</p>', re.S)
_LOC_RE = re.compile(r'maps/search/\?api=1&amp;query=(-?[\d.]+),(-?[\d.]+)">.*?</em>\s*(.*?)\s*</a>', re.S)
_LABEL_RE = re.compile(r'<div class="greyColor">([^<]+)</div>\s*<p>(.*?)</p>', re.S)
_DETAIL_RE = re.compile(r'href="([^"]*public/project/view/\d+)"')
_TOTAL_RE = re.compile(r'colorBlue">\s*([\d,]+)\s*<')


@dataclass(frozen=True)
class SearchParams:
    """Server-side portal filters. Hashable -> usable as a cache key."""
    district_id: str = PUNE_DISTRICT_ID
    pincode: str = ""
    keyword: str = ""
    revoked: bool = False
    completion_date: str = ""  # exact YYYY-MM-DD

    def key(self) -> str:
        return hashlib.sha1(json.dumps(asdict(self), sort_keys=True).encode()).hexdigest()


@dataclass
class LoadResult:
    df: pd.DataFrame
    total_available: int = 0
    source: str = "portal"  # portal | cache | stale-cache | sample
    fetched_at: Optional[datetime] = None
    warnings: List[str] = field(default_factory=list)


# --------------------------------------------------------------------------
# Parsing
# --------------------------------------------------------------------------
def _clean(s: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def parse_listing(page_html: str) -> Tuple[List[dict], int]:
    """Parse one portal result page -> (rows, total matching projects)."""
    total_m = _TOTAL_RE.search(page_html)
    total = int(total_m.group(1).replace(",", "")) if total_m else 0
    rows = []
    for card in _CARD_SPLIT.split(page_html)[1:]:
        reg = _REG_RE.search(card)
        name = _NAME_RE.search(card)
        if not reg or not name:
            continue
        prom = _PROMOTER_RE.search(card)
        loc = _LOC_RE.search(card)
        labels = {k.strip(): _clean(v) for k, v in _LABEL_RE.findall(card)}
        det = _DETAIL_RE.search(card)
        rows.append({
            "reraNumber": reg.group(1),
            "name": _clean(name.group(1)),
            "builderName": _clean(prom.group(1)) if prom else "",
            "locality": _clean(loc.group(3)) if loc else "",
            "lat": float(loc.group(1)) if loc else None,
            "lng": float(loc.group(2)) if loc else None,
            "state": labels.get("State", ""),
            "district": labels.get("District", ""),
            "pincode": labels.get("Pincode", ""),
            "updatedAt": labels.get("Last Modified", ""),
            "sourceUrl": det.group(1) if det else "",
        })
    return rows, total


# --------------------------------------------------------------------------
# HTTP client
# --------------------------------------------------------------------------
class PortalClient:
    def __init__(self, timeout: float = 30, retries: int = 4):
        self.timeout, self.retries = timeout, retries
        self._local = threading.local()

    def _session(self) -> requests.Session:
        s = getattr(self._local, "s", None)
        if s is None:
            s = requests.Session()
            s.headers.update({
                "User-Agent": USER_AGENT,
                "Accept": "text/html,application/xhtml+xml",
                "Accept-Language": "en-US,en;q=0.9",
                "Referer": BASE_URL + "/",
            })
            self._local.s = s
        return s

    @staticmethod
    def url(p: SearchParams, page: int) -> str:
        from urllib.parse import urlencode
        q = {
            "project_name": p.keyword, "project_location": p.pincode,
            "project_completion_date": p.completion_date,
            "project_state": MAHARASHTRA_STATE_ID, "project_district": p.district_id,
            "project_type": "1" if p.revoked else "0", "carpetAreas": "",
            "completionPercentages": "", "project_division": "", "page": page, "op": "",
        }
        return f"{BASE_URL}{SEARCH_PATH}?{urlencode(q)}"

    def get_page(self, p: SearchParams, page: int) -> Tuple[List[dict], int]:
        last: Optional[Exception] = None
        for attempt in range(1, self.retries + 1):
            try:
                r = self._session().get(self.url(p, page), timeout=self.timeout)
                if r.status_code in (429, 500, 502, 503, 504):
                    raise requests.HTTPError(f"HTTP {r.status_code}")
                if r.status_code == 403:  # portal refuses result pages beyond its ~500-page window
                    raise PermissionError("HTTP 403 (page window exceeded or blocked)")
                r.raise_for_status()
                return parse_listing(r.text)
            except PermissionError as exc:
                raise ConnectionError(str(exc)) from exc
            except requests.RequestException as exc:
                last = exc
                time.sleep(min(20, 1.5 ** attempt) + random.uniform(0, 0.5))
        raise ConnectionError(f"MahaRERA portal unreachable: {last}")


# --------------------------------------------------------------------------
# SQLite cache
# --------------------------------------------------------------------------
def _db() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB_PATH, timeout=30)
    con.execute("CREATE TABLE IF NOT EXISTS query_cache ("
                "key TEXT PRIMARY KEY, fetched_at REAL, total INTEGER, pages INTEGER, rows TEXT)")
    return con


def cache_get(key: str, min_pages: int = 0) -> Optional[Tuple[List[dict], int, float, int]]:
    try:
        with closing(_db()) as con, con:
            r = con.execute("SELECT rows,total,fetched_at,pages FROM query_cache WHERE key=?", (key,)).fetchone()
    except sqlite3.Error as exc:
        log.warning("cache read failed: %s", exc)
        return None
    if not r or r[3] < min_pages:
        return None
    return json.loads(r[0]), r[1], r[2], r[3]


def cache_put(key: str, rows: List[dict], total: int, pages: int) -> None:
    try:
        with closing(_db()) as con, con:
            con.execute("INSERT OR REPLACE INTO query_cache VALUES (?,?,?,?,?)",
                        (key, time.time(), total, pages, json.dumps(rows)))
    except sqlite3.Error as exc:
        log.warning("cache write failed: %s", exc)


# --------------------------------------------------------------------------
# Loading
# --------------------------------------------------------------------------
def _fetch_live(p: SearchParams, max_pages: int, client: PortalClient,
                progress: Optional[Callable[[float], None]] = None,
                workers: int = 8) -> Tuple[List[dict], int, int]:
    first, total = client.get_page(p, 1)
    pages = max(1, min(max_pages, -(-total // PAGE_SIZE))) if total else 1
    rows = list(first)
    if progress:
        progress(1 / pages)
    if pages > 1:
        done = 1
        lock = threading.Lock()

        def work(n: int) -> List[dict]:
            nonlocal done
            try:
                got, _ = client.get_page(p, n)
            except ConnectionError as exc:  # keep partial results
                log.warning("page %s failed: %s", n, exc)
                got = []
            with lock:
                done += 1
                if progress:
                    progress(done / pages)
            return got

        with ThreadPoolExecutor(max_workers=workers) as ex:
            for got in ex.map(work, range(2, pages + 1)):
                rows.extend(got)
    return rows, total, pages


def load_projects(p: SearchParams, max_projects: int = 1000, force_refresh: bool = False,
                  client: Optional[PortalClient] = None,
                  progress: Optional[Callable[[float], None]] = None) -> LoadResult:
    """Cache-first loader with stale-cache and sample-data fallbacks."""
    client = client or PortalClient()
    need_pages = -(-max_projects // PAGE_SIZE)
    key = p.key()
    cached = None if force_refresh else cache_get(key)
    if cached:
        rows, total, ts, pages = cached
        covers = pages >= min(need_pages, -(-total // PAGE_SIZE) if total else 1)
        if time.time() - ts < CACHE_TTL_SECONDS and covers:
            return _result(rows[:max_projects], total, "cache", ts)
    try:
        rows, total, pages = _fetch_live(p, need_pages, client, progress)
        if not rows and total:
            raise ConnectionError("portal returned no parsable results")
        cache_put(key, rows, total, pages)
        return _result(rows[:max_projects], total, "portal", time.time())
    except ConnectionError as exc:
        stale = cache_get(key)
        if stale:
            rows, total, ts, _ = stale
            res = _result(rows[:max_projects], total, "stale-cache", ts)
            res.warnings.append(f"Live portal unavailable ({exc}); showing cached data.")
            return res
        res = sample_result(p)
        res.warnings.append(f"Live portal unavailable ({exc}); showing bundled sample data.")
        return res


def month_ends(start: date, end: date) -> List[date]:
    out, y, m = [], start.year, start.month
    while (y, m) <= (end.year, end.month):
        d = date(y, m, calendar.monthrange(y, m)[1])
        if start <= d <= end:
            out.append(d)
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    if end not in out and end.day != calendar.monthrange(end.year, end.month)[1]:
        out.append(end)
    return out


def load_completing_between(p: SearchParams, start: date, end: date, per_date_projects: int = 300,
                            client: Optional[PortalClient] = None,
                            progress: Optional[Callable[[float], None]] = None) -> LoadResult:
    """Projects whose registered completion date is a month-end (or the end date)
    within [start, end]; each row is tagged with its completionDate."""
    client = client or PortalClient()
    dates = month_ends(start, end)
    frames, total, warnings, source = [], 0, [], "cache"
    for i, d in enumerate(dates):
        sub = SearchParams(**{**asdict(p), "completion_date": d.isoformat()})
        res = load_projects(sub, per_date_projects, client=client)
        if res.source == "sample":
            warnings += res.warnings
            continue
        if res.source != "cache":
            source = res.source
        warnings += res.warnings
        total += res.total_available
        if len(res.df):
            res.df["completionDate"] = d.isoformat()
            res.df["category"] = [derive_category(s, d.isoformat()) for s in res.df["status"]]
            frames.append(res.df)
        if progress:
            progress((i + 1) / len(dates))
    if not frames and warnings:
        res = sample_result(p)
        res.warnings = list(dict.fromkeys(warnings))
        return res
    df = pd.concat(frames, ignore_index=True) if frames else _normalize([])
    return LoadResult(df, total, source, datetime.now(timezone.utc), list(dict.fromkeys(warnings)))


# --------------------------------------------------------------------------
# Normalisation, sample fallback, filtering
# --------------------------------------------------------------------------
COLUMNS = ["id", "reraNumber", "name", "builderName", "status", "category", "type", "address",
           "locality", "pincode", "lat", "lng", "district", "completionDate", "totalUnits",
           "availableUnits", "minPrice", "maxPrice", "pricePerSqft", "imageUrl", "source",
           "sourceUrl", "updatedAt", "syncedAt"]


def _normalize(rows: List[dict], revoked: bool = False) -> pd.DataFrame:
    df = pd.DataFrame(rows)
    for c in COLUMNS:
        if c not in df.columns:
            df[c] = None
    if df.empty:
        return df[COLUMNS]
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    df["id"] = df["reraNumber"]
    df["status"] = df["status"].fillna("revoked" if revoked else "registered")
    df["type"] = df["type"].fillna("unknown")
    df["address"] = df["locality"].fillna("") + ", " + df["district"].fillna("")
    df["imageUrl"] = "https://via.placeholder.com/400x300?text=MahaRERA+Project"
    df["source"] = df["source"].fillna("maharera.maharashtra.gov.in")
    df["syncedAt"] = df["syncedAt"].fillna(now)
    df["updatedAt"] = df["updatedAt"].fillna("")
    for c in ("totalUnits", "availableUnits", "minPrice", "maxPrice", "pricePerSqft"):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df["category"] = df.apply(lambda r: derive_category(r["status"], r["completionDate"]), axis=1)
    return df.drop_duplicates("reraNumber").reset_index(drop=True)[COLUMNS]


def derive_category(status: Optional[str], completion: Optional[str], today: Optional[date] = None) -> str:
    if status == "revoked":
        return "revoked"
    if not completion or pd.isna(completion):
        return "registered"
    today = today or date.today()
    return "completed" if str(completion)[:10] < today.isoformat() else "under_construction"


def _result(rows: List[dict], total: int, source: str, ts: float) -> LoadResult:
    return LoadResult(_normalize(rows), total, source, datetime.fromtimestamp(ts, timezone.utc))


def sample_result(p: Optional[SearchParams] = None) -> LoadResult:
    from extended_projects import EXTENDED_SAMPLE_PROJECTS
    df = pd.DataFrame(EXTENDED_SAMPLE_PROJECTS)
    for c in COLUMNS:
        if c not in df.columns:
            df[c] = None
    df["syncedAt"] = df["syncedAt"].fillna(date.today().isoformat())
    df["sourceUrl"] = df["sourceUrl"].fillna("")
    if p is not None and p.pincode:
        df = df[df["pincode"].astype(str).str.startswith(p.pincode)]
    return LoadResult(df.reset_index(drop=True), len(df), "sample", None)


@dataclass
class ClientFilters:
    keyword: str = ""
    talukas: Tuple[str, ...] = ()
    districts: Tuple[str, ...] = ()
    statuses: Tuple[str, ...] = ()       # registered / revoked
    categories: Tuple[str, ...] = ()     # under_construction / completed / ...
    types: Tuple[str, ...] = ()          # only meaningful when type data exists
    completion_on_or_before: Optional[date] = None
    min_price: Optional[float] = None    # only applied to rows with price data
    max_price: Optional[float] = None


def apply_filters(df: pd.DataFrame, f: ClientFilters) -> pd.DataFrame:
    """Pure in-memory filtering of an already loaded DataFrame."""
    if df.empty:
        return df
    m = pd.Series(True, index=df.index)
    if f.keyword:
        kw = f.keyword.strip().lower()
        hay = (df["name"].fillna("") + " " + df["builderName"].fillna("") + " "
               + df["reraNumber"].fillna("")).str.lower()
        m &= hay.str.contains(re.escape(kw), na=False)
    if f.talukas:
        m &= df["locality"].isin(f.talukas)
    if f.districts:
        m &= df["district"].isin(f.districts)
    if f.statuses:
        m &= df["status"].isin(f.statuses)
    if f.categories:
        m &= df["category"].isin(f.categories)
    if f.types:
        m &= df["type"].isin(f.types)
    if f.completion_on_or_before:
        cd = pd.to_datetime(df["completionDate"], errors="coerce")
        m &= cd.notna() & (cd <= pd.Timestamp(f.completion_on_or_before))
    price = pd.to_numeric(df["minPrice"], errors="coerce")
    has_price = price.notna() & (price > 0)
    if f.min_price:
        m &= ~has_price | (pd.to_numeric(df["maxPrice"], errors="coerce").fillna(price) >= f.min_price)
    if f.max_price:
        m &= ~has_price | (price <= f.max_price)
    return df[m]


def paginate(df: pd.DataFrame, page: int, per_page: int) -> Tuple[pd.DataFrame, int]:
    pages = max(1, -(-len(df) // per_page))
    page = min(max(1, page), pages)
    return df.iloc[(page - 1) * per_page: page * per_page], pages
