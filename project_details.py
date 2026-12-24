"""
Project enrichment layer: official MahaRERA details, pricing, floor-plan specs
and document aggregation. No Streamlit dependency (unit-testable).

Data reality (verified against the live portal, Dec 2026):
  * ``getProjectGeneralDetailsByProjectId`` on the MahaRERA public-view API is
    open and returns project type, status, proposed/original completion dates,
    registration date, certificate references and lapse flags.
  * Uploaded documents (layout, agreement, ...) and the building/unit tables
    sit behind the portal's CAPTCHA-protected public login. We do NOT bypass
    that; documents link to the official project page instead.
  * MahaRERA publishes no prices. Pricing therefore comes from the project
    record when present, otherwise from a Pune pincode/taluka benchmark and is
    always labelled as an estimate.
"""
from __future__ import annotations

import ipaddress
import logging
import os
import re
import socket
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field
from datetime import date, datetime
from html import unescape
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple
from urllib.parse import quote_plus, urljoin, urlparse

import requests

import kv_cache

log = logging.getLogger("project_details")

PORTAL = "https://maharerait.maharashtra.gov.in"
PUBLIC_API = PORTAL + "/api/maha-rera-public-view-project-registration-service/public/projectregistartion"
PROJECT_VIEW = PORTAL + "/public/project/view/{}"
USER_AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36")
NS_GENERAL = "maharera_general_v1"
NS_SCRAPE = "website_docs_v1"

# --------------------------------------------------------------------------
# Market benchmarks (₹ per sqft carpet, approx. Pune new-launch rates 2025-26).
# Used only when the project record carries no price; always shown as estimates.
# --------------------------------------------------------------------------
PINCODE_RATES: Dict[str, int] = {
    "411001": 15000, "411002": 14000, "411004": 19000, "411005": 18000, "411006": 12500,
    "411007": 14000, "411008": 12000, "411009": 12500, "411011": 13000, "411013": 10500,
    "411014": 13500, "411015": 8500, "411016": 13500, "411017": 8000, "411018": 8500,
    "411019": 7500, "411020": 12000, "411021": 11000, "411022": 9500, "411023": 10000,
    "411024": 8000, "411026": 7000, "411027": 9500, "411028": 9000, "411029": 8000,
    "411030": 15000, "411031": 8000, "411032": 9000, "411033": 8000, "411034": 7500,
    "411035": 7500, "411036": 11500, "411037": 11000, "411038": 14500, "411039": 7500,
    "411040": 10000, "411041": 7000, "411042": 11500, "411043": 8500, "411044": 7500,
    "411045": 12500, "411046": 7500, "411047": 7500, "411048": 8500, "411051": 9500,
    "411052": 11000, "411057": 9500, "411058": 9000, "411060": 9500, "411061": 8000,
    "411062": 6500, "411067": 10000, "411068": 6500, "412101": 5000, "412105": 6000,
    "412106": 5500, "412114": 6000, "412115": 5000, "412207": 6000, "412307": 5500,
    "412308": 6500, "410501": 5000, "410506": 5000, "410507": 4500,
}
TALUKA_RATES: Dict[str, int] = {
    "pune city": 12000, "haveli": 7000, "mulshi": 7000, "pimpri chinchwad": 8000, "maval": 5000,
    "khed": 4500, "shirur": 4200, "daund": 3800, "baramati": 4200, "purandar": 4200, "bhor": 3800,
    "velhe": 3500, "junnar": 3800, "ambegaon": 3800, "indapur": 3500,
}
DEFAULT_RATE = 7000


def benchmark_rate(pincode: Optional[str], locality: Optional[str]) -> Tuple[int, str]:
    pin = str(pincode or "").strip()[:6]
    if pin in PINCODE_RATES:
        return PINCODE_RATES[pin], f"pincode {pin} benchmark"
    loc = str(locality or "").strip().lower()
    for name, rate in TALUKA_RATES.items():
        if name in loc:
            return rate, f"{name.title()} taluka benchmark"
    return DEFAULT_RATE, "Pune district benchmark"


# --------------------------------------------------------------------------
# Data classes
# --------------------------------------------------------------------------
BHK_TEMPLATES: Dict[int, dict] = {
    1: {"carpet": (380, 480), "beds": 1, "baths": 1,
        "rooms": ["Bedroom", "Bathroom", "Kitchen", "Living", "Balcony"]},
    2: {"carpet": (600, 800), "beds": 2, "baths": 2,
        "rooms": ["Master Bedroom", "Bedroom 2", "Bathroom", "Bathroom", "Kitchen", "Living / Dining", "Balcony"]},
    3: {"carpet": (950, 1250), "beds": 3, "baths": 3,
        "rooms": ["Master Bedroom", "Bedroom 2", "Bedroom 3", "Bathroom", "Bathroom", "Bathroom", "Kitchen",
                  "Living", "Dining", "Balcony", "Balcony"]},
    4: {"carpet": (1500, 2000), "beds": 4, "baths": 4,
        "rooms": ["Master Bedroom", "Bedroom 2", "Bedroom 3", "Bedroom 4", "Bathroom", "Bathroom", "Bathroom",
                  "Bathroom", "Kitchen", "Utility", "Living", "Dining", "Study", "Balcony", "Balcony"]},
}


@dataclass
class FloorSpec:
    bhk: int
    carpet_min: int
    carpet_max: int
    beds: int
    baths: int
    rooms: List[str]
    price_min: Optional[float] = None
    price_max: Optional[float] = None
    source: str = "estimated"  # project | estimated

    @property
    def label(self) -> str:
        return f"{self.bhk} BHK"

    @property
    def area_text(self) -> str:
        return f"{self.carpet_min:,}-{self.carpet_max:,} sqft"

    @property
    def layout_text(self) -> str:
        extras = [r for r in ("Kitchen", "Living", "Dining", "Study", "Utility") if any(r in x for x in self.rooms)]
        balconies = sum(1 for r in self.rooms if r == "Balcony")
        parts = [f"{self.beds} Bed{'s' * (self.beds > 1)}", f"{self.baths} Bath{'s' * (self.baths > 1)}", *extras]
        if balconies:
            parts.append("Balcony" if balconies == 1 else f"{balconies} Balconies")
        return ", ".join(parts)


@dataclass
class PricingInfo:
    min_price: Optional[float]
    max_price: Optional[float]
    price_per_sqft: Optional[float]
    basis: str  # project | estimated | unavailable
    basis_note: str
    total_units: Optional[int] = None
    available_units: Optional[int] = None


@dataclass
class Document:
    doc_type: str      # Legal | Layout | Agreement | Brochure | Floor plan
    title: str
    description: str
    url: str
    availability: str  # verified | on-portal | web-search | scraped


@dataclass
class OfficialDetails:
    project_type: str = ""
    status: str = ""
    current_status: str = ""
    completion_date: str = ""
    original_completion_date: str = ""
    registration_date: str = ""
    certificate_date: str = ""
    has_certificate: bool = False
    has_extension: bool = False
    lapsed: bool = False
    total_units: Optional[int] = None
    sold_units: Optional[int] = None

    @property
    def delay_months(self) -> int:
        try:
            cur = datetime.strptime(self.completion_date[:10], "%Y-%m-%d")
            orig = datetime.strptime(self.original_completion_date[:10], "%Y-%m-%d")
        except ValueError:
            return 0
        return max(0, (cur.year - orig.year) * 12 + cur.month - orig.month)


@dataclass
class ProjectDetails:
    pricing: PricingInfo
    floor_specs: List[FloorSpec]
    documents: List[Document]
    official: Optional[OfficialDetails]
    warnings: List[str] = field(default_factory=list)


# --------------------------------------------------------------------------
# MahaRERA public general-details API
# --------------------------------------------------------------------------
def project_id_from_url(url: Optional[str]) -> Optional[int]:
    m = re.search(r"/project/view/(\d+)", str(url or ""))
    return int(m.group(1)) if m else None


def parse_general_details(obj: dict) -> OfficialDetails:
    def num(v):
        try:
            v = int(v)
            return v if v > 0 else None
        except (TypeError, ValueError):
            return None

    total = num(obj.get("totalNumberOfUnits"))
    sold = obj.get("totalNumberOfSoldUnits")
    return OfficialDetails(
        project_type=obj.get("projectTypeName") or "",
        status=obj.get("projectStatusName") or "",
        current_status=obj.get("projectCurrentStatus") or "",
        completion_date=(obj.get("projectProposeComplitionDate") or "")[:10],
        original_completion_date=(obj.get("originalProjectProposeCompletionDate") or "")[:10],
        registration_date=(obj.get("reraRegistrationDate") or "")[:10],
        certificate_date=(obj.get("latestCertificateGenerationDate") or obj.get("registrationCertificateGenerationDate") or "")[:10],
        has_certificate=bool(obj.get("latestDMSRefNo") or obj.get("registrationCertificateDmsRefNo")),
        has_extension=bool(obj.get("extensionCertificateDmsRefNo")),
        lapsed=obj.get("isProjectLapsed") == 1,
        total_units=total,
        sold_units=int(sold) if total and isinstance(sold, (int, float)) and 0 <= sold <= total else None,
    )


_CA_LOCK = threading.Lock()


def portal_ca_bundle() -> str:
    """certifi + the GlobalSign intermediate that maharerait.maharashtra.gov.in fails to send."""
    out = Path(os.environ.get("APP_CA_BUNDLE", Path(__file__).parent / "data" / "maharerait_ca_bundle.pem"))
    with _CA_LOCK:
        if not out.exists():
            import certifi
            out.parent.mkdir(parents=True, exist_ok=True)
            extra = (Path(__file__).parent / "certs" / "globalsign_gcc_r46_ov_tls_ca_2025.pem").read_text()
            out.write_text(Path(certifi.where()).read_text() + "\n" + extra)
    return str(out)


def fetch_general_details(project_id: int, timeout: float = 10,
                          session: Optional[requests.Session] = None) -> Optional[OfficialDetails]:
    """Cached (24h) call to the open MahaRERA general-details endpoint; stale cache on failure."""
    key = str(project_id)
    cached = kv_cache.get(NS_GENERAL, key)
    if cached is not None:
        return OfficialDetails(**cached)
    try:
        r = (session or requests).post(f"{PUBLIC_API}/getProjectGeneralDetailsByProjectId",
                                       json={"projectId": project_id}, timeout=timeout, verify=portal_ca_bundle(),
                                       headers={"User-Agent": USER_AGENT, "Referer": PROJECT_VIEW.format(project_id)})
        r.raise_for_status()
        body = r.json()
        obj = body.get("responseObject") if str(body.get("status")) == "1" else None
        if not obj:
            raise ValueError("empty responseObject")
        details = parse_general_details(obj)
        kv_cache.put(NS_GENERAL, key, asdict(details))
        return details
    except (requests.RequestException, ValueError) as exc:
        log.warning("general details %s failed: %s", project_id, exc)
        stale = kv_cache.get(NS_GENERAL, key, allow_stale=True)
        return OfficialDetails(**stale) if stale else None


def fetch_many_general_details(project_ids: Iterable[int], workers: int = 6,
                               timeout: float = 8) -> Dict[int, Optional[OfficialDetails]]:
    ids = list(dict.fromkeys(i for i in project_ids if i))
    if not ids:
        return {}
    with ThreadPoolExecutor(max_workers=min(workers, len(ids))) as ex:
        return dict(zip(ids, ex.map(lambda i: fetch_general_details(i, timeout), ids)))


# --------------------------------------------------------------------------
# Pricing & floor specs
# --------------------------------------------------------------------------
def _num(v) -> Optional[float]:
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return f if f == f and f > 0 else None  # drops NaN / non-positive


def _is_residential(project: dict, official: Optional[OfficialDetails]) -> bool:
    kind = " ".join(str(x or "") for x in (project.get("type"), official.project_type if official else "")).lower()
    if not kind.strip() or "unknown" in kind or "residential" in kind or "mixed" in kind:
        return True
    return not any(k in kind for k in ("commercial", "plotted", "plot"))


def _specs_from_project(project: dict) -> List[FloorSpec]:
    out = []
    for c in project.get("configurations") or []:
        try:
            bhk = int(c["bhk"])
        except (KeyError, TypeError, ValueError):
            continue
        t = BHK_TEMPLATES.get(min(max(bhk, 1), 4))
        out.append(FloorSpec(bhk, int(c.get("carpet_min") or t["carpet"][0]), int(c.get("carpet_max") or t["carpet"][1]),
                             int(c.get("beds") or bhk), int(c.get("baths") or t["baths"]), list(c.get("rooms") or t["rooms"]),
                             _num(c.get("price_min")), _num(c.get("price_max")), "project"))
    return out


def _pick_bhks(rate: float, area_range: Optional[Tuple[float, float]]) -> List[int]:
    if area_range:
        lo, hi = area_range
        picked = [b for b, t in BHK_TEMPLATES.items() if t["carpet"][0] <= hi and t["carpet"][1] >= lo]
        if picked:
            return picked
        return [3, 4] if lo > BHK_TEMPLATES[4]["carpet"][1] else [1, 2]
    if rate >= 12000:
        return [2, 3, 4]
    if rate >= 7000:
        return [1, 2, 3]
    return [1, 2]


def build_pricing_and_specs(project: dict, official: Optional[OfficialDetails] = None
                            ) -> Tuple[PricingInfo, List[FloorSpec], List[str]]:
    warnings: List[str] = []
    min_p, max_p, ppsf = _num(project.get("minPrice")), _num(project.get("maxPrice")), _num(project.get("pricePerSqft"))
    total = _num(project.get("totalUnits")) or (official.total_units if official else None)
    avail = _num(project.get("availableUnits"))
    if avail is None and official and official.total_units and official.sold_units is not None:
        avail = official.total_units - official.sold_units
    total = int(total) if total else None
    avail = int(avail) if avail is not None else None

    residential = _is_residential(project, official)
    specs = _specs_from_project(project)
    if specs:
        basis = "project"
    elif not residential:
        warnings.append("Non-residential project: BHK floor plans are not applicable.")
    else:
        rate = ppsf or benchmark_rate(project.get("pincode"), project.get("locality"))[0]
        area = (min_p / ppsf, (max_p or min_p) / ppsf) if (min_p and ppsf) else None
        for b in _pick_bhks(rate, area):
            t = BHK_TEMPLATES[b]
            lo, hi = t["carpet"]
            specs.append(FloorSpec(b, lo, hi, t["beds"], t["baths"], list(t["rooms"]),
                                   round(lo * rate, -4), round(hi * rate, -4), "estimated"))

    if min_p and ppsf:
        pricing = PricingInfo(min_p, max_p or min_p, ppsf, "project", "Published project price", total, avail)
    elif min_p:
        pricing = PricingInfo(min_p, max_p or min_p, None, "project", "Published project price (no ₹/sqft)", total, avail)
    else:
        rate, note = benchmark_rate(project.get("pincode"), project.get("locality"))
        rate = ppsf or rate
        prices = [p for s in specs for p in (s.price_min, s.price_max) if p]
        if prices:
            pricing = PricingInfo(min(prices), max(prices), rate, "estimated",
                                  f"Estimated from {note} (₹{rate:,.0f}/sqft carpet); MahaRERA does not publish prices",
                                  total, avail)
        else:
            pricing = PricingInfo(None, None, rate, "estimated", f"Area rate from {note}; no unit mix available",
                                  total, avail)
    return pricing, specs, warnings


# --------------------------------------------------------------------------
# Documents
# --------------------------------------------------------------------------
def _google(q: str) -> str:
    return "https://www.google.com/search?q=" + quote_plus(q)


def official_page_url(project: dict) -> str:
    if project.get("sourceUrl"):
        return str(project["sourceUrl"])
    from urllib.parse import urlencode
    return "https://maharera.maharashtra.gov.in/projects-search-result?" + urlencode(
        {"project_name": project.get("name") or "", "project_state": "27", "project_district": "0", "page": 1})


def build_documents(project: dict, official: Optional[OfficialDetails]) -> List[Document]:
    page = official_page_url(project)
    reg = project.get("reraNumber") or "N/A"
    name, builder = project.get("name") or "", project.get("builderName") or ""
    cert_desc = f"RERA No. {reg}"
    if official and official.has_certificate:
        cert_desc += f" · certificate issued {official.certificate_date or official.registration_date} (verified on MahaRERA)"
    docs = [Document("Legal", "MahaRERA Registration Certificate (Form 3)", cert_desc, page,
                     "verified" if official and official.has_certificate else "on-portal")]
    if official and official.has_extension:
        docs.append(Document("Legal", "Extension Certificate",
                             f"Completion extended to {official.completion_date} (originally {official.original_completion_date})",
                             page, "verified"))
    docs += [
        Document("Layout", "Approved Layout & Sanctioned Building Plan",
                 "Uploaded by the promoter under 'Documents' on the official project page", page, "on-portal"),
        Document("Agreement", "Proforma Agreement for Sale",
                 "Model sale agreement filed with MahaRERA — review before booking", page, "on-portal"),
        Document("Brochure", "Project Brochure & Floor Plan PDF",
                 f"Web search for the official brochure of {name}", _google(f'"{name}" {builder} Pune brochure filetype:pdf'),
                 "web-search"),
    ]
    return docs


def _is_public_host(host: str) -> bool:
    try:
        infos = socket.getaddrinfo(host, None)
    except socket.gaierror:
        return False
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast or ip.is_unspecified:
            return False
    return True


_DOC_KEYWORDS = [
    ("Floor plan", ("floor", "unit plan", "typical plan", "layout plan")),
    ("Layout", ("layout", "master plan", "site plan", "sanction")),
    ("Agreement", ("agreement", "allotment", "sale deed")),
    ("Legal", ("rera", "certificate", "approval", "commencement", "title", "noc", "occupancy")),
    ("Brochure", ("brochure", "e-brochure", "catalogue", "specification", "cost sheet", "price")),
]
_ANCHOR_RE = re.compile(r'<a\b[^>]*href=["\']([^"\'#]+)["\'][^>]*>(.*?)</a>', re.S | re.I)


def classify_link(href: str, text: str) -> Optional[str]:
    hay = f"{href} {text}".lower()
    for doc_type, words in _DOC_KEYWORDS:
        if any(w in hay for w in words):
            return doc_type
    return "Brochure" if href.lower().split("?")[0].endswith(".pdf") else None


def extract_document_links(page_html: str, base_url: str, limit: int = 20) -> List[Document]:
    out, seen = [], set()
    for href, text in _ANCHOR_RE.findall(page_html):
        label = re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", " ", text))).strip()
        url = urljoin(base_url, unescape(href.strip()))
        if urlparse(url).scheme not in ("http", "https") or url in seen:
            continue
        is_pdf = urlparse(url).path.lower().endswith(".pdf")
        doc_type = classify_link(url, label)
        if not doc_type or not (is_pdf or doc_type in ("Brochure", "Floor plan")):
            continue
        seen.add(url)
        title = label or urlparse(url).path.rsplit("/", 1)[-1] or "Document"
        out.append(Document(doc_type, title[:90], "PDF (direct download)" if is_pdf else "Linked page", url, "scraped"))
        if len(out) >= limit:
            break
    return out


def scrape_document_links(url: str, timeout: float = 15, max_bytes: int = 3_000_000,
                          session: Optional[requests.Session] = None) -> List[Document]:
    """Scan a public project/builder website for brochure, floor plan and legal PDFs.

    Guards against SSRF: http(s) only, public IPs only, redirects re-validated.
    """
    url = url.strip()
    cached = kv_cache.get(NS_SCRAPE, url)
    if cached is not None:
        return [Document(**d) for d in cached]
    http = session or requests.Session()
    current = url
    for _ in range(4):
        parsed = urlparse(current)
        if parsed.scheme not in ("http", "https") or not parsed.hostname:
            raise ValueError("Only public http(s) URLs are supported.")
        if not _is_public_host(parsed.hostname):
            raise ValueError("That host is not publicly reachable.")
        r = http.get(current, timeout=timeout, allow_redirects=False, stream=True,
                     headers={"User-Agent": USER_AGENT, "Accept": "text/html"})
        if r.is_redirect or r.status_code in (301, 302, 303, 307, 308):
            current = urljoin(current, r.headers.get("Location", ""))
            continue
        r.raise_for_status()
        body = r.raw.read(max_bytes, decode_content=True)
        page_html = body.decode(r.encoding or "utf-8", errors="replace")
        docs = extract_document_links(page_html, current)
        kv_cache.put(NS_SCRAPE, url, [asdict(d) for d in docs])
        return docs
    raise ValueError("Too many redirects.")


# --------------------------------------------------------------------------
# Assembly & helpers
# --------------------------------------------------------------------------
def build_project_details(project: dict, official: Optional[OfficialDetails] = None) -> ProjectDetails:
    pricing, specs, warnings = build_pricing_and_specs(project, official)
    if official is None and project.get("sourceUrl"):
        warnings.append("Official MahaRERA details unavailable right now; showing listing data only.")
    return ProjectDetails(pricing, specs, build_documents(project, official), official, warnings)


def format_inr(value: Optional[float]) -> str:
    v = _num(value)
    if v is None:
        return "N/A"
    if v >= 1e7:
        return f"₹{v / 1e7:.2f} Cr".replace(".00 ", " ")
    if v >= 1e5:
        return f"₹{v / 1e5:.1f} L".replace(".0 ", " ")
    return f"₹{v:,.0f}"


def emi(principal: float, annual_rate_pct: float, years: int) -> float:
    n = int(years * 12)
    if principal <= 0 or n <= 0:
        return 0.0
    r = annual_rate_pct / 1200
    if r == 0:
        return principal / n
    f = (1 + r) ** n
    return principal * r * f / (f - 1)


def months_until(d: str, today: Optional[date] = None) -> Optional[int]:
    try:
        target = datetime.strptime(str(d)[:10], "%Y-%m-%d").date()
    except ValueError:
        return None
    today = today or date.today()
    return (target.year - today.year) * 12 + target.month - today.month
