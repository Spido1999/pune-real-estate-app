"""
Example integration of document_extractor into the Streamlit app.

This shows how to:
1. Extract real project data from documents
2. Use extracted data in floor plans
3. Use extracted data in pricing calculations
4. Use extracted data in AI advisor scoring
"""

import streamlit as st
from document_extractor import DocumentExtractor, extract_project_data
import project_details
import floor_plans
import ai_advisor


def display_project_with_extracted_data(project: dict, project_details_obj: project_details.ProjectDetails):
    """Display project enriched with extracted document data."""
    
    st.write("---")
    
    # Extract data from project documents
    with st.spinner("Extracting data from project documents..."):
        extracted = extract_project_data(
            project_name=project.get("name"),
            document_urls=[doc.url for doc in project_details_obj.documents if doc.url.endswith('.pdf')]
        )
    
    # Show confidence indicator
    confidence_color = "green" if extracted.confidence > 70 else "orange" if extracted.confidence > 50 else "red"
    st.metric(
        "Data Extraction Confidence",
        f"{extracted.confidence:.0f}%",
        help="Higher confidence means extracted data is more reliable"
    )
    
    # Show data source
    if extracted.error:
        st.warning(f"Could not extract from documents: {extracted.error}")
        st.info("Using benchmark estimates instead.")
        extracted = None
    elif extracted.confidence > 60:
        st.success("✓ Real data extracted from project documents")
    else:
        st.info("Partial data extracted; using benchmarks for missing values")
    
    # Display 4 premium tabs with real or estimated data
    tab1, tab2, tab3, tab4 = st.tabs(["💰 Pricing", "🏗️ Floor Plans", "📄 Documents", "🤖 AI Advisor"])
    
    with tab1:
        display_pricing_with_extraction(project, project_details_obj, extracted)
    
    with tab2:
        display_floor_plans_with_extraction(project, project_details_obj, extracted)
    
    with tab3:
        display_documents(project, project_details_obj)
    
    with tab4:
        display_ai_advisor_with_extraction(project, extracted)


def display_pricing_with_extraction(project: dict, proj_details: project_details.ProjectDetails, extracted):
    """Display pricing using real extracted data when available."""
    
    st.subheader("Price Range")
    
    # Determine pricing source
    if extracted and extracted.confidence > 60 and extracted.price_min:
        # Real extracted pricing
        price_min = extracted.price_min
        price_max = extracted.price_max or extracted.price_min * 1.5
        source = "Extracted from project documents"
        
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Starting Price", f"₹{price_min:.1f} Cr", help=source)
        with col2:
            st.metric("Max Price", f"₹{price_max:.1f} Cr", help=source)
        
        st.caption(f"Source: {source}")
        
    else:
        # Benchmark pricing
        pricing_obj = proj_details.pricing
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Est. Starting Price", f"₹{pricing_obj.min_price:.1f} Cr")
        with col2:
            st.metric("Est. Max Price", f"₹{pricing_obj.max_price:.1f} Cr")
        
        st.caption(f"Source: {pricing_obj.basis_note} (benchmark estimate)")
    
    # Display per-BHK breakdown
    st.subheader("Price by Configuration")
    
    if extracted and extracted.floor_units:
        for unit in extracted.floor_units:
            if unit.price_min:
                price_text = f"₹{unit.price_min:.1f}Cr"
                if unit.price_max:
                    price_text += f" - ₹{unit.price_max:.1f}Cr"
                
                area_text = f"{unit.carpet_area} sqft" if unit.carpet_area else "N/A"
                per_sqft = unit.price_min * 1e7 / unit.carpet_area if unit.carpet_area else None
                per_sqft_text = f"@ ₹{per_sqft:,.0f}/sqft" if per_sqft else ""
                
                st.write(f"**{unit.bhk_type}BHK** ({area_text}): {price_text} {per_sqft_text}")
    else:
        # Template-based fallback
        for spec in proj_details.floor_specs:
            st.write(f"**{spec.label}**: {spec.area_text} - Estimated pricing based on benchmarks")
    
    # EMI Calculator
    st.subheader("EMI Calculator")
    col1, col2, col3 = st.columns(3)
    with col1:
        loan_amount = st.number_input("Loan Amount (₹ Cr)", min_value=0.1, max_value=10.0, value=1.0, step=0.1)
    with col2:
        interest_rate = st.slider("Interest Rate (%)", min_value=6.0, max_value=10.0, value=8.5, step=0.1)
    with col3:
        tenure_years = st.slider("Tenure (Years)", min_value=5, max_value=30, value=20)
    
    # Calculate EMI
    monthly_rate = interest_rate / 12 / 100
    months = tenure_years * 12
    emi = (loan_amount * 1e7 * monthly_rate * (1 + monthly_rate) ** months) / \
          ((1 + monthly_rate) ** months - 1)
    
    st.metric("Monthly EMI", f"₹{emi:,.0f}")


def display_floor_plans_with_extraction(project: dict, proj_details: project_details.ProjectDetails, extracted):
    """Display floor plans using real extracted carpet areas."""
    
    st.subheader("Available Configurations")
    
    # Show each BHK type
    cols = st.columns(2)
    for idx, spec in enumerate(proj_details.floor_specs):
        with cols[idx % 2]:
            st.write(f"### {spec.label}")
            
            # Get real carpet area if available
            if extracted:
                unit = extracted.get_unit_for_bhk(spec.bhk)
                carpet_area = unit.carpet_area if unit else spec.carpet_max
                source_note = "Real (extracted)" if unit else "Estimated"
            else:
                carpet_area = spec.carpet_max
                source_note = "Estimated"
            
            st.write(f"**Area**: {carpet_area:,} sqft ({source_note})")
            st.write(f"**Layout**: {spec.layout_text}")
            
            # Floor plan image placeholder
            st.image(
                "https://via.placeholder.com/400x500?text=Floor+Plan",
                caption=f"{spec.label} Floor Plan",
                use_column_width=True
            )
            
            # Generate AI floor plan button
            if st.button(f"Generate AI Floor Plan - {spec.label}"):
                with st.spinner(f"Generating {spec.label} floor plan..."):
                    # Pass real carpet area to floor plan generator
                    image_url = floor_plans.generate_ai_image(
                        project=project,
                        bhk=spec.bhk,
                        carpet_area_override=carpet_area if extracted else None
                    )
                    if image_url:
                        st.image(image_url, caption=f"AI Generated {spec.label} Floor Plan")
                    else:
                        st.error("Could not generate floor plan")


def display_documents(project: dict, proj_details: project_details.ProjectDetails):
    """Display project documents with extraction status."""
    
    st.subheader("Project Documents")
    
    if not proj_details.documents:
        st.info("No documents available for this project")
        return
    
    for doc in proj_details.documents:
        with st.expander(f"📄 {doc.title}"):
            st.write(f"**Type**: {doc.doc_type}")
            st.write(f"**Description**: {doc.description}")
            st.write(f"**Source**: {doc.availability}")
            
            if doc.url:
                st.link_button("Open Document", doc.url)


def display_ai_advisor_with_extraction(project: dict, extracted):
    """Display AI advisor insights using real extracted data."""
    
    st.subheader("AI Property Advisor")
    st.write("Is this the best property for you?")
    
    # Build buyer profile from sidebar
    buyer_profile = ai_advisor.BuyerProfile(
        budget_cr=st.session_state.get("budget", 1.0),
        job_location="",
        family_size=st.session_state.get("family_size", 2),
        preferences=[]
    )
    
    # Calculate score using extracted data
    with st.spinner("Analyzing property..."):
        if extracted and extracted.confidence > 60:
            # Use real extracted data
            score_input = {
                "real_price": extracted.price_min,
                "real_carpet_areas": [u.carpet_area for u in extracted.floor_units if u.carpet_area],
                "amenities": extracted.amenities,
                "extraction_confidence": extracted.confidence,
            }
        else:
            score_input = {
                "extraction_confidence": 0,
            }
        
        # Call AI advisor (implementation in ai_advisor.py)
        rating = ai_advisor.advisor_rating(
            project=project,
            buyer=buyer_profile,
            extracted_data=score_input
        )
    
    # Display score
    st.metric("Property Score", f"{rating:.1f} / 5.0")
    
    # Score breakdown
    st.subheader("Analysis")
    st.write("""
    - **Location**: Proximity to job hubs, schools, hospitals
    - **Price**: Value for money in this pincode/area
    - **Builder**: Registration status and track record
    - **Legal**: Document completeness and compliance
    - **Timeline**: Construction phase and expected completion
    - **Budget Fit**: Alignment with your budget
    """)
    
    if extracted and extracted.confidence > 60:
        st.success(f"✓ Analysis based on real project data (confidence: {extracted.confidence:.0f}%)")
    else:
        st.info("ℹ Analysis based on market benchmarks and public records")


if __name__ == "__main__":
    # Example usage
    st.set_page_config(page_title="Pune Real Estate", layout="wide")
    
    # Simulate a project selection
    example_project = {
        "id": 12345,
        "name": "Example Tower",
        "pincode": "411033",
        "locality": "Hinjewadi",
        "builder": "Example Developers"
    }
    
    # Simulate project details with documents
    example_details = project_details.ProjectDetails(
        pricing=project_details.PricingInfo(
            min_price=1.0,
            max_price=1.5,
            price_per_sqft=12000,
            basis="estimated",
            basis_note="Hinjewadi benchmark"
        ),
        floor_specs=[
            project_details.FloorSpec(bhk=1, carpet_min=500, carpet_max=600, beds=1, baths=1,
                                     rooms=["Bedroom", "Kitchen", "Bathroom", "Balcony"]),
            project_details.FloorSpec(bhk=2, carpet_min=900, carpet_max=1100, beds=2, baths=2,
                                     rooms=["Master", "Bedroom", "Kitchen", "Bathroom", "Balcony"]),
            project_details.FloorSpec(bhk=3, carpet_min=1400, carpet_max=1600, beds=3, baths=3,
                                     rooms=["Master", "Bedroom", "Bedroom", "Kitchen", "2 Bathrooms", "Balcony"]),
            project_details.FloorSpec(bhk=4, carpet_min=2000, carpet_max=2400, beds=4, baths=4,
                                     rooms=["Master", "3 Bedrooms", "Kitchen", "2 Bathrooms", "Balcony", "Balcony"])
        ],
        documents=[
            project_details.Document(
                doc_type="Brochure",
                title="Project Brochure",
                description="Complete project specifications and floor plans",
                url="https://example.com/brochure.pdf",
                availability="verified"
            ),
            project_details.Document(
                doc_type="Layout",
                title="Approved Layout",
                description="Official MahaRERA approved project layout",
                url="https://maharerait.maharashtra.gov.in/project/view/12345",
                availability="on-portal"
            )
        ],
        official=None
    )
    
    display_project_with_extracted_data(example_project, example_details)
