"""
Pune Real Estate Project Aggregator - Premium Version
A luxury, full-stack web application to browse live MahaRERA-registered real estate projects
with AI-powered floor plan visualization and advanced filtering
"""

import streamlit as st
import pandas as pd
import requests
import json
from datetime import datetime, date, timedelta
from typing import Optional, List, Dict, Any
import sqlite3
import os
from pathlib import Path
from PIL import Image
import io
import maharera_data as md
import project_details as pdx
import floor_plans as fp
import ai_advisor as aa
import document_extractor as de
from document_extractor import extract_project_data

# ============================================================================
# PAGE CONFIG & STYLING
# ============================================================================
st.set_page_config(
    page_title="Pune Premium Real Estate",
    page_icon="🏢",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
        "About": "🏢 Pune Premium Real Estate - Browse luxury properties",
        "Report a bug": "mailto:support@punerealestate.in",
    }
)

# Premium CSS Styling - Luxury Design
st.markdown("""
<style>
    * {
        font-family: 'Segoe UI', 'Trebuchet MS', sans-serif;
    }
    
    .main-header {
        background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
        color: #d4af37;
        padding: 40px 20px;
        border-radius: 15px;
        margin-bottom: 30px;
        box-shadow: 0 8px 32px rgba(0,0,0,0.1);
    }
    
    .main-header h1 {
        font-size: 3em;
        margin: 0;
        text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
    }
    
    .main-header p {
        font-size: 1.1em;
        margin: 10px 0 0 0;
        opacity: 0.9;
    }
    
    .premium-card {
        background: linear-gradient(135deg, #ffffff 0%, #f5f5f5 100%);
        padding: 25px;
        border-radius: 12px;
        border: 2px solid #e8d4a2;
        margin: 15px 0;
        box-shadow: 0 10px 40px rgba(0,0,0,0.08);
        transition: all 0.3s ease;
    }
    
    .premium-card:hover {
        box-shadow: 0 15px 50px rgba(212,175,55,0.15);
        transform: translateY(-5px);
    }
    
    .project-title {
        color: #1a1a2e;
        font-size: 1.8em;
        font-weight: 700;
        margin-bottom: 10px;
    }
    
    .location-badge {
        display: inline-block;
        padding: 8px 16px;
        border-radius: 25px;
        font-size: 0.95em;
        font-weight: 600;
        background: linear-gradient(135deg, #d4af37 0%, #c9a961 100%);
        color: #1a1a2e;
        margin: 5px 5px 5px 0;
    }
    
    .price-badge {
        font-size: 1.5em;
        font-weight: 700;
        color: #d4af37;
        text-shadow: 1px 1px 2px rgba(0,0,0,0.1);
    }
    
    .category-badge {
        display: inline-block;
        padding: 8px 16px;
        border-radius: 25px;
        font-size: 0.9em;
        font-weight: 600;
        margin: 5px 5px 5px 0;
    }
    
    .category-new { 
        background: linear-gradient(135deg, #ff6b6b 0%, #ff5252 100%);
        color: white;
    }
    
    .category-coming { 
        background: linear-gradient(135deg, #ffa500 0%, #ff8c00 100%);
        color: white;
    }
    
    .category-construction { 
        background: linear-gradient(135deg, #4a90e2 0%, #357abd 100%);
        color: white;
    }
    
    .category-ready { 
        background: linear-gradient(135deg, #2ecc71 0%, #27ae60 100%);
        color: white;
    }
    
    .info-row {
        display: flex;
        justify-content: space-between;
        margin: 15px 0;
        padding: 15px;
        background: #f9f7f4;
        border-left: 4px solid #d4af37;
        border-radius: 8px;
    }
    
    .info-item {
        flex: 1;
        text-align: center;
    }
    
    .info-label {
        color: #666;
        font-size: 0.9em;
        font-weight: 600;
        margin-bottom: 5px;
    }
    
    .info-value {
        color: #1a1a2e;
        font-size: 1.3em;
        font-weight: 700;
    }
    
    .floor-plan-container {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
        gap: 20px;
        margin: 20px 0;
    }
    
    .floor-plan-card {
        background: linear-gradient(135deg, #ffffff 0%, #f9f7f4 100%);
        border: 2px solid #e8d4a2;
        border-radius: 10px;
        padding: 15px;
        text-align: center;
        transition: all 0.3s ease;
        cursor: pointer;
    }
    
    .floor-plan-card:hover {
        box-shadow: 0 10px 30px rgba(212,175,55,0.2);
        transform: translateY(-3px);
        border-color: #d4af37;
    }
    
    .floor-plan-title {
        font-weight: 700;
        color: #1a1a2e;
        margin-bottom: 10px;
        font-size: 1.1em;
    }
    
    .floor-plan-details {
        font-size: 0.9em;
        color: #666;
        margin: 8px 0;
    }
    
    .filter-container {
        background: linear-gradient(135deg, #f9f7f4 0%, #f5f5f5 100%);
        padding: 20px;
        border-radius: 12px;
        border: 2px solid #e8d4a2;
        margin-bottom: 20px;
    }
    
    .filter-title {
        color: #1a1a2e;
        font-weight: 700;
        margin-bottom: 15px;
        font-size: 1.2em;
    }
    
    .cta-button {
        background: linear-gradient(135deg, #d4af37 0%, #c9a961 100%);
        color: #1a1a2e;
        font-weight: 700;
        padding: 12px 24px;
        border-radius: 8px;
        border: none;
        cursor: pointer;
        transition: all 0.3s ease;
        width: 100%;
    }
    
    .metric-container {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
        gap: 20px;
        margin: 20px 0;
    }
    
    .metric-card {
        background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
        padding: 25px;
        border-radius: 12px;
        color: #d4af37;
        text-align: center;
        box-shadow: 0 8px 32px rgba(0,0,0,0.1);
    }
    
    .metric-label {
        font-size: 0.9em;
        opacity: 0.9;
        margin-bottom: 10px;
    }
    
    .metric-value {
        font-size: 2em;
        font-weight: 700;
    }
    
    .divider {
        border: 0;
        height: 2px;
        background: linear-gradient(90deg, transparent 0%, #d4af37 50%, transparent 100%);
        margin: 30px 0;
    }
</style>
""", unsafe_allow_html=True)

# ============================================================================
# DATABASE SETUP (SQLite for local storage)
# ============================================================================
def init_db():
    """Initialize SQLite database for caching project data"""
    db_path = Path("data") / "projects.db"
    db_path.parent.mkdir(exist_ok=True)
    
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()
    
    # Create projects table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS projects (
        id TEXT PRIMARY KEY,
        reraNumber TEXT UNIQUE,
        name TEXT,
        builderName TEXT,
        status TEXT,
        category TEXT,
        type TEXT,
        address TEXT,
        locality TEXT,
        pincode TEXT,
        lat REAL,
        lng REAL,
        district TEXT,
        completionDate TEXT,
        totalUnits INTEGER,
        availableUnits INTEGER,
        minPrice BIGINT,
        maxPrice BIGINT,
        pricePerSqft REAL,
        imageUrl TEXT,
        source TEXT,
        sourceUrl TEXT,
        details TEXT,
        syncedAt TIMESTAMP,
        createdAt TIMESTAMP,
        updatedAt TIMESTAMP
    )
    """)
    
    # Create indexes
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_locality ON projects(locality)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_category ON projects(category)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_district ON projects(district)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_status ON projects(status)")
    
    conn.commit()
    return conn

# ============================================================================
# AI CONFIG, ENRICHMENT & PROJECT DETAIL TABS
# (logic lives in project_details.py / floor_plans.py / ai_advisor.py)
# ============================================================================
def get_openai_config() -> Dict[str, Any]:
    """OpenAI settings from Streamlit secrets ([openai] section) or OPENAI_API_KEY env var."""
    try:
        cfg = dict(st.secrets.get("openai", {}))
    except Exception:  # no secrets.toml present
        cfg = {}
    key = cfg.get("api_key") or os.environ.get("OPENAI_API_KEY")
    if key and str(key).startswith("sk-your"):
        key = None
    image_model = cfg.get("model") or "dall-e-3"
    return {
        "api_key": key,
        "image_models": tuple(dict.fromkeys([image_model, "dall-e-3", "gpt-image-1"])),
        "chat_model": cfg.get("chat_model") or "gpt-4o-mini",
    }


@st.cache_data(ttl=24 * 3600, show_spinner=False)
def _official_details(project_ids: tuple) -> Dict[int, Optional[pdx.OfficialDetails]]:
    return pdx.fetch_many_general_details(project_ids)


@st.cache_data(ttl=24 * 3600, show_spinner=False, max_entries=500)
def _schematic_png(spec: pdx.FloorSpec, title: str) -> bytes:
    return fp.render_schematic(spec, title)


def _clean_row(row: pd.Series) -> Dict[str, Any]:
    return {k: (None if isinstance(v, float) and v != v else v) for k, v in row.items()}


VERDICT_STYLE = {"Excellent": ("#1e8449", "🏆"), "Good": ("#2874a6", "👍"),
                 "Average": ("#b9770e", "⚖️"), "Avoid": ("#c0392b", "⛔")}
DOC_ICONS = {"Legal": "⚖️", "Layout": "📐", "Agreement": "📝", "Brochure": "📘", "Floor plan": "🏗️"}
AVAILABILITY = {"verified": "✅ Verified on MahaRERA", "on-portal": "🏛️ On official MahaRERA page",
                "web-search": "🔎 Web search", "scraped": "🌐 Found on project website"}


def render_pricing_tab(project: Dict, details: pdx.ProjectDetails, pid: str, extracted=None) -> None:
    pr = details.pricing
    
    # Use extracted pricing if available and high confidence
    if extracted and extracted.confidence >= 60 and extracted.price_min:
        st.success("✅ Using real data extracted from project documents")
        estimated = False
        price_min = extracted.price_min
        price_max = extracted.price_max or (extracted.price_min * 1.5)
        price_per_sqft = extracted.price_per_sqft
        source_note = f"Real data extracted (Confidence: {extracted.confidence:.0f}%)"
    else:
        estimated = pr.basis != "project"
        price_min = pr.min_price
        price_max = pr.max_price
        price_per_sqft = pr.price_per_sqft
        source_note = pr.basis_note
    
    c1, c2, c3 = st.columns(3)
    c1.metric("Price range" + (" (est.)" if estimated else ""),
              f"{pdx.format_inr(price_min)} - {pdx.format_inr(price_max)}" if price_min else "N/A")
    c2.metric("Price / sqft" + (" (est.)" if estimated else ""),
              f"₹{price_per_sqft:,.0f}" if price_per_sqft else "N/A")
    if pr.total_units:
        sold = pr.total_units - pr.available_units if pr.available_units is not None else None
        c3.metric("Available / total units",
                  f"{pr.available_units if pr.available_units is not None else '?'} / {pr.total_units}",
                  f"{sold} sold" if sold is not None else None, delta_color="off")
    else:
        c3.metric("Available / total units", "Not published")
    st.caption(("⚠️ " if estimated else "✅ ") + source_note)

    if details.floor_specs:
        # Show extracted floor units if available
        if extracted and extracted.floor_units and extracted.confidence >= 50:
            st.markdown("**Extracted Floor Unit Pricing:**")
            for unit in extracted.floor_units:
                if unit.price_min:
                    area_text = f"{unit.carpet_area} sqft" if unit.carpet_area else "N/A"
                    price_text = f"₹{unit.price_min:.1f}Cr"
                    if unit.price_max:
                        price_text += f" - ₹{unit.price_max:.1f}Cr"
                    st.write(f"**{unit.bhk_type}BHK** ({area_text}): {price_text}")
            st.markdown("---")
        
        st.dataframe(pd.DataFrame([{
            "Configuration": s.label,
            "Carpet area": s.area_text,
            "Layout": s.layout_text,
            "Price range": f"{pdx.format_inr(s.price_min)} - {pdx.format_inr(s.price_max)}" if s.price_min else "N/A",
            "Source": "Project" if s.source == "project" else "Estimated",
        } for s in details.floor_specs]), hide_index=True, width="stretch")

    st.markdown("##### 🧮 EMI calculator")
    options = {f"{s.label} ({pdx.format_inr(s.price_min)})": s.price_min for s in details.floor_specs if s.price_min}
    if price_min:
        options.setdefault(f"Project entry price ({pdx.format_inr(price_min)})", price_min)
    options["Custom amount"] = None
    e1, e2 = st.columns(2)
    with e1:
        choice = st.selectbox("Property", list(options), key=f"emi_choice_{pid}")
        price = options[choice]
        if price is None:
            price = st.number_input("Property price (₹ lakhs)", 5.0, 5000.0, 75.0, 5.0, key=f"emi_custom_{pid}") * 1e5
        down = st.slider("Down payment %", 10, 90, 20, key=f"emi_down_{pid}")
    with e2:
        rate = st.slider("Interest rate % p.a.", 6.0, 14.0, 8.5, 0.05, key=f"emi_rate_{pid}")
        years = st.slider("Tenure (years)", 5, 30, 20, key=f"emi_years_{pid}")
    loan = price * (1 - down / 100)
    monthly = pdx.emi(loan, rate, years)
    total_paid = monthly * years * 12
    m1, m2, m3 = st.columns(3)
    m1.metric("Monthly EMI", f"₹{monthly:,.0f}")
    m2.metric("Loan amount", pdx.format_inr(loan))
    m3.metric("Total interest", pdx.format_inr(total_paid - loan))


def render_floor_plans_tab(project: Dict, details: pdx.ProjectDetails, pid: str, extracted=None) -> None:
    if not details.floor_specs:
        st.info("🏢 No residential unit mix for this project (e.g. commercial/plotted), so BHK floor plans "
                "are not applicable.")
        return
    ai = get_openai_config()
    
    # Use extracted carpet areas if high confidence
    if extracted and extracted.confidence >= 60 and extracted.floor_units:
        st.success(f"✅ Using real carpet areas extracted from documents (Confidence: {extracted.confidence:.0f}%)")
        source_note = "from project documents"
    else:
        source_note = ("from the project's published unit mix" if details.floor_specs[0].source == "project"
                       else "estimated from typical Pune carpet areas and the local price benchmark - confirm with the builder")
    
    st.caption(f"Configurations {source_note}. Schematics are drawn to scale instantly; "
               "click 🎨 for a photoreal AI plan (DALL-E 3, cached 24h).")
    cols = st.columns(len(details.floor_specs))
    for col, spec in zip(cols, details.floor_specs):
        with col:
            # Get real carpet area from extracted data if available
            if extracted and extracted.confidence >= 60:
                unit = extracted.get_unit_for_bhk(spec.bhk)
                display_area = unit.carpet_area if unit and unit.carpet_area else spec.carpet_max
                area_note = " (real)" if unit and unit.carpet_area else " (est.)"
            else:
                display_area = spec.carpet_max
                area_note = ""
            
            st.markdown(f"""
            <div class="floor-plan-card">
                <div class="floor-plan-title">{spec.label}</div>
                <div class="floor-plan-details"><strong>{display_area:,} sqft{area_note}</strong> carpet<br>{spec.layout_text}<br>
                <strong>{pdx.format_inr(spec.price_min)} - {pdx.format_inr(spec.price_max)}</strong></div>
            </div>""", unsafe_allow_html=True)
            title = f"{project.get('name') or 'Project'} - {spec.label}"
            png = _schematic_png(spec, title)
            st.image(png, caption=f"{spec.label} schematic (to scale)", width="stretch")
            st.download_button("⬇️ Schematic", png, file_name=f"{pid}_{spec.bhk}bhk_schematic.png",
                               mime="image/png", key=f"dl_s_{pid}_{spec.bhk}", width="stretch")

            prompt = fp.build_prompt(spec, str(project.get("name") or ""), str(project.get("locality") or ""),
                                   carpet_area_override=display_area)
            state_key = f"ai_img_{pid}_{spec.bhk}"
            ai_png = st.session_state.get(state_key) or fp.cached_ai_image(prompt, ai["image_models"])
            if st.button("🎨 AI floor plan", key=f"ai_gen_{pid}_{spec.bhk}", width="stretch",
                         disabled=bool(ai_png) or not ai["api_key"],
                         help=None if ai["api_key"] else "Add [openai] api_key to .streamlit/secrets.toml"):
                with st.spinner(f"Generating {spec.label} plan with AI (~20s)..."):
                    try:
                        ai_png = fp.generate_ai_image(prompt, ai["api_key"], ai["image_models"])
                        st.session_state[state_key] = ai_png
                    except RuntimeError as exc:
                        st.error(f"❌ {exc}")
            if ai_png:
                st.image(ai_png, caption=f"{spec.label} - AI generated", width="stretch")
                st.download_button("⬇️ AI plan", ai_png, file_name=f"{pid}_{spec.bhk}bhk_ai.png", mime="image/png",
                                   key=f"dl_ai_{pid}_{spec.bhk}", width="stretch")
    if not ai["api_key"]:
        st.caption("🔑 AI images are disabled: no OpenAI API key configured.")


def render_documents_tab(project: Dict, details: pdx.ProjectDetails, pid: str) -> None:
    docs = details.documents + [pdx.Document(**d) for d in st.session_state.get(f"scraped_{pid}", [])]
    for i, doc in enumerate(docs):
        c1, c2 = st.columns([4, 1])
        with c1:
            st.markdown(f"**{DOC_ICONS.get(doc.doc_type, '📄')} {doc.title}** · `{doc.doc_type}`  \n"
                        f"{doc.description}  \n<small>{AVAILABILITY.get(doc.availability, doc.availability)}</small>",
                        unsafe_allow_html=True)
        with c2:
            label = "⬇️ Download" if doc.url.lower().split("?")[0].endswith(".pdf") else "🔗 Open"
            st.link_button(label, doc.url, width="stretch")
    st.caption("ℹ️ MahaRERA protects document downloads with a CAPTCHA, so statutory documents open the official "
               "project page (see its 'Documents' section). Direct PDF links come from scanning a project website.")

    with st.form(f"scan_{pid}", clear_on_submit=False, border=False):
        url = st.text_input("🌐 Scan the project / builder website for brochures & floor plan PDFs",
                            placeholder="https://www.builder.com/project-name", key=f"scan_url_{pid}")
        if st.form_submit_button("Scan website"):
            if not url.strip():
                st.warning("Enter a website URL first.")
            else:
                with st.spinner("Scanning website for documents..."):
                    try:
                        found = pdx.scrape_document_links(url)
                    except (ValueError, requests.RequestException) as exc:
                        st.error(f"Could not scan that site: {exc}")
                    else:
                        st.session_state[f"scraped_{pid}"] = [d.__dict__ for d in found]
                        if found:
                            st.success(f"Found {len(found)} document link(s).")
                            st.rerun()
                        else:
                            st.info("No brochure / floor plan / legal PDFs found on that page.")


def render_advisor_tab(project: Dict, details: pdx.ProjectDetails, pid: str, peers: pd.DataFrame,
                       profile: aa.BuyerProfile) -> None:
    ai = get_openai_config()
    state_key = f"advisor_{pid}"
    if st.button("🤖 Is This Best for Me?", key=f"adv_btn_{pid}", type="primary", width="stretch"):
        with st.spinner("Analysing location, price, builder, legal status and timeline..."):
            st.session_state[state_key] = aa.analyze(project, details, peers, profile,
                                                     api_key=ai["api_key"], model=ai["chat_model"])
    result: Optional[aa.AdvisorResult] = st.session_state.get(state_key)
    if result is None:
        st.caption("Uses your buyer profile from the sidebar (budget, BHK, possession date, purpose).")
        return
    color, icon = VERDICT_STYLE.get(result.rating, ("#555", "ℹ️"))
    stars = "★" * int(result.stars) + ("½" if result.stars % 1 else "") + "☆" * (5 - int(result.stars + 0.5))
    st.markdown(f"""
    <div style="border-left:8px solid {color};background:#fafafa;padding:16px 20px;border-radius:10px;margin:8px 0">
      <div style="font-size:1.6em;font-weight:700;color:{color}">{icon} {result.rating}</div>
      <div style="font-size:1.3em;color:#d4af37">{stars} <span style="color:#333;font-size:.8em">{result.overall:.1f} / 5</span></div>
    </div>""", unsafe_allow_html=True)
    st.write(result.summary)
    for f in result.factors:
        a, b = st.columns([1, 3])
        a.markdown(f"**{f.name}** · {f.score:.1f}/5")
        b.progress(min(1.0, f.score / 5), text=f.summary)
        if f.evidence:
            b.caption(" · ".join(f.evidence))
    p, c = st.columns(2)
    with p:
        st.markdown("**✅ Pros**")
        for x in result.pros or ["-"]:
            st.markdown(f"- {x}")
    with c:
        st.markdown("**⚠️ Cons**")
        for x in result.cons or ["-"]:
            st.markdown(f"- {x}")
    st.markdown("**❓ Ask before you book**")
    for q in result.questions:
        st.markdown(f"- {q}")
    engine = f"AI narrative by {ai['chat_model']}" if result.ai_powered else \
        "Rule-based analysis (add an OpenAI key for an AI-written explanation)"
    st.caption(f"{engine} · scores are rule-based and cached 24h · generated {result.generated_at}. "
               "Not financial or legal advice - verify everything on MahaRERA.")


def render_project_tabs(project: Dict, details: pdx.ProjectDetails, peers: pd.DataFrame,
                        profile: aa.BuyerProfile) -> None:
    pid = str(project.get("reraNumber") or project.get("id"))
    for w in details.warnings:
        st.caption(f"⚠️ {w}")
    
    # Extract data from project documents
    project_name = project.get("name", "Unknown")
    with st.spinner("🔄 Extracting project data from documents..."):
        try:
            doc_urls = []
            if details and hasattr(details, 'documents') and details.documents:
                for doc in details.documents:
                    if hasattr(doc, 'url') and doc.url and isinstance(doc.url, str) and doc.url.endswith('.pdf'):
                        doc_urls.append(doc.url)
            
            extracted = extract_project_data(
                project_name=project_name,
                document_urls=doc_urls
            )
        except Exception as e:
            st.error(f"Error extracting documents: {e}")
            extracted = de.ExtractedProjectData(project_name=project_name, error=str(e))
    
    # Show data confidence indicator
    if extracted.confidence > 0:
        confidence_col1, confidence_col2, confidence_col3 = st.columns([2, 1, 2])
        with confidence_col1:
            confidence_color = "🟢" if extracted.confidence >= 70 else "🟡" if extracted.confidence >= 50 else "🔴"
            st.metric("Data Quality", f"{confidence_color} {extracted.confidence:.0f}%")
        with confidence_col2:
            if extracted.confidence >= 70:
                st.success("Real data")
            elif extracted.confidence >= 50:
                st.info("Partial data")
            else:
                st.warning("Estimates")
        with confidence_col3:
            if extracted.error:
                st.caption(f"⚠️ {extracted.error}")
            elif extracted.confidence >= 70:
                st.caption("From project documents")
            elif extracted.floor_units:
                st.caption("Supplementary data")
            else:
                st.caption("Using benchmarks")
        st.markdown("---")
    
    t_price, t_plans, t_docs, t_ai = st.tabs(["💰 Pricing", "🏗️ Floor Plans", "📄 Documents", "🤖 AI Advisor"])
    with t_price:
        render_pricing_tab(project, details, pid, extracted)
    with t_plans:
        render_floor_plans_tab(project, details, pid, extracted)
    with t_docs:
        render_documents_tab(project, details, pid, extracted)
    with t_ai:
        render_advisor_tab(project, details, pid, peers, profile, extracted)

# ============================================================================
# DATA LOADING WRAPPERS (MahaRERA portal via maharera_data.py)
# ============================================================================
@st.cache_data(ttl=md.CACHE_TTL_SECONDS, show_spinner=False)
def _cached_load(params: md.SearchParams, max_projects: int) -> md.LoadResult:
    """In-memory 24h layer on top of the SQLite cache in maharera_data."""
    return md.load_projects(params, max_projects)


@st.cache_data(ttl=md.CACHE_TTL_SECONDS, show_spinner=False)
def _cached_window(params: md.SearchParams, start: date, end: date, per_date: int) -> md.LoadResult:
    return md.load_completing_between(params, start, end, per_date)


def get_sample_data() -> pd.DataFrame:
    """Bundled offline sample (used only when the MahaRERA portal is unreachable)"""
    return md.sample_result().df

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================
def format_price(price: Optional[int]) -> str:
    """Format price in Indian Rupees"""
    if price is None or pd.isna(price) or not price:
        return "N/A"
    if price >= 10000000:
        return f"₹{price/10000000:.1f} Cr"
    elif price >= 100000:
        return f"₹{price/100000:.1f} L"
    return f"₹{price:,.0f}"

def get_category_badge(category: Optional[str]) -> str:
    """Get HTML badge for category"""
    badges = {
        "new_launch": ("🆕 New Launch", "category-new"),
        "coming_launch": ("⏳ Coming Soon", "category-coming"),
        "under_construction": ("🏗️ Under Construction", "category-construction"),
        "ready_possession": ("✅ Ready Possession", "category-ready"),
        "registered": ("📝 Registered", "category-new"),
        "completed": ("✅ Completed", "category-ready"),
        "revoked": ("⛔ Revoked", "category-coming"),
    }
    if category in badges:
        label, css_class = badges[category]
        return f'<span class="category-badge {css_class}">{label}</span>'
    return f'<span class="category-badge">{category}</span>'

def days_until_completion(completion_date: Optional[str]) -> str:
    """Calculate days until completion"""
    if not completion_date:
        return "N/A"
    try:
        completion = datetime.strptime(completion_date, "%Y-%m-%d")
        days = (completion - datetime.now()).days
        if days < 0:
            return "✅ Completed"
        elif days <= 90:
            return f"⚡ {days} days"
        else:
            return f"⏳ {days} days"
    except:
        return "N/A"

# ============================================================================
# SIDEBAR - SERVER-SIDE (MahaRERA portal) FILTERS
# ============================================================================
st.sidebar.markdown("### 🔍 MahaRERA Search")

with st.sidebar.form("portal_filters"):
    district_name = st.selectbox("District", list(md.DISTRICTS.keys()), key="district_filter")
    pincode_input = st.text_input("📮 Pincode", placeholder="e.g., 411033", max_chars=6, key="pincode_filter")
    keyword_input = st.text_input("🔎 Project name", placeholder="e.g., Atulya", key="keyword_filter")
    status_choice = st.radio("Registration", ["Registered", "Revoked"], horizontal=True, key="reg_status_filter")

    st.markdown("**📅 Completion date**")
    date_mode = st.radio(
        "Completion filter",
        ["Any", "On or before date", "Exactly on date"],
        key="date_mode_filter",
        label_visibility="collapsed",
        help="The portal stores one completion date per project. 'On or before' queries each "
             "month-end up to the chosen date (most projects use month-end dates).",
    )
    completion_date = st.date_input("Date", value=date.today() + timedelta(days=365), key="completion_date_filter")

    max_projects = st.select_slider(
        "Projects to load", options=[500, 1000, 2000, 3000, 5000], value=1000, key="max_projects_filter",
        help="The portal serves up to 5,000 results per search; narrow by pincode for complete coverage.",
    )
    st.form_submit_button("🔍 Search MahaRERA", width="stretch")

pincode_clean = pincode_input.strip()
if pincode_clean and not (pincode_clean.isdigit() and len(pincode_clean) == 6):
    st.sidebar.error("Pincode must be 6 digits.")
    pincode_clean = ""

search_params = md.SearchParams(
    district_id=md.DISTRICTS[district_name],
    pincode=pincode_clean,
    keyword=keyword_input.strip(),
    revoked=(status_choice == "Revoked"),
    completion_date=completion_date.isoformat() if date_mode == "Exactly on date" else "",
)

if st.sidebar.button("🔄 Refresh data now", width="stretch"):
    st.cache_data.clear()
    if md.DB_PATH.exists():
        md.DB_PATH.unlink()

# ============================================================================
# DATA LOADING (cached 24h; portal -> SQLite cache -> stale cache -> sample)
# ============================================================================
with st.spinner("Loading projects from MahaRERA (first load of a large search can take ~30-60s)..."):
    if date_mode == "On or before date":
        window_start = date.today() - timedelta(days=90)
        load_result = _cached_window(search_params, window_start, completion_date, 300)
    else:
        load_result = _cached_load(search_params, max_projects)

df = load_result.df
for warning_text in load_result.warnings:
    st.warning(f"⚠️ {warning_text}")

# ============================================================================
# SIDEBAR - CLIENT-SIDE FILTERS (applied to the loaded projects)
# ============================================================================
st.sidebar.markdown("---")
st.sidebar.markdown("### 🎛️ Refine results")

taluka_options = sorted(t for t in df["locality"].dropna().unique() if t)
selected_talukas = st.sidebar.multiselect("Taluka / Locality", taluka_options, key="taluka_filter")

category_labels = {"registered": "Registered", "under_construction": "Under Construction",
                   "completed": "Completed", "revoked": "Revoked"}
category_options = [c for c in category_labels if c in set(df["category"].dropna())]
selected_categories = st.sidebar.multiselect(
    "Project status", category_options, format_func=lambda c: category_labels[c], key="category_filter")

type_options = sorted(t for t in df["type"].dropna().unique() if t and t != "unknown")
selected_types = []
if type_options:
    selected_types = st.sidebar.multiselect("Project type", [t.title() for t in type_options], key="type_filter")
    selected_types = [t.lower() for t in selected_types]

has_price_data = bool((pd.to_numeric(df["minPrice"], errors="coerce").fillna(0) > 0).any())
price_min = price_max = None
if has_price_data:
    price_range = st.sidebar.slider("Price (₹ Crores)", 0, 50, (0, 50), step=1, key="price_filter")
    price_min = price_range[0] * 10000000 or None
    price_max = price_range[1] * 10000000 if price_range[1] < 50 else None
else:
    st.sidebar.caption("💰 Price & property type are not published in the MahaRERA listing, so those filters appear only when the data has them.")

keyword_refine = st.sidebar.text_input("Builder / project keyword", placeholder="e.g., Lodha", key="refine_keyword")

sort_options = {
    "🕒 Recently modified": ("updatedAt", False),
    "🔤 Project name (A-Z)": ("name", True),
    "🏢 Builder (A-Z)": ("builderName", True),
    "📅 Completion date": ("completionDate", True),
    "💰 Price (Low to High)": ("minPrice", True),
}
selected_sort = st.sidebar.selectbox("Sort by", list(sort_options.keys()), key="sort_filter")
results_per_page = st.sidebar.slider("Projects per page", 5, 50, 12, key="per_page_filter")

st.sidebar.markdown("---")
st.sidebar.markdown("### 🤖 Your buyer profile")
with st.sidebar.expander("Used by the 'Is This Best for Me?' advisor", expanded=False):
    budget_lakhs = st.number_input("Max budget (₹ lakhs, 0 = no limit)", 0, 10000, 0, 5, key="buyer_budget")
    buyer_bhk = st.selectbox("Preferred configuration", ["Any", 1, 2, 3, 4],
                             format_func=lambda b: b if b == "Any" else f"{b} BHK", key="buyer_bhk")
    need_by = st.checkbox("I need possession by a date", key="buyer_need_by")
    possession_date = st.date_input("Possession needed by", value=date.today() + timedelta(days=730),
                                    key="buyer_possession", disabled=not need_by)
    buyer_purpose = st.radio("Purpose", ["Self use", "Investment"], horizontal=True, key="buyer_purpose")
buyer_profile = aa.BuyerProfile(
    budget=budget_lakhs * 1e5 or None,
    bhk=None if buyer_bhk == "Any" else int(buyer_bhk),
    possession_by=possession_date.isoformat() if need_by else None,
    purpose=buyer_purpose,
)
fetch_official = st.sidebar.toggle("Verify each listed project on MahaRERA", value=True, key="fetch_official",
                                   help="Fetches official completion dates, delays and certificate status "
                                        "for the projects on the current page (cached 24h).")

st.sidebar.markdown("---")
st.sidebar.markdown(f"""
### 📊 Information
- **Source**: MahaRERA official portal
- **Cache**: 24 hours
- **Loaded**: {len(df):,} of {load_result.total_available:,} matching
- **Privacy**: No personal data stored
""")

filtered_df = md.apply_filters(df, md.ClientFilters(
    keyword=keyword_refine,
    talukas=tuple(selected_talukas),
    categories=tuple(selected_categories),
    types=tuple(selected_types),
    min_price=price_min,
    max_price=price_max,
))
sort_col, sort_asc = sort_options[selected_sort]
if sort_col in filtered_df.columns:
    filtered_df = filtered_df.sort_values(sort_col, ascending=sort_asc, na_position="last")

# ============================================================================
# MAIN CONTENT - PREMIUM HEADER
# ============================================================================
total_label = f"{load_result.total_available:,}"
st.markdown(f"""
<div class="main-header">
    <h1>🏢 Pune Premium Real Estate</h1>
    <p>Live from the official MahaRERA portal — {total_label} projects match your search</p>
</div>
""", unsafe_allow_html=True)

# Key metrics (computed from the loaded data)
under_construction_count = int((df["category"] == "under_construction").sum())
builders_count = int(df["builderName"].replace("", pd.NA).nunique())
metric_items = [
    ("📍 Matching on MahaRERA", total_label),
    ("📥 Loaded", f"{len(df):,}"),
    ("🏗️ Under Construction (loaded)", f"{under_construction_count:,}"),
    ("🏢 Promoters (loaded)", f"{builders_count:,}"),
]
for col, (label, value) in zip(st.columns(4), metric_items):
    with col:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">{label}</div>
            <div class="metric-value">{value}</div>
        </div>
        """, unsafe_allow_html=True)

st.markdown('<div class="divider"></div>', unsafe_allow_html=True)

# Tabs
tab1, tab2, tab3, tab4 = st.tabs(["🏘️ Projects", "📊 Statistics", "🗺️ Map", "ℹ️ About"])

# ============================================================================
# TAB 1: PROJECTS LISTING WITH FLOOR PLANS
# ============================================================================
with tab1:
    source_notes = {
        "portal": "🟢 Live from MahaRERA",
        "cache": "🟢 MahaRERA data (cached, refreshed every 24h)",
        "stale-cache": "🟡 Cached MahaRERA data (portal temporarily unreachable)",
        "sample": "🔴 Offline sample data (portal unreachable)",
    }
    fetched = load_result.fetched_at.strftime("%d %b %Y %H:%M UTC") if load_result.fetched_at else "n/a"
    st.caption(f"{source_notes.get(load_result.source, load_result.source)} · fetched {fetched}")
    if load_result.total_available > len(df):
        st.info(f"Showing the first {len(df):,} of {load_result.total_available:,} matching projects. "
                "Add a pincode / project name or raise 'Projects to load' to see more.")

    # Display results info
    st.markdown(f"### 📊 Found {len(filtered_df):,} projects")

    page_count = max(1, -(-len(filtered_df) // results_per_page))
    current_page = st.number_input("Page", min_value=1, max_value=page_count, value=1, step=1,
                                   key=f"page_{search_params.key()}") if page_count > 1 else 1
    page_df, _ = md.paginate(filtered_df, int(current_page), results_per_page)
    if page_count > 1:
        st.caption(f"Page {int(current_page)} of {page_count:,}")
    
    if len(filtered_df) == 0:
        st.warning("🔍 No projects found matching your filters. Try adjusting your search criteria!")
    else:
        official_by_id: Dict[int, Optional[pdx.OfficialDetails]] = {}
        if fetch_official:
            page_ids = tuple(i for i in (pdx.project_id_from_url(u) for u in page_df["sourceUrl"]) if i)
            if page_ids:
                with st.spinner("Verifying projects on MahaRERA..."):
                    official_by_id = _official_details(page_ids)

        # Display projects with premium cards
        for idx, project in page_df.iterrows():
            project_dict = _clean_row(project)
            details = pdx.build_project_details(
                project_dict, official_by_id.get(pdx.project_id_from_url(project_dict.get("sourceUrl"))))
            st.markdown(f"""
            <div class="premium-card">
            """, unsafe_allow_html=True)
            
            # Project header with image and basic info
            img_col, info_col = st.columns([1.5, 2])
            
            with img_col:
                if project.get("imageUrl"):
                    st.image(project["imageUrl"], width="stretch", caption=project.get("name"))
                else:
                    st.image("https://via.placeholder.com/400x300?text=No+Image", width="stretch")
            
            with info_col:
                # Title and badges
                st.markdown(f'<div class="project-title">{project["name"]}</div>', unsafe_allow_html=True)
                
                # Category and location badges
                col_badge1, col_badge2 = st.columns([1, 1])
                with col_badge1:
                    st.markdown(get_category_badge(project.get("category")), unsafe_allow_html=True)
                with col_badge2:
                    st.markdown(f'<span class="location-badge">📍 {project.get("locality", "N/A")}</span>', unsafe_allow_html=True)
                
                # Key information rows
                st.markdown(f"""
                <div class="info-row">
                    <div class="info-item">
                        <div class="info-label">Builder</div>
                        <div class="info-value">{project.get('builderName', 'N/A')}</div>
                    </div>
                    <div class="info-item">
                        <div class="info-label">Status</div>
                        <div class="info-value">{project.get('status', 'N/A').title()}</div>
                    </div>
                    <div class="info-item">
                        <div class="info-label">RERA</div>
                        <div class="info-value">{project.get('reraNumber', 'N/A')}</div>
                    </div>
                </div>
                """, unsafe_allow_html=True)
                
                # Price and availability (published price, else labelled benchmark estimate)
                price_col1, price_col2 = st.columns(2)
                pricing = details.pricing
                est = " (est.)" if pricing.basis != "project" else ""
                with price_col1:
                    if pricing.min_price:
                        ppsf = f"**₹{pricing.price_per_sqft:,.0f}/sqft{est}**" if pricing.price_per_sqft else ""
                        st.markdown(f"**💰 Price Range{est}**\n\n"
                                    f"{pdx.format_inr(pricing.min_price)} - {pdx.format_inr(pricing.max_price)}\n\n{ppsf}")
                    else:
                        st.markdown("**💰 Price**\n\nNot published by MahaRERA")

                with price_col2:
                    official = details.official
                    completion = (official.completion_date if official and official.completion_date
                                  else project_dict.get("completionDate"))
                    delay = f" · ⚠️ delayed {official.delay_months} mo" if official and official.delay_months else ""
                    units = (f"{pricing.available_units if pricing.available_units is not None else '?'} / "
                             f"{pricing.total_units} Units\n\n" if pricing.total_units else "")
                    st.markdown(f"**🏢 Availability & ⏳ Completion**\n\n{units}"
                                f"{days_until_completion(completion)}{delay}")

            st.markdown("---")

            # Pricing / Floor Plans / Documents / AI Advisor
            render_project_tabs(project_dict, details, df, buyer_profile)
            
            st.markdown("---")
            
            # Expandable detailed information
            with st.expander("📋 Detailed Project Information"):
                detail_col1, detail_col2, detail_col3 = st.columns(3)
                
                with detail_col1:
                    st.markdown("""
                    <div class="info-row">
                        <div class="info-item">
                            <div class="info-label">Type</div>
                            <div class="info-value" style="font-size: 1.1em;">{}</div>
                        </div>
                    </div>
                    """.format(project.get('type', 'N/A').title()), unsafe_allow_html=True)
                    st.write(f"**District**: {project.get('district', 'N/A')}")
                    st.write(f"**Expected Completion**: {project.get('completionDate', 'N/A')}")
                    if details.official:
                        st.write(f"**MahaRERA type**: {details.official.project_type or 'N/A'}")
                        st.write(f"**Portal status**: {details.official.status} / {details.official.current_status}")
                        st.write(f"**Registered on**: {details.official.registration_date or 'N/A'}")
                
                with detail_col2:
                    st.write(f"**Address**: {project.get('address', 'N/A')}")
                    st.write(f"**Pincode**: {project.get('pincode', 'N/A')}")
                    st.write(f"**Last Updated**: {str(project.get('updatedAt') or 'N/A')[:10]}")
                
                with detail_col3:
                    st.write(f"**Data Synced**: {str(project.get('syncedAt') or 'N/A')[:10]}")
                    st.write(f"**Source**: {project.get('source', 'N/A')}")
                    if project.get("sourceUrl"):
                        st.link_button(
                            "🔗 View on MahaRERA",
                            project["sourceUrl"],
                            width="stretch"
                        )
            
            st.markdown('</div>', unsafe_allow_html=True)
            st.markdown('<div class="divider"></div>', unsafe_allow_html=True)

# ============================================================================
# TAB 2: STATISTICS
# ============================================================================
with tab2:
    # Statistics reflect the currently filtered projects
    df_stats = filtered_df
    st.success(f"📊 Statistics for {len(df_stats):,} MahaRERA projects")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Total Projects", len(df_stats))
    
    with col2:
        # Try to show district count
        if 'district' in df_stats.columns:
            districts = df_stats["district"].nunique()
            st.metric("Districts", f"{districts}")
        else:
            st.metric("Projects Loaded", len(df_stats))
    
    with col3:
        st.metric("Registered", f"{int((df_stats['status'] == 'registered').sum()):,}")
    
    with col4:
        st.metric("Under Construction", f"{int((df_stats['category'] == 'under_construction').sum()):,}")
    
    st.markdown("---")
    
    # Status breakdown (from MahaRERA)
    st.markdown("### Projects by Status")
    if len(df_stats):
        status_counts = df_stats["category"].value_counts()
        col1, col2 = st.columns(2)
        with col1:
            st.bar_chart(status_counts)
        with col2:
            st.dataframe(status_counts, width="stretch")
    
    st.markdown("---")
    
    # District/Locality breakdown
    st.markdown("### Projects by District/Locality")
    if 'locality' in df_stats.columns:
        locality_counts = df_stats["locality"].value_counts().head(10)
        st.bar_chart(locality_counts)
    
    st.markdown("---")
    
    # Price statistics (if available)
    st.markdown("### Price Statistics (where available)")
    if 'minPrice' in df_stats.columns:
        price_col1, price_col2, price_col3 = st.columns(3)
        with price_col1:
            min_val = df_stats["minPrice"].min()
            st.metric("Min Price Range", format_price(int(min_val)) if not pd.isna(min_val) else "N/A")
        with price_col2:
            max_val = df_stats["maxPrice"].max() if 'maxPrice' in df_stats.columns else df_stats["minPrice"].max()
            st.metric("Max Price Range", format_price(int(max_val)) if not pd.isna(max_val) else "N/A")
        with price_col3:
            if 'pricePerSqft' in df_stats.columns:
                avg_sqft = df_stats['pricePerSqft'].mean()
                st.metric("Avg Price/SqFt", f"₹{avg_sqft:,.0f}" if not pd.isna(avg_sqft) else "N/A")
            else:
                st.metric("Projects Analyzed", len(df_stats))

# ============================================================================
# TAB 3: MAP
# ============================================================================
with tab3:
    st.markdown("### 🗺️ Project Locations")
    
    df_map = filtered_df
    st.info(f"🗺️ Showing {len(df_map):,} projects")
    
    if len(df_map) > 0:
        # Check which columns exist
        if "lat" in df_map.columns and "lng" in df_map.columns:
            # Has coordinates
            map_data = df_map[["lat", "lng"]].dropna().rename(
                columns={"lat": "latitude", "lng": "longitude"}
            )
        elif "latitude" in df_map.columns and "longitude" in df_map.columns:
            # Different column names
            map_data = df_map[["latitude", "longitude"]].dropna()
        else:
            # No coordinates - use Pune default
            st.warning("⚠️ Location coordinates not in dataset. Showing Pune center.")
            map_data = pd.DataFrame({
                'latitude': [18.5204],
                'longitude': [73.8567]
            })
        
        # Display map
        if len(map_data) > 0:
            st.map(map_data, zoom=11, width="stretch")
            st.info("💡 Zoom in/out to explore projects.")
        else:
            st.warning("No coordinates available for mapping.")
    else:
        st.warning("No location data available for map display.")

# ============================================================================
# TAB 4: ABOUT
# ============================================================================
with tab4:
    st.markdown("""
    ## About Pune Real Estate Aggregator
    
    ### 🌟 Features
    - **Live MahaRERA data**: Browse registered (and revoked) projects across Pune, 1,000+ at a time
    - **MahaRERA-style filters**: Pincode, project name, taluka, status, completion date
    - **Interactive Map**: Visualize projects on an interactive map
    - **24-hour cache**: Fast repeat searches, automatic fallback when the portal is down
    - **Official verification**: Completion date, delays, certificate & lapse status from MahaRERA's public API
    - **Pricing & EMI**: Published prices, or clearly-labelled pincode benchmark estimates, with an EMI calculator
    - **Dynamic floor plans**: To-scale schematics per BHK + DALL-E 3 AI plans from the carpet area & room mix
    - **Documents**: Registration certificate, layout, agreement & brochure links + website PDF scanner
    - **AI Advisor**: "Is This Best for Me?" - location, price, builder, legal & timeline scoring with an AI explanation
    - **Mobile Responsive**: Fully optimized for all devices
    - **100% Open Source**: MIT Licensed, no vendor lock-in
    
    ### 📊 Data Source
    - **MahaRERA official portal** - maharera.maharashtra.gov.in public project search
    - **MahaRERA public project API** - official project details (no login)
    - **OpenAI** (optional) - DALL-E 3 floor plans and advisor narrative
    - **Leaflet + OpenStreetMap** - Maps (Free)
    
    ### 🛠️ Tech Stack
    - **Frontend**: Streamlit (Python)
    - **Data Storage**: SQLite 24h cache (projects, official details, AI analysis) + 24h on-disk image cache
    - **Maps**: OpenStreetMap
    
    ### 📋 Project Status
    | Status | Description |
    |--------|-------------|
    | 📝 Registered | Registered with MahaRERA (completion date not in listing) |
    | 🏗️ Under Construction | Completion date is in the future |
    | ✅ Completed | Completion date has passed |
    | ⛔ Revoked | Registration revoked |
    
    ### 🔒 Security & Privacy
    - ✅ No personal data storage
    - ✅ No tracking or analytics
    - ✅ No external authentication
    - ✅ All data is public (RERA data)
    
    ### 📞 Support
    - GitHub Issues: Coming soon
    - Email: hello@punerealty.com
    - Website: https://punerealty.com
    
    ### ⚖️ Legal & Attribution
    - **License**: MIT License
    - **Data License**: Public MahaRERA registry records
    - **Disclaimer**: This is an aggregator. Always verify with official MahaRERA website.
    
    ### 🚀 Roadmap
    **Phase 2**
    - User accounts & authentication
    - Save favorite projects
    - Property comparison tool
    - Price trend analysis
    - Possession delay alerts
    
    **Phase 3**
    - Mobile apps (React Native)
    - Advanced search (NLP)
    - AI-powered recommendations
    - Virtual tours
    - Lead management CRM
    
    ### 🤝 Contributing
    Contributions welcome! 
    - Fork the repository
    - Create a feature branch
    - Commit changes
    - Push to branch
    - Open a Pull Request
    
    ---
    
    **Made with ❤️ for Pune's Real Estate Community**
    
    *Version: 1.0.0 | Status: Production Ready | Last Updated: December 23, 2026*
    """)

# ============================================================================
# FOOTER
# ============================================================================
st.markdown("---")
st.markdown("""
<div style="text-align: center; padding: 20px; color: gray;">
    <p>🏠 Pune Real Estate Aggregator | <a href="https://github.com">GitHub</a> | 
    <a href="https://maharera.maharashtra.gov.in">MahaRERA</a></p>
    <p>© 2026 All Rights Reserved | CC BY 4.0 (Data) | MIT License (Code)</p>
    <p>Built with Streamlit | Hosted on Streamlit Cloud</p>
</div>
""", unsafe_allow_html=True)
