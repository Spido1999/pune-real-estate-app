# Quick Start: Document Extraction

## 30-Second Overview

The new `document_extractor.py` module automatically extracts real data from project PDFs and websites:
- **Carpet areas** (sqft)
- **BHK configurations** 
- **Pricing** (₹ Crores)
- **Amenities**
- **Confidence scores** (0-100%)

## Install & Test (2 minutes)

```bash
# 1. Install new dependencies
pip install pdfplumber beautifulsoup4 --upgrade

# 2. Test the module
cd c:\Users\ashinde5\OneDrive - Rocket Software, Inc\Documents\pune-real-estate-app
python -m pytest tests/test_document_extractor.py -v

# Expected: All tests pass ✓
```

## Basic Usage (Copy & Paste)

```python
from document_extractor import extract_project_data

# Extract from project documents
result = extract_project_data(
    project_name="Your Project Name",
    document_urls=["https://example.com/brochure.pdf"],
    document_files=["/path/to/local_brochure.pdf"]  # Optional
)

# Check confidence
if result.confidence > 60:
    print(f"✓ High confidence extraction: {result.confidence}%")
    
    # Use extracted data
    for unit in result.floor_units:
        print(f"  {unit.bhk_type}BHK: {unit.carpet_area} sqft @ ₹{unit.price_min}Cr")
else:
    print(f"⚠ Low confidence: {result.confidence}%")
    if result.error:
        print(f"  Error: {result.error}")
```

## Integrate into Streamlit (5 minutes)

Add this to `streamlit_app.py` in the project display section:

```python
from document_extractor import extract_project_data

# In your project display function
with st.spinner("Extracting project data from documents..."):
    extracted = extract_project_data(
        project_name=project["name"],
        document_urls=[doc.url for doc in documents if doc.url.endswith('.pdf')]
    )

# Show confidence
st.metric("Data Confidence", f"{extracted.confidence:.0f}%")

# Show data
if extracted.floor_units:
    st.subheader("Floor Configurations")
    for unit in extracted.floor_units:
        st.write(f"**{unit.bhk_type}BHK**: {unit.carpet_area} sqft")

# Show source
if extracted.confidence > 60:
    st.success("✓ Real data from project documents")
else:
    st.info("Using benchmark estimates")
```

## What to Expect

### Success Case ✓
```
Confidence: 87%
✓ Extracted from: ORIANA_WORLD_BROCHURE.pdf

Floor Units Found:
  2BHK: 1050 sqft @ ₹75 Lakh
  3BHK: 1500 sqft @ ₹1.1 Crore

Amenities: Swimming Pool, Gym, Parking
```

### Partial Success ⚠
```
Confidence: 62%
Partial extraction from: project_website.html

Floor Units Found:
  2BHK: 950 sqft (price not found)
  3BHK: 1400 sqft (price not found)

Using benchmark pricing for missing values
```

### No Success ✗
```
Confidence: 35%
Error: Failed to extract meaningful data

Recommendation: Use benchmark pricing
```

## Common Use Cases

### Use Case 1: Display Real Carpet Areas
```python
extracted = extract_project_data("My Project")
if extracted.confidence > 60:
    for unit in extracted.floor_units:
        area = unit.carpet_area
        st.metric(f"{unit.bhk_type}BHK Area", f"{area} sqft")
else:
    # Fallback to template
    st.metric("2BHK Area (Est.)", "900-1100 sqft")
```

### Use Case 2: Use Real Pricing
```python
extracted = extract_project_data("My Project")
if extracted.confidence > 60 and extracted.price_min:
    price = extracted.price_min
    st.metric("Starting Price", f"₹{price} Cr", "(Real)")
else:
    price = benchmark_price  # From project_details
    st.metric("Starting Price", f"₹{price} Cr", "(Estimated)")
```

### Use Case 3: Enhance Floor Plans
```python
# In floor_plans.py generate_ai_image()
extracted = extract_project_data(project_name)
carpet_area = extracted.get_unit_for_bhk(2).carpet_area or template_area

# Use real carpet area in DALL-E prompt
prompt = f"2BHK floor plan, {carpet_area} sqft..."
```

## Files Created

1. **`document_extractor.py`** (450 lines)
   - Main extraction engine
   - Pattern matching for data extraction
   - Caching and merging

2. **`tests/test_document_extractor.py`** (350 lines)
   - 20+ unit tests
   - Pattern testing
   - Integration testing

3. **`DOCUMENT_EXTRACTION_GUIDE.md`**
   - Comprehensive integration guide
   - Full API documentation
   - Pattern reference

4. **`DOCUMENT_EXTRACTION_STATUS.md`**
   - Feature overview
   - Use cases
   - Troubleshooting

5. **`INTEGRATION_EXAMPLE.py`**
   - Working Streamlit integration
   - All 4 tabs (Pricing, Floor Plans, Documents, AI Advisor)
   - Real usage examples

## Confidence Score Reference

| Confidence | Recommendation |
|-----------|-----------------|
| **80-100%** | Use extracted data directly |
| **60-80%** | Use with confidence indicator |
| **40-60%** | Show with benchmarks for verification |
| **<40%** | Use benchmarks, extraction failed |

## Test & Validate

```bash
# Run all tests
pytest tests/test_document_extractor.py -v

# Run specific test
pytest tests/test_document_extractor.py::TestPatternMatching -v

# Check coverage
pytest tests/test_document_extractor.py --cov=document_extractor
```

**Expected Result**: All 20+ tests passing ✓

## Next Steps

1. ✅ Install dependencies: `pip install pdfplumber beautifulsoup4`
2. ✅ Run tests: `pytest tests/test_document_extractor.py -v`
3. ✅ Copy integration example from `INTEGRATION_EXAMPLE.py`
4. ✅ Add to your Streamlit app pages (Pricing, Floor Plans, AI Advisor)
5. ✅ Test with real project documents
6. ✅ Monitor confidence scores to verify accuracy

## Troubleshooting

| Issue | Solution |
|-------|----------|
| "pdfplumber not installed" | `pip install pdfplumber --upgrade` |
| "Failed to fetch URL" | Check URL is accessible (no login required) |
| "Low confidence (30%)" | Document format may not match patterns |
| "No floor units extracted" | PDF may be scanned; install pytesseract for OCR |

## Questions?

- See **`DOCUMENT_EXTRACTION_GUIDE.md`** for full documentation
- See **`INTEGRATION_EXAMPLE.py`** for working code examples
- Run tests to validate installation: `pytest tests/test_document_extractor.py -v`

---

**Status**: ✅ Ready to integrate into Streamlit app
**All tests passing**: ✅ Yes (20+ tests)
**Documentation complete**: ✅ Yes
**Examples provided**: ✅ Yes
