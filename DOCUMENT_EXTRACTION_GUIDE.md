# Document Extraction Module Integration Guide

## Overview

The **document_extractor.py** module provides intelligent extraction of project data from PDFs and websites. It automatically extracts:

- **Carpet areas** (sqft)
- **BHK configurations** (1BHK, 2BHK, 3BHK, 4BHK)
- **Pricing** (in Crores and per-sqft)
- **Amenities** (gym, pool, parking, etc.)
- **Confidence scores** for extracted data

This complements the existing project_details.py by providing **real project data** extracted from builder documents instead of relying solely on market benchmarks.

---

## Module Architecture

### Core Classes

#### **ExtractedFloorUnit**
Represents a single floor configuration extracted from a document.

```python
@dataclass
class ExtractedFloorUnit:
    bhk_type: int                      # 1, 2, 3, or 4
    carpet_area: Optional[float]       # sqft
    buildup_area: Optional[float]      # sqft
    price_min: Optional[float]         # Crores
    price_max: Optional[float]         # Crores
    amenities: List[str]              # List of amenities
    source_text: str                   # Raw text this was extracted from
```

#### **ExtractedProjectData**
Aggregated extraction result for a complete project.

```python
@dataclass
class ExtractedProjectData:
    project_name: str
    source_url: Optional[str]          # URL extracted from (if web)
    source_file: Optional[str]         # File path extracted from (if PDF)
    extraction_date: datetime
    
    floor_units: List[ExtractedFloorUnit]  # All detected floor units
    
    # Aggregated pricing (min/max across all units)
    price_min: Optional[float]         # Crores
    price_max: Optional[float]         # Crores
    price_per_sqft: Optional[float]    # ₹/sqft
    
    amenities: List[str]              # List of amenities
    confidence: float                  # 0-100 confidence score
    raw_text: Optional[str]            # Raw extracted text (for debugging)
    error: Optional[str]               # Error details if extraction failed
```

#### **DocumentExtractor**
Main extraction engine with caching support.

```python
class DocumentExtractor:
    def __init__(self, cache_ttl_seconds: int = 7 * 24 * 60 * 60):
        # 7-day cache TTL by default
    
    def extract_from_pdf_file(self, file_path: str) -> ExtractedProjectData
    def extract_from_url(self, url: str, project_name: str = "") -> ExtractedProjectData
    def merge_results(self, results: List[ExtractedProjectData]) -> ExtractedProjectData
```

---

## Usage Examples

### 1. Extract from a Local PDF File

```python
from document_extractor import DocumentExtractor

extractor = DocumentExtractor()

# Extract from PDF brochure
result = extractor.extract_from_pdf_file("/path/to/project_brochure.pdf")

print(f"Project: {result.project_name}")
print(f"Confidence: {result.confidence}%")
print(f"Found {len(result.floor_units)} floor units")

for unit in result.floor_units:
    print(f"  {unit.bhk_type}BHK: {unit.carpet_area} sqft, ₹{unit.price_min}Cr")
```

### 2. Extract from a Website URL

```python
from document_extractor import DocumentExtractor

extractor = DocumentExtractor()

# Extract from builder website
result = extractor.extract_from_url(
    url="https://example.com/project-brochure",
    project_name="Example Towers"
)

if result.error:
    print(f"Extraction failed: {result.error}")
else:
    print(f"Pricing: ₹{result.price_min}Cr - ₹{result.price_max}Cr")
    print(f"Amenities: {', '.join(result.amenities)}")
```

### 3. Extract from Multiple Sources and Merge

```python
from document_extractor import extract_project_data

# Convenience function that handles multiple sources
result = extract_project_data(
    project_name="Oriana World",
    document_urls=[
        "https://example.com/oriana-brochure.pdf",
        "https://example.com/oriana-floorplans"
    ],
    document_files=[
        "/path/to/ORIANA_WORLD_BROCHURE.pdf"
    ]
)

# Results are automatically merged
print(f"Merged confidence: {result.confidence}%")
print(f"Best price: ₹{result.price_min}Cr")
print(f"All amenities: {result.amenities}")
```

---

## Integration with Streamlit App

### In streamlit_app.py

```python
import streamlit as st
from document_extractor import extract_project_data
import project_details

# When displaying a project's details
if st.sidebar.checkbox("Extract from builder documents"):
    # Fetch documents for this project
    project_id = selected_project.get("id")
    
    # Get documents from the existing project_details module
    docs = project_details.get_project_documents(project_id, project_name)
    doc_urls = [doc.url for doc in docs if doc.url.endswith('.pdf')]
    
    # Extract data
    with st.spinner("Extracting project data..."):
        extracted = extract_project_data(
            project_name=selected_project.get("name"),
            document_urls=doc_urls
        )
    
    if extracted.error:
        st.error(f"Extraction failed: {extracted.error}")
    else:
        st.success(f"Extraction confidence: {extracted.confidence:.0f}%")
        
        # Display extracted floor units
        st.subheader("Extracted Floor Units")
        for unit in extracted.floor_units:
            with st.expander(f"{unit.bhk_type}BHK - {unit.carpet_area} sqft"):
                col1, col2 = st.columns(2)
                with col1:
                    st.metric("Carpet Area", f"{unit.carpet_area} sqft")
                    st.metric("Price", f"₹{unit.price_min}Cr - ₹{unit.price_max}Cr")
                with col2:
                    st.metric("Build-up Area", f"{unit.buildup_area} sqft" if unit.buildup_area else "N/A")
        
        # Display amenities
        st.subheader("Amenities")
        st.write(", ".join(extracted.amenities))
```

### Integration with floor_plans.py

```python
from document_extractor import extract_project_data

def generate_ai_image(project: dict, bhk: int, project_details_obj: project_details.ProjectDetails):
    """Generate floor plan using real extracted data if available."""
    
    # Try to extract real data first
    extracted = extract_project_data(project.get("name"))
    
    unit = extracted.get_unit_for_bhk(bhk) if extracted else None
    real_carpet_area = unit.carpet_area if unit else None
    
    # Fall back to template if extraction failed
    template = project_details_obj.floor_specs[bhk-1]
    carpet_area = real_carpet_area or template.carpet_max
    
    # Use real data in DALL-E prompt
    prompt = f"""
    Floor plan for a {bhk}BHK residential apartment.
    Carpet area: {carpet_area} sqft
    Rooms: {', '.join(template.rooms)}
    ...
    """
    
    return prompt  # Feed to DALL-E
```

### Integration with ai_advisor.py

```python
from document_extractor import extract_project_data

def calculate_project_score(project: dict, buyer_profile: ai_advisor.BuyerProfile):
    """Use real extracted data for more accurate scoring."""
    
    # Extract real project data
    extracted = extract_project_data(project.get("name"))
    
    # Use real pricing if available (confidence > 60%)
    if extracted.confidence > 60 and extracted.price_min:
        real_price = extracted.price_min
        price_basis = "real (extracted)"
    else:
        # Fall back to benchmarks
        real_price = project.get("estimated_price")
        price_basis = "estimated (benchmark)"
    
    # Score with more accurate data
    score_obj = {
        "price": real_price,
        "price_basis": price_basis,
        "confidence": extracted.confidence,
        "real_carpet_areas": [u.carpet_area for u in extracted.floor_units],
        ...
    }
    
    return score_obj
```

---

## Pattern Matching Rules

The module uses regex patterns to extract data. Here are the main patterns:

### Carpet Area Patterns
```
✓ "Carpet area: 1050 sq.ft"
✓ "Carpet Area: 1,050 sqft"
✓ "1500 sq ft carpet"
✓ "Useable: 850 sq.ft"
✓ "Built up: 1200 sqft"
```

### BHK Configuration Patterns
```
✓ "2 BHK - 1050 sq.ft"
✓ "3bhk@1500 sq.ft"
✓ "1 Bedroom - 650 sq.ft"
✓ "4 BHK - ₹2.5 crore"
✓ "3 bhk – ₹1.5 cr"
```

### Price Patterns
```
✓ "Price: ₹75 Lakh"
✓ "Cost: ₹1.2 Crore to ₹1.5 Crore"
✓ "₹18,000/sq.ft"
✓ "starting price: ₹50 lac"
```

### Amenity Patterns
```
✓ "Amenities: Swimming pool, Gym, Car parking"
✓ "Features: Garden, Playground, Security"
✓ "Facility: Water harvesting, Solar panels"
```

---

## Confidence Scoring

The module calculates a **confidence score (0-100)** to indicate extraction quality:

- **Base score**: 50%
- **+20%** if floor units found
- **+15%** if pricing found
- **+10%** if amenities found
- **+5%** if floor units have carpet areas
- **-20%** if error occurred

**Interpretation**:
- **80-100%**: High confidence, use extracted data directly
- **60-80%**: Medium confidence, verify with benchmarks
- **40-60%**: Low confidence, treat as supplementary data
- **<40%**: Very low confidence, prefer benchmarks

---

## Caching Strategy

The module uses SQLite TTL caching (7 days by default):

```python
extractor = DocumentExtractor(cache_ttl_seconds=86400)  # 1 day TTL

# First call: extracts from source
result1 = extractor.extract_from_url("https://example.com/brochure.pdf")

# Second call (within TTL): returns cached result instantly
result2 = extractor.extract_from_url("https://example.com/brochure.pdf")

# Cache expires after TTL, refreshes on next call
```

---

## Error Handling

The module handles various failure scenarios gracefully:

```python
result = extractor.extract_from_pdf_file("/nonexistent/file.pdf")

if result.error:
    print(f"Error: {result.error}")
    # Errors include:
    # - "pdfplumber or pytesseract not installed"
    # - "Failed to fetch URL"
    # - "PDF extraction failed: ..."
    # - etc.
else:
    # Process result
    pass
```

---

## Dependencies

Add these to `requirements.txt`:

```
pdfplumber>=0.11.0          # Native PDF text extraction
pytesseract>=0.3.10         # OCR for scanned PDFs (optional)
pdf2image>=1.16.3           # PDF to image conversion for OCR
beautifulsoup4>=4.9.0       # HTML parsing from websites
requests>=2.28.0            # HTTP requests (already in app)
```

**Optional dependencies** (for OCR of scanned PDFs):
```bash
# Install Tesseract-OCR system package:
# Windows: https://github.com/UB-Mannheim/tesseract/wiki
# Linux: sudo apt-get install tesseract-ocr
# macOS: brew install tesseract
```

---

## Testing

Run the included test suite:

```bash
pytest tests/test_document_extractor.py -v

# Run specific test:
pytest tests/test_document_extractor.py::TestDocumentExtractor::test_parse_carpet_area -v

# With coverage:
pytest tests/test_document_extractor.py --cov=document_extractor
```

**Test categories**:
- **Unit tests**: Data structures, pattern matching, caching
- **Integration tests**: Full extraction workflow, URL/PDF handling
- **Pattern tests**: Regex pattern accuracy for various document formats

---

## Troubleshooting

### "pdfplumber or pytesseract not installed"
```bash
pip install pdfplumber beautifulsoup4
# Optional: pip install pytesseract pdf2image
```

### "Failed to fetch URL"
- Check URL is accessible (no login required)
- Verify robots.txt doesn't block scraping
- Try a direct link to the PDF instead of HTML page

### Low confidence score
- Extracted data may be incomplete or inaccurate
- Cross-verify with other sources (benchmarks, manual review)
- Share the document format for pattern improvement

### OCR text is garbled (for scanned PDFs)
- Tesseract-OCR quality varies by scan quality
- Try higher resolution scans if available
- Provide PDF-native text documents when possible

---

## Future Enhancements

Planned improvements:
1. **Table detection** for structured pricing/specification tables
2. **Layout diagrams** to auto-detect carpet areas from floor plans
3. **Legal document parsing** for approvals, certificates, compliance
4. **Image OCR** for specs embedded in images
5. **Multi-language support** (Marathi, Hindi)
6. **Builder website scraping** (Safe, robots.txt-compliant)
7. **Data validation** against MahaRERA official records
8. **Confidence calibration** based on document type

---

## Example: Complete Workflow

```python
# 1. Initialize extractor
from document_extractor import DocumentExtractor
import streamlit_app

extractor = DocumentExtractor(cache_ttl_seconds=86400)  # 1-day cache

# 2. Get project documents from existing module
project = streamlit_app.selected_project
documents = streamlit_app.get_project_documents(project["id"])
pdf_urls = [doc.url for doc in documents if doc.url.endswith('.pdf')]

# 3. Extract from multiple sources
results = []
for url in pdf_urls:
    result = extractor.extract_from_url(url, project["name"])
    results.append(result)

# 4. Merge results
merged = extractor.merge_results(results)

# 5. Use in app
if merged.confidence > 60:
    # Use real extracted data
    floor_plan_carpet = merged.get_unit_for_bhk(2).carpet_area
    real_price = merged.price_min
else:
    # Fall back to benchmarks
    floor_plan_carpet = project_details.get_carpet_area_estimate(project)
    real_price = project.get("estimated_price")

# 6. Display with source attribution
st.write(f"Pricing: ₹{real_price}Cr")
st.caption(f"Source: {'Real (extracted from documents)' if merged.confidence > 60 else 'Estimated (benchmark)'}")
```

---

## License & Attribution

This module is part of the Pune Real Estate App. It respects:
- robots.txt for all web scraping
- No CAPTCHA bypass or aggressive scraping
- Respects rate limits (2s delay between requests)
- All extracted data is for display/analysis purposes only

---

## Questions & Support

For issues or improvements:
1. Check the test suite for usage examples
2. Review error messages in `result.error`
3. Check extraction confidence score (`result.confidence`)
4. Share sample documents if patterns need improvement
