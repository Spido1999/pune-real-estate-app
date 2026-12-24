import base64
import io
import os
import sys
from datetime import date
from types import SimpleNamespace

import pytest
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import ai_advisor as aa  # noqa: E402
import floor_plans as fp  # noqa: E402
import kv_cache  # noqa: E402
import project_details as pdx  # noqa: E402

GENERAL = {
    "projectTypeName": "Residential / Group Housing", "projectStatusName": "Ongoing",
    "projectCurrentStatus": "Certificate Signed", "projectProposeComplitionDate": "2027-06-30",
    "originalProjectProposeCompletionDate": "2025-12-31", "reraRegistrationDate": "2022-01-10",
    "latestDMSRefNo": "abc", "latestCertificateGenerationDate": "2022-01-10 10:00:00",
    "extensionCertificateDmsRefNo": "ext", "isProjectLapsed": 0,
    "totalNumberOfUnits": 120, "totalNumberOfSoldUnits": 0,
}
PROJECT = {"reraNumber": "P52100012345", "name": "Sky Towers", "builderName": "Acme", "locality": "Mulshi",
           "pincode": "411057", "lat": 18.5913, "lng": 73.7389, "status": "registered",
           "sourceUrl": "https://maharerait.maharashtra.gov.in/public/project/view/1476"}


@pytest.fixture(autouse=True)
def isolated_caches(tmp_path, monkeypatch):
    monkeypatch.setenv("APP_KV_CACHE_DB", str(tmp_path / "kv.db"))
    monkeypatch.setenv("FLOORPLAN_CACHE_DIR", str(tmp_path / "fp"))
    yield


# ---------------------------------------------------------------- details
def test_general_details_parsing_flags_delay_extension_and_units():
    o = pdx.parse_general_details(GENERAL)
    assert o.delay_months == 18 and o.has_extension and o.has_certificate and not o.lapsed
    assert o.total_units == 120 and o.sold_units == 0
    assert pdx.project_id_from_url(PROJECT["sourceUrl"]) == 1476


def test_fetch_general_details_caches_and_serves_stale_on_failure():
    class Ok:
        calls = 0

        def post(self, *a, **k):
            Ok.calls += 1
            return SimpleNamespace(raise_for_status=lambda: None,
                                   json=lambda: {"status": "1", "responseObject": GENERAL})

    class Down:
        def post(self, *a, **k):
            raise pdx.requests.ConnectionError("down")

    assert pdx.fetch_general_details(1, session=Ok()).completion_date == "2027-06-30"
    assert pdx.fetch_general_details(1, session=Ok()) and Ok.calls == 1  # cache hit
    with kv_cache._db() as con:
        con.execute("UPDATE kv SET ts = 0")  # expire the entry
    assert pdx.fetch_general_details(1, session=Down()).status == "Ongoing"  # stale fallback
    assert pdx.fetch_general_details(2, session=Down()) is None


def test_estimated_pricing_and_specs_without_published_price():
    pricing, specs, _ = pdx.build_pricing_and_specs(PROJECT, pdx.parse_general_details(GENERAL))
    rate = pdx.PINCODE_RATES["411057"]
    assert pricing.basis == "estimated" and pricing.price_per_sqft == rate
    assert [s.bhk for s in specs] == [1, 2, 3]
    assert specs[1].price_min == round(600 * rate, -4) and pricing.min_price == specs[0].price_min
    assert pricing.total_units == 120 and pricing.available_units == 120
    assert specs[1].layout_text.startswith("2 Beds, 2 Baths, Kitchen, Living")


def test_published_price_and_configurations_take_precedence():
    p = {**PROJECT, "minPrice": 6e6, "maxPrice": 9e6, "pricePerSqft": 10000,
         "configurations": [{"bhk": 2, "carpet_min": 650, "carpet_max": 720, "price_min": 6.5e6}]}
    pricing, specs, _ = pdx.build_pricing_and_specs(p)
    assert pricing.basis == "project" and pricing.min_price == 6e6
    assert specs[0].source == "project" and specs[0].area_text == "650-720 sqft"
    # inferred from price/area when no configurations: 600-900 sqft -> 2 BHK only
    _, specs2, _ = pdx.build_pricing_and_specs({**p, "configurations": None})
    assert [s.bhk for s in specs2] == [2]


def test_commercial_project_has_no_bhk_plans():
    _, specs, warnings = pdx.build_pricing_and_specs({**PROJECT, "type": "commercial"})
    assert specs == [] and warnings


def test_documents_reflect_official_record():
    docs = pdx.build_documents(PROJECT, pdx.parse_general_details(GENERAL))
    types = [d.doc_type for d in docs]
    assert types[:2] == ["Legal", "Legal"] and {"Layout", "Agreement", "Brochure"} <= set(types)
    assert docs[0].availability == "verified" and docs[0].url == PROJECT["sourceUrl"]
    no_official = pdx.build_documents({**PROJECT, "sourceUrl": ""}, None)
    assert no_official[0].availability == "on-portal" and "projects-search-result" in no_official[0].url


def test_extract_document_links_classifies_and_resolves():
    html = """<a href="/files/Sky-Brochure.pdf">Download Brochure</a>
              <a href="plans/2bhk.pdf">2 BHK Floor Plan</a>
              <a href="https://x.com/rera-cert.pdf">RERA Certificate</a>
              <a href="/contact">Contact us</a><a href="/files/Sky-Brochure.pdf">dup</a>"""
    docs = pdx.extract_document_links(html, "https://builder.com/sky/")
    assert [(d.doc_type, d.url) for d in docs] == [
        ("Brochure", "https://builder.com/files/Sky-Brochure.pdf"),
        ("Floor plan", "https://builder.com/sky/plans/2bhk.pdf"),
        ("Legal", "https://x.com/rera-cert.pdf"),
    ]


@pytest.mark.parametrize("url", ["file:///etc/passwd", "http://127.0.0.1/admin", "http://localhost:8501"])
def test_scraper_rejects_non_public_urls(url):
    with pytest.raises(ValueError):
        pdx.scrape_document_links(url)


def test_emi_and_inr_formatting():
    assert round(pdx.emi(6_000_000, 8.5, 20)) == 52069
    assert pdx.emi(1200, 0, 1) == 100
    assert pdx.format_inr(25_000_000) == "₹2.50 Cr" and pdx.format_inr(4_800_000) == "₹48 L"
    assert pdx.format_inr(None) == "N/A"


# ---------------------------------------------------------------- floor plans
def spec(b=2):
    t = pdx.BHK_TEMPLATES[b]
    return pdx.FloorSpec(b, *t["carpet"], t["beds"], t["baths"], list(t["rooms"]))


def test_prompt_contains_real_specs():
    p = fp.build_prompt(spec(3), "Sky Towers", "Baner")
    assert "3 BHK" in p and "950-1250 sqft" in p and "Exactly 3 bedrooms and 3 bathrooms" in p and "Sky Towers" in p


def test_layout_fills_plan_and_schematic_renders_png():
    rooms = fp.layout_rooms(spec(3), 100, 60)
    assert abs(sum(w * h for _, _, _, w, h in rooms) - 6000) < 1e-6
    assert sum(r == "Bathroom" for r, *_ in rooms) == 3
    img = Image.open(io.BytesIO(fp.render_schematic(spec(3), "T")))
    assert img.format == "PNG" and img.size == (1024, 800)


def _png():
    buf = io.BytesIO()
    Image.new("RGB", (4, 4)).save(buf, format="PNG")
    return buf.getvalue()


def test_ai_image_falls_back_to_next_model_and_caches_on_disk():
    calls = []

    def generate(**kw):
        calls.append(kw["model"])
        if kw["model"] == "dall-e-3":
            raise RuntimeError("model_not_found")
        return SimpleNamespace(data=[SimpleNamespace(b64_json=base64.b64encode(_png()).decode(), url=None)])

    client = SimpleNamespace(images=SimpleNamespace(generate=generate))
    out = fp.generate_ai_image("prompt", "k", client=client)
    assert calls == ["dall-e-3", "gpt-image-1"] and out == _png()
    assert fp.generate_ai_image("prompt", "k", client=client) == out and len(calls) == 2  # cached
    with pytest.raises(RuntimeError):
        fp.generate_ai_image("other", "", models=("dall-e-3",))


# ---------------------------------------------------------------- advisor
def details_for(project, general=GENERAL):
    return pdx.build_project_details(project, pdx.parse_general_details(general) if general else None)


def test_advisor_scores_all_factors_and_budget():
    profile = aa.BuyerProfile(budget=5e6, bhk=2, possession_by="2026-12-31")
    r = aa.score_project(PROJECT, details_for(PROJECT), None, profile, today=date(2026, 12, 24))
    names = [f.name for f in r.factors]
    assert names == ["Location", "Price", "Builder", "Legal", "Timeline", "Budget fit"]
    by = {f.name: f for f in r.factors}
    assert by["Location"].score >= 4  # Hinjewadi Phase 1 coordinates
    assert by["Timeline"].score < 3 and any("Delayed 18 months" in e for e in by["Timeline"].evidence)
    assert by["Budget fit"].score < 3  # 2 BHK at ~57L vs 50L budget
    assert r.rating in {"Excellent", "Good", "Average", "Avoid"} and r.cons and r.questions


def test_advisor_forces_avoid_for_revoked_or_lapsed():
    r = aa.score_project({**PROJECT, "status": "revoked"}, details_for(PROJECT))
    assert r.rating == "Avoid"
    r = aa.score_project(PROJECT, details_for(PROJECT, {**GENERAL, "isProjectLapsed": 1}))
    assert r.rating == "Avoid"


def test_advisor_uses_llm_narrative_and_caches():
    calls = []

    def create(**kw):
        calls.append(kw)
        content = '{"summary": "Solid pick", "pros": ["metro"], "cons": ["delay"], "questions": ["OC date?"]}'
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=content))])

    client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    d = details_for(PROJECT)
    r = aa.analyze(PROJECT, d, client=client)
    assert r.ai_powered and r.summary == "Solid pick" and r.pros == ["metro"]
    assert aa.analyze(PROJECT, d, client=client).summary == "Solid pick" and len(calls) == 1


def test_advisor_llm_failure_keeps_rule_based_result_uncached():
    def create(**kw):
        raise RuntimeError("quota")

    client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    r = aa.analyze(PROJECT, details_for(PROJECT), client=client)
    assert not r.ai_powered and r.summary.startswith(r.rating)
