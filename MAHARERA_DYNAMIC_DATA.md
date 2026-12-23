# Dynamic MahaRERA data – design & testing

## Source selection (verified Dec 2026)
| Option | Result |
|---|---|
| AskRera CSV | DNS does not resolve (`files.askrera.com`) – unusable |
| reale.in API | Reachable, but **Maharashtra is not covered** (`MH` = "planned", 0 projects); the earlier 403s were a bad request for a state with no data |
| Official MahaRERA public search (`maharera.maharashtra.gov.in/projects-search-result`) | **Works**, no key/captcha. 49,810 projects, 13,034 in Pune (district id 521). Server-side filters: name, pincode, district, registered/revoked, exact completion date |

Chosen: **official portal + SQLite cache + fallbacks** (`maharera_data.py`).

## Loading
1. SQLite cache (`data/maharera_cache.db`, override with `MAHARERA_CACHE_DB`), 24h TTL; plus `st.cache_data` (24h).
2. Live: page 1 gives the exact total; remaining pages fetched with 8 threads, retry + exponential backoff.
3. Portal down → stale cache → bundled sample (clearly labelled in the UI).

Measured: pincode 411033 → 623 projects in ~25s; 1,000 Pune projects in ~44s; repeat loads ~0.03s.

## Filters
- Server-side (form + "Search" button): district, pincode, project name, registered/revoked, completion date (any / exactly / on-or-before), projects to load (500–5000).
- Client-side (instant): taluka (multi-select), status (registered / under construction / completed / revoked), builder/project keyword, sort, pagination, exact count ("Found N projects").
- Price and project type are **not published in the portal listing**; those filters appear only if data contains them.

## Completion date limitation
The listing has no completion date and the portal's date filter is an *exact* match. "On or before D" therefore queries each month-end from 90 days ago to D (≤300 projects per date) and tags results with that date. Projects with non-month-end dates are not captured. Portal serves at most ~5,000 results per search (page 500+ returns 403) – use pincode/name to narrow.

## Testing
- `py -m pytest tests -q` – parser (incl. `PM…` registration numbers), paging, cache hit, stale/sample fallback, month-end windows, filters, pagination (offline, fake client).
- Live checks run: pincodes 411033 (623), 411057 (651), 411001 (101), all Pune (13,034 total / 1,000 loaded); Streamlit `AppTest` run for default, pincode and on-or-before flows with no exceptions.
