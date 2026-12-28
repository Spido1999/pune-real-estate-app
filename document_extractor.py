"""
Document extraction module: Extract carpet areas, BHK details, pricing from PDFs & websites.

This module provides:
- PDF parsing (text extraction using pytesseract/pdf2image for scanned PDFs, pdfplumber for native)
- Web scraping for builder brochures
- Data extraction patterns for carpet areas, pricing, BHK configurations
- Fallback to cached/benchmarked data
- Integration with KV cache for 7-day TTL
"""

from __future__ import annotations

import logging
import os
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from urllib.parse import urljoin, urlparse

try:
    import pdfplumber
    HAS_PDFPLUMBER = True
except ImportError:
    HAS_PDFPLUMBER = False

try:
    from PIL import Image
    import pytesseract
    HAS_TESSERACT = True
except ImportError:
    HAS_TESSERACT = False

try:
    import requests
    from bs4 import BeautifulSoup
    HAS_REQUESTS = True
except ImportError:
    HAS_REQUESTS = False

import kv_cache

log = logging.getLogger("document_extractor")

# Pattern definitions for extraction
CARPET_AREA_PATTERNS = [
    r"carpet\s+area[:\s]+[\w\s]*?(\d+(?:,\d{3})*(?:\.\d+)?)\s*(?:sq\s*\.?ft|sqft|sq\.ft)",
    r"carpet[:\s]+(\d+(?:,\d{3})*(?:\.\d+)?)\s*(?:sq\s*\.?ft|sqft|sq\.ft)",
    r"(\d+(?:,\d{3})*(?:\.\d+)?)\s*(?:sq\s*\.?ft|sqft|sq\.ft)\s+carpet",
    r"useable[:\s]+(\d+(?:,\d{3})*(?:\.\d+)?)\s*(?:sq\s*\.?ft|sqft|sq\.ft)",
    r"built\s+up[:\s]+(\d+(?:,\d{3})*(?:\.\d+)?)\s*(?:sq\s*\.?ft|sqft|sq\.ft)",
]

BHK_PATTERNS = [
    r"(\d+)\s*bhk\s*-?\s*(\d+(?:,\d{3})*(?:\.\d+)?)\s*(?:sq\s*\.?ft|sqft|sq\.ft)",
    r"(\d+)\s*bedroom.*?(\d+(?:,\d{3})*(?:\.\d+)?)\s*(?:sq\s*\.?ft|sqft|sq\.ft)",
    r"(\d+)bhk\s*(?:\(|@|–|-|–)\s*₹\s*(\d+(?:\.\d+)?)\s*(?:cr|crore|lakh|lac)",
    r"(\d+)\s*bhk.*?₹\s*(\d+(?:\.\d+)?)\s*(?:cr|crore|lakh|lac)",
]

PRICE_PATTERNS = [
    r"(?:starting\s+)?(?:price|cost|rates?)[:\s]+₹\s*(\d+(?:\.\d+)?)\s*(?:cr|crore|lakh|lac)\s*(?:to\s+₹\s*(\d+(?:\.\d+)?)\s*(?:cr|crore|lakh|lac))?",
    r"₹\s*(\d+(?:\.\d+)?)\s*(?:cr|crore|lakh|lac)\s*(?:to\s+₹\s*(\d+(?:\.\d+)?)\s*(?:cr|crore|lakh|lac))?",
    r"(?:price|cost|rates?)[:\s]+₹\s*(\d+(?:,\d{3})*)/sq\s*\.?ft",
]

AMENITY_PATTERNS = [
    r"(?:amenities?|features?)[\s:]+([^.;]*?(?:swimming|pool|gym|park|school|hospital|market)[^.;]*)",
]


@dataclass
class ExtractedFloorUnit:
    """Extracted floor unit specification from document."""
    bhk_type: int  # 1, 2, 3, 4
    carpet_area: Optional[float] = None  # sqft
    buildup_area: Optional[float] = None  # sqft
    price_min: Optional[float] = None  # crores
    price_max: Optional[float] = None  # crores
    amenities: List[str] = field(default_factory=list)
    source_text: str = ""  # Raw text this was extracted from


@dataclass
class ExtractedProjectData:
    """Aggregated project data extracted from documents."""
    project_name: str
    source_url: Optional[str] = None
    source_file: Optional[str] = None
    extraction_date: datetime = field(default_factory=datetime.now)
    
    # Extracted floor units (may have multiple BHK types)
    floor_units: List[ExtractedFloorUnit] = field(default_factory=list)
    
    # Aggregated pricing (min/max across all units)
    price_min: Optional[float] = None  # crores
    price_max: Optional[float] = None  # crores
    price_per_sqft: Optional[float] = None  # ₹/sqft
    
    # Amenities list
    amenities: List[str] = field(default_factory=list)
    
    # Confidence score (0-100)
    confidence: float = 50.0
    
    # Raw extracted text (for debugging)
    raw_text: Optional[str] = None
    
    # Error details if extraction failed
    error: Optional[str] = None
    
    def get_unit_for_bhk(self, bhk_type: int) -> Optional[ExtractedFloorUnit]:
        """Get floor unit matching BHK type."""
        matches = [u for u in self.floor_units if u.bhk_type == bhk_type]
        return matches[0] if matches else None


class DocumentExtractor:
    """Extract structured data from project PDFs and websites."""
    
    def __init__(self, cache_ttl_seconds: int = 7 * 24 * 60 * 60):
        """Initialize with optional cache TTL (default 7 days)."""
        self.cache_ttl = cache_ttl_seconds
        self.session = None
        if HAS_REQUESTS:
            self.session = requests.Session()
            self.session.headers.update({
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            })
    
    def extract_from_pdf_file(self, file_path: str) -> ExtractedProjectData:
        """Extract data from a local PDF file."""
        project_name = Path(file_path).stem
        cache_key = f"pdf_extract:{file_path}"
        
        # Check cache
        cached = kv_cache.get("document_extractor", cache_key, ttl=self.cache_ttl)
        if cached:
            log.info(f"Cache hit for PDF {file_path}")
            try:
                return ExtractedProjectData(**cached)
            except:
                pass
        
        result = ExtractedProjectData(project_name=project_name, source_file=file_path)
        
        if not HAS_PDFPLUMBER and not HAS_TESSERACT:
            result.error = "pdfplumber or pytesseract not installed"
            log.warning(result.error)
            return result
        
        try:
            text = self._extract_pdf_text(file_path)
            result.raw_text = text
            self._parse_project_data(text, result)
            result.confidence = self._calculate_confidence(result)
            
        except Exception as e:
            result.error = str(e)
            log.error(f"PDF extraction failed for {file_path}: {e}")
        
        # Cache result
        try:
            kv_cache.put("document_extractor", cache_key, result.__dict__)
        except:
            pass
        return result
    
    def extract_from_url(self, url: str, project_name: str = "") -> ExtractedProjectData:
        """Extract data from a web URL (project brochure page)."""
        cache_key = f"url_extract:{url}"
        
        # Check cache
        cached = kv_cache.get("document_extractor", cache_key, ttl=self.cache_ttl)
        if cached:
            log.info(f"Cache hit for URL {url}")
            try:
                return ExtractedProjectData(**cached)
            except:
                pass
        
        result = ExtractedProjectData(
            project_name=project_name or urlparse(url).netloc,
            source_url=url
        )
        
        if not HAS_REQUESTS:
            result.error = "requests library not installed"
            log.warning(result.error)
            return result
        
        try:
            html = self._fetch_url(url)
            if not html:
                result.error = "Failed to fetch URL"
                return result
            
            text = self._extract_text_from_html(html)
            result.raw_text = text
            self._parse_project_data(text, result)
            result.confidence = self._calculate_confidence(result)
            
        except Exception as e:
            result.error = str(e)
            log.error(f"URL extraction failed for {url}: {e}")
        
        # Cache result
        try:
            kv_cache.put("document_extractor", cache_key, result.__dict__)
        except:
            pass
        return result
    
    def _extract_pdf_text(self, file_path: str) -> str:
        """Extract text from PDF using native or OCR method."""
        text = ""
        
        # Try pdfplumber first (native PDF text)
        if HAS_PDFPLUMBER:
            try:
                with pdfplumber.open(file_path) as pdf:
                    for page in pdf.pages:
                        text += page.extract_text() or ""
                log.info(f"Extracted {len(text)} chars from PDF via pdfplumber")
                return text
            except Exception as e:
                log.warning(f"pdfplumber extraction failed: {e}, trying OCR")
        
        # Fallback to pytesseract (OCR)
        if HAS_TESSERACT:
            try:
                from pdf2image import convert_from_path
                images = convert_from_path(file_path)
                for image in images:
                    text += pytesseract.image_to_string(image) + "\n"
                log.info(f"Extracted {len(text)} chars from PDF via OCR")
                return text
            except Exception as e:
                log.error(f"OCR extraction failed: {e}")
        
        raise ValueError(f"Could not extract text from PDF {file_path}")
    
    def _fetch_url(self, url: str, timeout: int = 10) -> Optional[str]:
        """Fetch HTML content from URL with error handling."""
        if not self.session:
            return None
        
        try:
            resp = self.session.get(url, timeout=timeout, allow_redirects=True)
            resp.raise_for_status()
            return resp.text
        except Exception as e:
            log.error(f"Failed to fetch {url}: {e}")
            return None
    
    def _extract_text_from_html(self, html: str) -> str:
        """Extract plain text from HTML."""
        if not HAS_REQUESTS:
            return html
        
        try:
            soup = BeautifulSoup(html, 'html.parser')
            # Remove script and style elements
            for script in soup(["script", "style"]):
                script.decompose()
            text = soup.get_text(separator="\n")
            # Clean up whitespace
            lines = (line.strip() for line in text.splitlines())
            text = "\n".join(line for line in lines if line)
            return text
        except Exception as e:
            log.warning(f"HTML parsing failed: {e}, using raw text")
            return html
    
    def _parse_project_data(self, text: str, result: ExtractedProjectData):
        """Parse structured data from extracted text."""
        # Normalize text
        text_lower = text.lower()
        
        # Extract carpet areas and BHK configs
        bhk_configs: Dict[int, ExtractedFloorUnit] = {}
        
        for pattern in BHK_PATTERNS:
            matches = re.finditer(pattern, text_lower, re.IGNORECASE)
            for match in matches:
                try:
                    bhk_type = int(match.group(1))
                    value = match.group(2).replace(",", "") if len(match.groups()) > 1 else None
                    
                    if bhk_type not in bhk_configs:
                        bhk_configs[bhk_type] = ExtractedFloorUnit(bhk_type=bhk_type)
                    
                    # Determine if it's area or price based on magnitude
                    if value:
                        value_float = float(value)
                        if value_float > 100:  # Likely sqft
                            bhk_configs[bhk_type].carpet_area = value_float
                        else:  # Likely crores
                            if bhk_configs[bhk_type].price_min is None:
                                bhk_configs[bhk_type].price_min = value_float
                            else:
                                bhk_configs[bhk_type].price_max = value_float
                
                except (ValueError, IndexError):
                    continue
        
        # Extract standalone carpet areas
        for pattern in CARPET_AREA_PATTERNS:
            matches = re.finditer(pattern, text_lower, re.IGNORECASE)
            for match in matches:
                try:
                    area = float(match.group(1).replace(",", ""))
                    # Find nearest BHK type to assign this area
                    if bhk_configs:
                        # Assign to 2BHK by default if not already set
                        if 2 in bhk_configs and bhk_configs[2].carpet_area is None:
                            bhk_configs[2].carpet_area = area
                        elif not any(u.carpet_area for u in bhk_configs.values()):
                            first_bhk = min(bhk_configs.keys())
                            bhk_configs[first_bhk].carpet_area = area
                except (ValueError, AttributeError):
                    continue
        
        # Extract pricing
        for pattern in PRICE_PATTERNS:
            matches = re.finditer(pattern, text_lower, re.IGNORECASE)
            for match in matches:
                try:
                    price_min = float(match.group(1).replace(",", ""))
                    price_max = float(match.group(2).replace(",", "")) if len(match.groups()) > 1 and match.group(2) else None
                    
                    if result.price_min is None or price_min < result.price_min:
                        result.price_min = price_min
                    if price_max and (result.price_max is None or price_max > result.price_max):
                        result.price_max = price_max
                    
                except (ValueError, IndexError):
                    continue
        
        # Extract amenities
        amenities_set = set()
        for pattern in AMENITY_PATTERNS:
            matches = re.finditer(pattern, text_lower, re.IGNORECASE)
            for match in matches:
                amenity_text = match.group(1).strip()
                if amenity_text:
                    # Clean up and add
                    amenities_set.add(amenity_text)
        
        result.amenities = list(amenities_set)[:10]  # Top 10 amenities
        
        # Add BHK configs to result
        result.floor_units = sorted(bhk_configs.values(), key=lambda u: u.bhk_type)
        
        # Aggregate pricing if not already set
        if result.price_min is None and bhk_configs:
            prices = [u.price_min for u in bhk_configs.values() if u.price_min]
            if prices:
                result.price_min = min(prices)
                result.price_max = max([u.price_max or u.price_min for u in bhk_configs.values() if u.price_min])
    
    def _calculate_confidence(self, result: ExtractedProjectData) -> float:
        """Calculate extraction confidence (0-100)."""
        confidence = 50.0  # Base
        
        # +20 if we found floor units
        if result.floor_units:
            confidence += 20
        
        # +15 if we found pricing
        if result.price_min:
            confidence += 15
        
        # +10 if we found amenities
        if result.amenities:
            confidence += 10
        
        # +5 if floor units have carpet areas
        if any(u.carpet_area for u in result.floor_units):
            confidence += 5
        
        # -20 if error
        if result.error:
            confidence = max(0, confidence - 20)
        
        return min(100, confidence)
    
    def merge_results(self, results: List[ExtractedProjectData]) -> ExtractedProjectData:
        """Merge multiple extraction results (from different sources)."""
        if not results:
            return ExtractedProjectData(project_name="unknown")
        
        merged = ExtractedProjectData(
            project_name=results[0].project_name,
            extraction_date=datetime.now()
        )
        
        # Merge floor units
        bhk_map: Dict[int, ExtractedFloorUnit] = {}
        for result in results:
            for unit in result.floor_units:
                if unit.bhk_type not in bhk_map:
                    bhk_map[unit.bhk_type] = unit
                else:
                    # Merge with existing
                    existing = bhk_map[unit.bhk_type]
                    if unit.carpet_area and not existing.carpet_area:
                        existing.carpet_area = unit.carpet_area
                    if unit.price_min and not existing.price_min:
                        existing.price_min = unit.price_min
                    if unit.price_max and not existing.price_max:
                        existing.price_max = unit.price_max
                    existing.amenities.extend(unit.amenities)
        
        merged.floor_units = sorted(bhk_map.values(), key=lambda u: u.bhk_type)
        
        # Merge pricing
        all_prices_min = [r.price_min for r in results if r.price_min]
        all_prices_max = [r.price_max for r in results if r.price_max]
        if all_prices_min:
            merged.price_min = min(all_prices_min)
        if all_prices_max:
            merged.price_max = max(all_prices_max)
        
        # Merge amenities
        merged.amenities = list(set(a for r in results for a in r.amenities))[:15]
        
        # Average confidence
        merged.confidence = sum(r.confidence for r in results) / len(results)
        
        return merged


def extract_project_data(
    project_name: str,
    document_urls: Optional[List[str]] = None,
    document_files: Optional[List[str]] = None,
) -> ExtractedProjectData:
    """
    Convenience function: Extract project data from documents and merge results.
    
    Args:
        project_name: Project name (for cache keys and display)
        document_urls: List of URLs to extract from
        document_files: List of local file paths to extract from
    
    Returns:
        Merged ExtractedProjectData with all extracted information
    """
    extractor = DocumentExtractor()
    results = []
    
    if document_urls:
        for url in document_urls:
            result = extractor.extract_from_url(url, project_name)
            results.append(result)
    
    if document_files:
        for file_path in document_files:
            result = extractor.extract_from_pdf_file(file_path)
            results.append(result)
    
    if not results:
        return ExtractedProjectData(project_name=project_name, error="No documents provided")
    
    return extractor.merge_results(results)
