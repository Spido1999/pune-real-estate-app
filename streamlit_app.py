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
from openai import OpenAI
import maharera_data as md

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
# AI & FLOOR PLAN GENERATION FUNCTIONS
# ============================================================================
@st.cache_data
def get_ai_floor_plans(project_name: str, units_count: int) -> Dict[str, str]:
    """
    Get AI-generated floor plans for a project.
    This integrates with AI image generation APIs like:
    - OpenAI DALL-E (https://openai.com/dall-e-3/)
    - Midjourney API
    - Stability AI API
    
    For now, returns mock data with floor plan descriptions.
    Replace the API calls with actual implementations.
    """
    floor_plans = {
        "1bhk": {
            "name": "1 BHK",
            "sqft": "500-650",
            "rooms": "1 Bed, 1 Bath, Kitchen, Living",
            "prompt": f"Premium 1BHK floor plan for {project_name} - modern luxury apartment layout with bedroom, bathroom, kitchen and living area, minimalist design, top view architectural drawing, 3D visualization",
            "image_url": "https://via.placeholder.com/300x250?text=1BHK+Floor+Plan"
        },
        "2bhk": {
            "name": "2 BHK",
            "sqft": "900-1100",
            "rooms": "2 Beds, 2 Baths, Kitchen, Living, Balcony",
            "prompt": f"Premium 2BHK floor plan for {project_name} - luxury apartment with 2 bedrooms, 2 bathrooms, modern kitchen, spacious living area, balcony, minimalist interior design",
            "image_url": "https://via.placeholder.com/300x250?text=2BHK+Floor+Plan"
        },
        "3bhk": {
            "name": "3 BHK",
            "sqft": "1400-1600",
            "rooms": "3 Beds, 2 Baths, Kitchen, Living, Study, Balcony",
            "prompt": f"Premium 3BHK floor plan for {project_name} - luxury apartment with 3 bedrooms, study room, 2 bathrooms, luxury kitchen, spacious living area, terrace design",
            "image_url": "https://via.placeholder.com/300x250?text=3BHK+Floor+Plan"
        },
        "4bhk": {
            "name": "4 BHK",
            "sqft": "2000-2400",
            "rooms": "4 Beds, 3 Baths, Kitchen, Living, Study, Gym, Balcony",
            "prompt": f"Premium 4BHK floor plan for {project_name} - luxury penthouse with 4 bedrooms, study, gym, 3 bathrooms, chef's kitchen, grand living areas, expansive terrace",
            "image_url": "https://via.placeholder.com/300x250?text=4BHK+Floor+Plan"
        }
    }
    return floor_plans

@st.cache_data
def generate_ai_floor_plan_image(prompt: str, api_key: Optional[str] = None) -> Optional[str]:
    """
    Generate floor plan image using OpenAI DALL-E API
    
    Returns the image URL or None if generation fails
    """
    try:
        if not api_key:
            # Try to get from Streamlit secrets
            api_key = st.secrets.get("openai", {}).get("api_key")
        
        if not api_key:
            st.error("🔑 OpenAI API key not configured. Please add it to .streamlit/secrets.toml")
            return None
        
        client = OpenAI(api_key=api_key)
        
        response = client.images.generate(
            model="dall-e-3",
            prompt=prompt,
            size="1024x1024",
            quality="hd",
            n=1
        )
        
        return response.data[0].url
    except Exception as e:
        st.error(f"❌ AI Image Generation Error: {str(e)}")
        return None

def render_floor_plans(project_data: Dict) -> None:
    """Render floor plans for a project with premium styling"""
    floor_plans = get_ai_floor_plans(project_data.get("name", "Project"), 1)
    
    st.markdown("### 🏗️ Available Floor Plans")
    
    # Create grid of floor plans
    cols = st.columns(len(floor_plans))
    
    for idx, (key, plan) in enumerate(floor_plans.items()):
        with cols[idx]:
            st.markdown(f"""
            <div class="floor-plan-card">
                <div class="floor-plan-title">{plan['name']}</div>
                <img src="{plan['image_url']}" width="100%" style="border-radius: 8px; margin: 10px 0;">
                <div class="floor-plan-details">
                    <strong>Area:</strong> {plan['sqft']} sqft<br>
                    <strong>Layout:</strong> {plan['rooms']}
                </div>
            </div>
            """, unsafe_allow_html=True)
            
            # Option to generate AI image
            if st.button(f"🎨 Generate AI Image", key=f"ai_gen_{key}_{project_data.get('id')}"):
                with st.spinner(f"Generating {plan['name']} floor plan..."):
                    api_key = st.secrets.get("openai", {}).get("api_key")
                    image_url = generate_ai_floor_plan_image(plan['prompt'], api_key)
                    
                    if image_url:
                        st.success(f"✅ {plan['name']} floor plan generated!")
                        st.image(image_url, caption=f"{plan['name']} - AI Generated", width=300)
                    else:
                        st.warning(f"Could not generate {plan['name']} floor plan. Check API configuration.")

# ============================================================================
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
    st.form_submit_button("🔍 Search MahaRERA", use_container_width=True)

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

if st.sidebar.button("🔄 Refresh data now", use_container_width=True):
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
        # Display projects with premium cards
        for idx, project in page_df.iterrows():
            st.markdown(f"""
            <div class="premium-card">
            """, unsafe_allow_html=True)
            
            # Project header with image and basic info
            img_col, info_col = st.columns([1.5, 2])
            
            with img_col:
                if project.get("imageUrl"):
                    st.image(project["imageUrl"], use_container_width=True, caption=project.get("name"))
                else:
                    st.image("https://via.placeholder.com/400x300?text=No+Image", use_container_width=True)
            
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
                
                # Price and availability (not published in the MahaRERA listing)
                price_col1, price_col2 = st.columns(2)
                has_price = pd.notna(project.get('minPrice')) and project.get('minPrice')
                with price_col1:
                    if has_price:
                        st.markdown(f"""
                        **💰 Price Range**
                        
                        {format_price(project.get('minPrice'))} - {format_price(project.get('maxPrice'))}
                        
                        **₹{project.get('pricePerSqft', 0):,.0f}/sqft**
                        """)
                    else:
                        st.markdown("**💰 Price**\n\nNot published by MahaRERA")
                
                with price_col2:
                    if pd.notna(project.get('totalUnits')):
                        st.markdown(f"""
                        **🏢 Availability**
                        
                        {project.get('availableUnits', 0):.0f} / {project.get('totalUnits', 0):.0f} Units
                        
                        **⏳ Completion**: {days_until_completion(project.get('completionDate'))}
                        """)
                    else:
                        st.markdown(f"**⏳ Completion**\n\n{days_until_completion(project.get('completionDate'))}")
            
            st.markdown("---")
            
            # Floor plans section
            render_floor_plans(project)
            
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
                            use_container_width=True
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
            st.dataframe(status_counts, use_container_width=True)
    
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
            st.map(map_data, zoom=11, use_container_width=True)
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
    - **Mobile Responsive**: Fully optimized for all devices
    - **100% Open Source**: MIT Licensed, no vendor lock-in
    
    ### 📊 Data Source
    - **MahaRERA official portal** - maharera.maharashtra.gov.in public project search
    - **Leaflet + OpenStreetMap** - Maps (Free)
    
    ### 🛠️ Tech Stack
    - **Frontend**: Streamlit (Python)
    - **Data Storage**: SQLite 24h cache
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
