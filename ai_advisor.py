"""
"Is This Best for Me?" AI advisor.

Two layers:
1. Deterministic multi-factor scoring (always available, explainable, cacheable):
   location, price, builder track record, legal compliance, timeline and budget fit.
2. Optional LLM narrative (OpenAI chat, JSON mode) that explains the scores for
   the buyer. The rating itself stays rule-based so it is consistent and auditable.
Results are cached for 24h in the shared SQLite KV cache. No Streamlit dependency.
"""
from __future__ import annotations

import json
import logging
import math
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timezone
from typing import Dict, List, Optional, Tuple

import pandas as pd

import kv_cache
from project_details import ProjectDetails, benchmark_rate, format_inr, months_until

log = logging.getLogger("ai_advisor")
NS_ADVISOR = "advisor_v1"

# Approximate coordinates (lat, lng). Metro line 3 is under construction.
METRO = [
    ("PCMC", 18.6298, 73.8040), ("Sant Tukaram Nagar", 18.6206, 73.8113), ("Bhosari", 18.6060, 73.8199),
    ("Kasarwadi", 18.5975, 73.8226), ("Phugewadi", 18.5873, 73.8281), ("Dapodi", 18.5797, 73.8336),
    ("Bopodi", 18.5698, 73.8378), ("Khadki", 18.5634, 73.8420), ("Range Hills", 18.5507, 73.8440),
    ("Shivajinagar", 18.5314, 73.8505), ("Civil Court", 18.5285, 73.8562), ("Budhwar Peth", 18.5165, 73.8569),
    ("Mandai", 18.5113, 73.8564), ("Swargate", 18.5018, 73.8636), ("Vanaz", 18.5071, 73.8053),
    ("Anand Nagar", 18.5093, 73.8130), ("Ideal Colony", 18.5111, 73.8200), ("Nal Stop", 18.5108, 73.8317),
    ("Garware College", 18.5143, 73.8394), ("Deccan Gymkhana", 18.5161, 73.8432), ("PMC", 18.5234, 73.8530),
    ("Pune Railway Station", 18.5289, 73.8744), ("Ruby Hall Clinic", 18.5330, 73.8805),
    ("Bund Garden", 18.5390, 73.8850), ("Yerawada", 18.5460, 73.8920), ("Kalyani Nagar", 18.5480, 73.9010),
    ("Ramwadi", 18.5530, 73.9110),
    ("Hinjewadi Ph-3 (Line 3)", 18.5838, 73.6890), ("Hinjewadi Ph-1 (Line 3)", 18.5913, 73.7389),
    ("Wakad Chowk (Line 3)", 18.5980, 73.7650), ("Balewadi Stadium (Line 3)", 18.5760, 73.7650),
    ("Baner (Line 3)", 18.5560, 73.7950), ("University (Line 3)", 18.5380, 73.8280),
]
HOSPITALS = [
    ("Ruby Hall Clinic", 18.5330, 73.8775), ("Jehangir Hospital", 18.5310, 73.8770), ("Sahyadri Deccan", 18.5150, 73.8410),
    ("Deenanath Mangeshkar", 18.5070, 73.8310), ("KEM Hospital", 18.5230, 73.8640),
    ("Aditya Birla Chinchwad", 18.6230, 73.7660), ("Jupiter Baner", 18.5500, 73.7900),
    ("Manipal Kharadi", 18.5520, 73.9450), ("Noble Hadapsar", 18.5040, 73.9260), ("Bharati Katraj", 18.4560, 73.8550),
    ("DY Patil Pimpri", 18.6220, 73.8170), ("Ruby Hall Hinjewadi", 18.5900, 73.7330),
]
JOB_HUBS = [
    ("Hinjewadi Phase 1", 18.5913, 73.7389), ("Hinjewadi Phase 3", 18.5850, 73.6900), ("Magarpatta", 18.5146, 73.9270),
    ("EON Kharadi", 18.5520, 73.9500), ("Kalyani Nagar", 18.5480, 73.9020), ("Baner-Balewadi", 18.5640, 73.7810),
    ("Viman Nagar", 18.5670, 73.9140), ("Shivajinagar CBD", 18.5310, 73.8500), ("Talawade IT Park", 18.6870, 73.7650),
    ("Chakan MIDC", 18.7600, 73.8600), ("Bhosari MIDC", 18.6300, 73.8350), ("Yerawada Commerzone", 18.5560, 73.8920),
]
SCHOOLS = [
    ("Symbiosis Intl School", 18.5650, 73.9110), ("DPS Mohammadwadi", 18.4790, 73.9300), ("Bishop's School Camp", 18.5150, 73.8800),
    ("Vibgyor Balewadi", 18.5730, 73.7720), ("Orchid School Baner", 18.5610, 73.7790),
    ("Mercedes-Benz Intl School", 18.5900, 73.7450), ("City Pride Kothrud", 18.5030, 73.8150),
    ("Loyola Pashan", 18.5380, 73.8000), ("EuroSchool Wakad", 18.6000, 73.7600), ("Podar Intl Chinchwad", 18.6400, 73.7900),
    ("Bharati Vidyapeeth Katraj", 18.4560, 73.8600), ("DY Patil Lohegaon", 18.6000, 73.9200),
]

RATING_BANDS = [(4.0, "Excellent"), (3.2, "Good"), (2.4, "Average"), (0.0, "Avoid")]


@dataclass(frozen=True)
class BuyerProfile:
    budget: Optional[float] = None          # ₹ total
    bhk: Optional[int] = None
    possession_by: Optional[str] = None     # YYYY-MM-DD
    purpose: str = "Self use"               # Self use | Investment


@dataclass
class Factor:
    name: str
    score: float
    weight: float
    summary: str
    evidence: List[str] = field(default_factory=list)


@dataclass
class AdvisorResult:
    rating: str
    stars: float
    overall: float
    factors: List[Factor]
    summary: str
    pros: List[str]
    cons: List[str]
    questions: List[str]
    ai_powered: bool = False
    generated_at: str = ""

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "AdvisorResult":
        d = dict(d)
        d["factors"] = [Factor(**f) for f in d["factors"]]
        return cls(**d)


def haversine_km(a: Tuple[float, float], b: Tuple[float, float]) -> float:
    lat1, lon1, lat2, lon2 = map(math.radians, (*a, *b))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(h))


def nearest(point: Tuple[float, float], places) -> Tuple[str, float]:
    return min(((n, haversine_km(point, (la, ln))) for n, la, ln in places), key=lambda x: x[1])


def _dist_score(km: float, bands=(1, 2.5, 5, 9)) -> float:
    for score, limit in zip((5, 4, 3, 2), bands):
        if km <= limit:
            return score
    return 1


def _clamp(v: float) -> float:
    return round(max(0.0, min(5.0, v)), 2)


def _float(v) -> Optional[float]:
    try:
        f = float(v)
        return f if f == f else None
    except (TypeError, ValueError):
        return None


# --------------------------------------------------------------------------
# Factors
# --------------------------------------------------------------------------
def score_location(project: dict) -> Factor:
    lat, lng = _float(project.get("lat")), _float(project.get("lng"))
    if lat is None or lng is None or not (17 < lat < 20 and 72 < lng < 76):
        return Factor("Location", 2.5, 0.25, "Coordinates not published - location could not be scored.",
                      ["Verify commute, schools and hospitals on a map."])
    p = (lat, lng)
    parts = [("Metro", METRO, (1, 2, 4, 7)), ("Hospital", HOSPITALS, (2, 4, 7, 12)),
             ("Employment hub", JOB_HUBS, (3, 6, 10, 15)), ("School", SCHOOLS, (2, 4, 7, 12))]
    scores, evidence = [], []
    for label, places, bands in parts:
        name, km = nearest(p, places)
        scores.append(_dist_score(km, bands))
        evidence.append(f"{label}: {name} ~{km:.1f} km")
    s = sum(scores) / len(scores)
    tone = "Excellent connectivity" if s >= 4 else "Good connectivity" if s >= 3 else "Peripheral location"
    return Factor("Location", _clamp(s), 0.25, f"{tone} (straight-line distances).", evidence)


def score_price(project: dict, details: ProjectDetails, peers: Optional[pd.DataFrame]) -> Factor:
    bench, basis = benchmark_rate(project.get("pincode"), project.get("locality"))
    pr = details.pricing
    if pr.basis != "project" or not pr.price_per_sqft:
        return Factor("Price", 3.0, 0.2, "No published price - using area benchmark; negotiate with a cost sheet.",
                      [f"Area benchmark ≈ ₹{bench:,.0f}/sqft ({basis})"])
    ratio = pr.price_per_sqft / bench
    s = 5 if ratio <= 0.9 else 4 if ratio <= 1.05 else 3 if ratio <= 1.2 else 2 if ratio <= 1.4 else 1
    ev = [f"Project ₹{pr.price_per_sqft:,.0f}/sqft vs benchmark ₹{bench:,.0f}/sqft ({ratio:.0%})"]
    if peers is not None and len(peers) and "pricePerSqft" in peers:
        same = peers[(peers["pincode"].astype(str) == str(project.get("pincode")))
                     & (peers["reraNumber"] != project.get("reraNumber"))]
        med = pd.to_numeric(same["pricePerSqft"], errors="coerce").dropna()
        if len(med):
            m = float(med.median())
            ev.append(f"Median of {len(med)} similar loaded projects in {project.get('pincode')}: ₹{m:,.0f}/sqft")
            s += 0.5 if pr.price_per_sqft <= m else -0.5
    verdict = "below" if ratio < 0.95 else "in line with" if ratio <= 1.05 else "above"
    return Factor("Price", _clamp(s), 0.2, f"Priced {verdict} the local market.", ev)


def score_builder(project: dict, peers: Optional[pd.DataFrame]) -> Factor:
    builder = str(project.get("builderName") or "").strip()
    if not builder:
        return Factor("Builder", 2.0, 0.15, "Promoter name not available.", [])
    ev: List[str] = []
    s = 2.5
    if peers is not None and len(peers):
        mine = peers[peers["builderName"].fillna("").str.strip().str.lower() == builder.lower()]
        n = len(mine)
        revoked = int((mine["status"] == "revoked").sum())
        completed = int((mine["category"] == "completed").sum())
        ev.append(f"{n} project(s) by this promoter in the loaded MahaRERA results")
        s += 1 if n >= 3 else 0
        s += 0.5 if n >= 8 else 0
        if completed:
            ev.append(f"{completed} with completion date already passed")
            s += 0.5
        if revoked:
            ev.append(f"{revoked} revoked registration(s)")
            s -= 1.5
    summary = ("Established promoter" if s >= 3.5 else "Limited track record visible" if s >= 2.5
               else "Track record concerns")
    ev.append("Check promoter's past projects & complaints on MahaRERA")
    return Factor("Builder", _clamp(s), 0.15, f"{summary}.", ev)


def score_legal(project: dict, details: ProjectDetails) -> Factor:
    o = details.official
    ev: List[str] = []
    if project.get("status") == "revoked":
        return Factor("Legal", 0.5, 0.25, "Registration revoked by MahaRERA - do not book.", ["Status: revoked"])
    s = 4.5
    ev.append(f"MahaRERA registration {project.get('reraNumber') or 'N/A'}")
    if o is None:
        s -= 0.5
        ev.append("Official record could not be verified live")
    else:
        if o.lapsed:
            s -= 3
            ev.append("Project registration has LAPSED")
        if o.has_certificate:
            ev.append(f"Registration certificate on record ({o.certificate_date or o.registration_date})")
        else:
            s -= 0.5
            ev.append("Certificate reference not found")
        if o.has_extension:
            s -= 0.5
            ev.append("Completion date extension granted")
        if o.current_status:
            ev.append(f"Portal status: {o.status} / {o.current_status}")
    portal_docs = sum(1 for d in details.documents if d.availability in ("verified", "on-portal"))
    ev.append(f"{portal_docs} statutory documents available on MahaRERA")
    summary = "Clean registration" if s >= 4 else "Some compliance flags" if s >= 2.5 else "Serious legal red flags"
    return Factor("Legal", _clamp(s), 0.25, f"{summary}.", ev)


def score_timeline(project: dict, details: ProjectDetails, profile: BuyerProfile,
                   today: Optional[date] = None) -> Factor:
    o = details.official
    completion = (o.completion_date if o and o.completion_date else str(project.get("completionDate") or ""))[:10]
    if not completion or completion in ("None", "nan"):
        return Factor("Timeline", 2.5, 0.15, "Completion date not published.", ["Ask for the RERA possession date in writing."])
    months = months_until(completion, today)
    ev = [f"RERA completion date: {completion}" + (f" ({months} months away)" if months and months > 0 else "")]
    s = 4.5
    if o and o.delay_months:
        s -= 1 if o.delay_months <= 12 else 2
        ev.append(f"Delayed {o.delay_months} months vs original {o.original_completion_date}")
    overdue = months is not None and months < 0 and (not o or o.status.lower() not in ("completed", "complete"))
    if overdue and project.get("category") != "ready_possession":
        s -= 1.5
        ev.append("Completion date has passed - confirm occupancy certificate")
    if profile.possession_by and completion > profile.possession_by:
        s -= 1.5
        ev.append(f"Completes after your required date {profile.possession_by}")
    summary = "On track" if s >= 4 else "Moderate timeline risk" if s >= 2.5 else "High delay risk"
    return Factor("Timeline", _clamp(s), 0.15, f"{summary}.", ev)


def score_budget(details: ProjectDetails, profile: BuyerProfile) -> Optional[Factor]:
    if not profile.budget:
        return None
    specs = [s for s in details.floor_specs if not profile.bhk or s.bhk == profile.bhk]
    prices = [s.price_min for s in specs if s.price_min] or ([details.pricing.min_price] if details.pricing.min_price else [])
    if not prices:
        return Factor("Budget fit", 2.5, 0.15, "Price unknown - cannot check budget.", [])
    entry = min(prices)
    ratio = entry / profile.budget
    s = 5 if ratio <= 0.85 else 4 if ratio <= 1.0 else 2.5 if ratio <= 1.1 else 1
    label = f"{profile.bhk} BHK" if profile.bhk and specs else "entry"
    ev = [f"{label} price from {format_inr(entry)} vs budget {format_inr(profile.budget)}"]
    if profile.bhk and not specs:
        ev.append(f"{profile.bhk} BHK not in the (estimated) unit mix")
        s = min(s, 2)
    return Factor("Budget fit", _clamp(s), 0.15, "Within budget." if ratio <= 1 else "Over budget.", ev)


# --------------------------------------------------------------------------
# Orchestration
# --------------------------------------------------------------------------
def rating_for(score: float) -> str:
    return next(label for threshold, label in RATING_BANDS if score >= threshold)


def score_project(project: dict, details: ProjectDetails, peers: Optional[pd.DataFrame] = None,
                  profile: BuyerProfile = BuyerProfile(), today: Optional[date] = None) -> AdvisorResult:
    factors = [score_location(project), score_price(project, details, peers), score_builder(project, peers),
               score_legal(project, details), score_timeline(project, details, profile, today)]
    budget = score_budget(details, profile)
    if budget:
        factors.append(budget)
    if profile.purpose == "Investment":
        for f in factors:
            f.weight *= {"Location": 1.2, "Price": 1.3, "Timeline": 0.8}.get(f.name, 1.0)
    total_w = sum(f.weight for f in factors)
    overall = round(sum(f.score * f.weight for f in factors) / total_w, 2)
    rating = rating_for(overall)
    o = details.official
    if project.get("status") == "revoked" or (o and o.lapsed):
        rating, overall = "Avoid", min(overall, 2.0)
    pros, cons, questions = template_narrative(factors)
    summary = (f"{rating}: overall {overall:.1f}/5 for a {profile.purpose.lower()} buyer. "
               f"Strongest factor: {max(factors, key=lambda f: f.score).name.lower()}; "
               f"weakest: {min(factors, key=lambda f: f.score).name.lower()}.")
    return AdvisorResult(rating, round(overall * 2) / 2, overall, factors, summary, pros, cons, questions,
                         False, datetime.now(timezone.utc).isoformat(timespec="seconds"))


def template_narrative(factors: List[Factor]) -> Tuple[List[str], List[str], List[str]]:
    pros = [f"{f.name}: {f.summary}" for f in factors if f.score >= 3.8]
    cons = [f"{f.name}: {f.summary}" for f in factors if f.score <= 2.6]
    questions = ["Ask for the latest cost sheet with all-inclusive price (GST, parking, maintenance).",
                 "Download the registration certificate and proforma agreement from MahaRERA and compare clauses."]
    names = {f.name for f in factors if f.score <= 3}
    if "Timeline" in names:
        questions.append("Request quarterly progress reports (Form 1/2) and the OC timeline.")
    if "Legal" in names:
        questions.append("Have a property lawyer check title, encumbrances and litigation on MahaRERA.")
    if "Builder" in names:
        questions.append("Visit 1-2 completed projects of this promoter and talk to residents.")
    return pros, cons, questions


def _llm_facts(project: dict, details: ProjectDetails, result: AdvisorResult, profile: BuyerProfile) -> dict:
    pr = details.pricing
    return {
        "project": {k: project.get(k) for k in ("name", "builderName", "reraNumber", "locality", "pincode", "status")},
        "pricing": {"range": f"{format_inr(pr.min_price)} - {format_inr(pr.max_price)}",
                    "per_sqft": pr.price_per_sqft, "basis": pr.basis_note},
        "unit_mix": [f"{s.label} {s.area_text} ({format_inr(s.price_min)}-{format_inr(s.price_max)})" for s in details.floor_specs],
        "official": asdict(details.official) if details.official else None,
        "buyer": asdict(profile),
        "scores": [{"factor": f.name, "score": f.score, "summary": f.summary, "evidence": f.evidence} for f in result.factors],
        "rating": result.rating, "overall": result.overall,
    }


def llm_narrative(facts: dict, api_key: str, model: str = "gpt-4o-mini", client=None) -> dict:
    if client is None:
        from openai import OpenAI
        client = OpenAI(api_key=api_key, timeout=45, max_retries=2)
    system = ("You are a cautious, independent Pune real-estate advisor. Use ONLY the facts given; never invent "
              "prices, amenities or legal findings. The rating is already computed - explain it. Reply as JSON with "
              "keys: summary (<=80 words), pros (list, <=4), cons (list, <=4), questions (list of 3-5 due-diligence "
              "questions the buyer should ask).")
    resp = client.chat.completions.create(
        model=model, temperature=0.3, response_format={"type": "json_object"},
        messages=[{"role": "system", "content": system}, {"role": "user", "content": json.dumps(facts, default=str)}],
    )
    data = json.loads(resp.choices[0].message.content)
    return {k: data.get(k) for k in ("summary", "pros", "cons", "questions")}


def analyze(project: dict, details: ProjectDetails, peers: Optional[pd.DataFrame] = None,
            profile: BuyerProfile = BuyerProfile(), api_key: Optional[str] = None,
            model: str = "gpt-4o-mini", client=None, use_cache: bool = True) -> AdvisorResult:
    """Score the project and, when an API key is available, add an LLM explanation. Cached 24h."""
    result = score_project(project, details, peers, profile)
    key = kv_cache.make_key(project.get("reraNumber"), asdict(profile), result.overall,
                            [(f.name, f.score) for f in result.factors], bool(api_key or client), model)
    if use_cache:
        hit = kv_cache.get(NS_ADVISOR, key)
        if hit:
            return AdvisorResult.from_dict(hit)
    if api_key or client:
        try:
            n = llm_narrative(_llm_facts(project, details, result, profile), api_key or "", model, client)
            result.summary = n.get("summary") or result.summary
            result.pros = list(n.get("pros") or result.pros)
            result.cons = list(n.get("cons") or result.cons)
            result.questions = list(n.get("questions") or result.questions)
            result.ai_powered = True
        except Exception as exc:  # noqa: BLE001 - LLM is optional; keep rule-based result
            log.warning("LLM narrative failed: %s", exc)
            return result  # don't cache a degraded answer
    kv_cache.put(NS_ADVISOR, key, result.to_dict())
    return result
