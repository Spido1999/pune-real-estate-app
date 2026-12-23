import os
import sys
from datetime import date

import pandas as pd
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
os.environ["MAHARERA_CACHE_DB"] = os.path.join(os.path.dirname(__file__), "_test_cache.db")
import maharera_data as m  # noqa: E402

CARD = """<div class="row shadow p-3 mb-5 bg-body rounded"> <div class="col-xl-4">
<p class="p-0"># {reg}</p> <h4 class="title4"><strong>{name}</strong></h4>
<p class="darkBlue bold ">{promoter}</p> <ul class="listingList"><li>
<a href="https://www.google.com/maps/search/?api=1&amp;query=18.5,73.7"><em class="x"></em> {taluka} </a></li></ul></div>
<div class="col-xl-6"><div class="row"><div class="col-xl-4"><div class="greyColor">State</div> <p>MAHARASHTRA</p></div>
<div class="col-xl-4"><div class="greyColor">Pincode</div> <p>{pin}</p></div></div>
<div class="row"><div class="col-xl-4"><div class="greyColor">District</div> <p>Pune</p></div>
<div class="col-xl-4"><div class="greyColor">Last Modified</div> <p>2024-01-02</p></div></div></div>
<a href="https://maharerait.maharashtra.gov.in/public/project/view/1476" class="viewLink">View Details</a></div>"""


def page(rows, total):
    return f'<span class="colorBlue">{total:,}</span>' + "".join(CARD.format(**r) for r in rows)


def row(i, **kw):
    return {"reg": f"P5210000{i:04d}", "name": f"Proj {i}", "promoter": "Acme Builders",
            "taluka": "Mulshi", "pin": "411033", **kw}


@pytest.fixture(autouse=True)
def clean_cache():
    if m.DB_PATH.exists():
        m.DB_PATH.unlink()
    yield
    if m.DB_PATH.exists():
        m.DB_PATH.unlink()


class FakeClient(m.PortalClient):
    def __init__(self, total=45, fail=False):
        super().__init__()
        self.total, self.fail, self.calls = total, fail, 0

    def get_page(self, p, n):
        self.calls += 1
        if self.fail:
            raise ConnectionError("down")
        start = (n - 1) * 10
        rows = [row(i) for i in range(start, min(start + 10, self.total))]
        return m.parse_listing(page(rows, self.total))


def test_parse_listing_handles_new_style_reg_numbers():
    html = page([row(1), row(2, reg="PM1260002500332", name="Sai Tatvaa")], 2)
    rows, total = m.parse_listing(html)
    assert total == 2 and rows[1]["reraNumber"] == "PM1260002500332"
    assert rows[0]["locality"] == "Mulshi" and rows[0]["pincode"] == "411033" and rows[0]["lat"] == 18.5


def test_load_fetches_all_pages_then_serves_from_cache():
    c = FakeClient(total=45)
    r = m.load_projects(m.SearchParams(pincode="411033"), 1000, client=c)
    assert r.source == "portal" and len(r.df) == 45 and r.total_available == 45
    calls = c.calls
    r2 = m.load_projects(m.SearchParams(pincode="411033"), 1000, client=c)
    assert r2.source == "cache" and c.calls == calls


def test_max_projects_limits_pages():
    r = m.load_projects(m.SearchParams(), 20, client=FakeClient(total=500))
    assert len(r.df) == 20 and r.total_available == 500


def test_falls_back_to_stale_cache_then_sample():
    p = m.SearchParams(pincode="411033")
    m.load_projects(p, 100, client=FakeClient(total=12))
    r = m.load_projects(p, 100, force_refresh=True, client=FakeClient(fail=True))
    assert r.source == "stale-cache" and len(r.df) == 12 and r.warnings
    r = m.load_projects(m.SearchParams(pincode="411057"), 100, client=FakeClient(fail=True))
    assert r.source == "sample" and (r.df["pincode"].astype(str).str.startswith("411057")).all()


def test_month_ends():
    ds = m.month_ends(date(2026, 12, 15), date(2027, 2, 10))
    assert ds == [date(2026, 12, 31), date(2027, 1, 31), date(2027, 2, 10)]


def test_completion_window_tags_each_result_with_its_date():
    r = m.load_completing_between(m.SearchParams(), date(2027, 1, 1), date(2027, 3, 31), 10,
                                  client=FakeClient(total=3))
    assert set(r.df["completionDate"]) == {"2027-01-31", "2027-02-28", "2027-03-31"}


def test_apply_filters_combined():
    df = m._normalize([
        {"reraNumber": "P1", "name": "Sky Towers", "builderName": "Lodha", "locality": "Haveli", "district": "Pune",
         "pincode": "411033", "completionDate": "2025-01-31"},
        {"reraNumber": "P2", "name": "Green Park", "builderName": "Acme", "locality": "Mulshi", "district": "Pune",
         "pincode": "411057", "completionDate": "2030-01-31"},
    ])
    assert list(m.apply_filters(df, m.ClientFilters(keyword="lodha"))["reraNumber"]) == ["P1"]
    assert list(m.apply_filters(df, m.ClientFilters(talukas=("Mulshi",)))["reraNumber"]) == ["P2"]
    assert list(m.apply_filters(df, m.ClientFilters(categories=("completed",)))["reraNumber"]) == ["P1"]
    assert list(m.apply_filters(df, m.ClientFilters(completion_on_or_before=date(2026, 1, 1)))["reraNumber"]) == ["P1"]
    assert len(m.apply_filters(df, m.ClientFilters(min_price=1e7))) == 2  # no price data -> not excluded


def test_paginate_clamps():
    df = pd.DataFrame({"a": range(25)})
    chunk, pages = m.paginate(df, 99, 10)
    assert pages == 3 and list(chunk["a"]) == list(range(20, 25))
