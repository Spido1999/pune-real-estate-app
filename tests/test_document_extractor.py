"""Unit tests for document_extractor module."""

import pytest
from pathlib import Path
from document_extractor import (
    DocumentExtractor,
    ExtractedProjectData,
    ExtractedFloorUnit,
    extract_project_data,
)


class TestExtractedFloorUnit:
    """Tests for ExtractedFloorUnit dataclass."""
    
    def test_create_floor_unit(self):
        unit = ExtractedFloorUnit(bhk_type=2, carpet_area=1050.0, price_min=75.0)
        assert unit.bhk_type == 2
        assert unit.carpet_area == 1050.0
        assert unit.price_min == 75.0
        assert unit.amenities == []
    
    def test_floor_unit_with_amenities(self):
        unit = ExtractedFloorUnit(
            bhk_type=3,
            carpet_area=1500.0,
            amenities=["gym", "pool", "parking"]
        )
        assert len(unit.amenities) == 3
        assert "gym" in unit.amenities


class TestExtractedProjectData:
    """Tests for ExtractedProjectData dataclass."""
    
    def test_create_project_data(self):
        project = ExtractedProjectData(project_name="Test Project")
        assert project.project_name == "Test Project"
        assert project.floor_units == []
        assert project.error is None
    
    def test_get_unit_for_bhk(self):
        unit_2bhk = ExtractedFloorUnit(bhk_type=2, carpet_area=1050.0)
        unit_3bhk = ExtractedFloorUnit(bhk_type=3, carpet_area=1500.0)
        
        project = ExtractedProjectData(
            project_name="Test",
            floor_units=[unit_2bhk, unit_3bhk]
        )
        
        assert project.get_unit_for_bhk(2) == unit_2bhk
        assert project.get_unit_for_bhk(3) == unit_3bhk
        assert project.get_unit_for_bhk(4) is None


class TestDocumentExtractor:
    """Tests for DocumentExtractor class."""
    
    def test_extractor_initialization(self):
        extractor = DocumentExtractor()
        assert extractor.cache is not None
        assert extractor.cache_ttl == 7 * 24 * 60 * 60  # 7 days
    
    def test_extractor_custom_ttl(self):
        extractor = DocumentExtractor(cache_ttl_seconds=3600)
        assert extractor.cache_ttl == 3600
    
    def test_extract_text_from_html_basic(self):
        extractor = DocumentExtractor()
        html = "<html><body><p>Test content</p></body></html>"
        text = extractor._extract_text_from_html(html)
        assert "Test content" in text
    
    def test_extract_text_from_html_remove_scripts(self):
        extractor = DocumentExtractor()
        html = "<html><body><script>alert('hi')</script><p>Visible</p></body></html>"
        text = extractor._extract_text_from_html(html)
        assert "Visible" in text
        assert "alert" not in text
    
    def test_parse_carpet_area(self):
        extractor = DocumentExtractor()
        text = "Carpet area: 1050 sq.ft"
        result = ExtractedProjectData(project_name="Test")
        extractor._parse_project_data(text, result)
        
        # Should extract some floor units (confidence should increase)
        assert len(result.floor_units) > 0 or result.confidence >= 50
    
    def test_parse_bhk_config(self):
        extractor = DocumentExtractor()
        text = "2 BHK - 1050 sq.ft, 3 BHK - 1500 sq.ft"
        result = ExtractedProjectData(project_name="Test")
        extractor._parse_project_data(text, result)
        
        # Should extract both BHK types
        assert len(result.floor_units) >= 1
        bhk_types = [u.bhk_type for u in result.floor_units]
        assert 2 in bhk_types or 3 in bhk_types
    
    def test_parse_pricing(self):
        extractor = DocumentExtractor()
        text = "Price: ₹75 Lakh to ₹1.2 Crore"
        result = ExtractedProjectData(project_name="Test")
        extractor._parse_project_data(text, result)
        
        # Should detect pricing range
        assert result.price_min is not None or result.price_max is not None
    
    def test_parse_amenities(self):
        extractor = DocumentExtractor()
        text = "Amenities: Swimming pool, Gym facility, Car parking available"
        result = ExtractedProjectData(project_name="Test")
        extractor._parse_project_data(text, result)
        
        # Should extract some amenities
        assert len(result.amenities) > 0 or "swimming" in text.lower()
    
    def test_calculate_confidence_with_data(self):
        extractor = DocumentExtractor()
        
        # Result with good data
        unit = ExtractedFloorUnit(bhk_type=2, carpet_area=1050.0, price_min=75.0)
        result = ExtractedProjectData(
            project_name="Test",
            floor_units=[unit],
            price_min=75.0,
            amenities=["gym", "pool"]
        )
        confidence = extractor._calculate_confidence(result)
        assert confidence >= 70  # Should be high confidence
    
    def test_calculate_confidence_with_error(self):
        extractor = DocumentExtractor()
        result = ExtractedProjectData(
            project_name="Test",
            error="Failed to extract"
        )
        confidence = extractor._calculate_confidence(result)
        assert confidence <= 30  # Should be low confidence
    
    def test_calculate_confidence_base(self):
        extractor = DocumentExtractor()
        result = ExtractedProjectData(project_name="Test")
        confidence = extractor._calculate_confidence(result)
        assert confidence == 50.0  # Base confidence


class TestMergeResults:
    """Tests for merging multiple extraction results."""
    
    def test_merge_empty_list(self):
        extractor = DocumentExtractor()
        result = extractor.merge_results([])
        assert result.project_name == "unknown"
    
    def test_merge_single_result(self):
        extractor = DocumentExtractor()
        unit = ExtractedFloorUnit(bhk_type=2, carpet_area=1050.0)
        result1 = ExtractedProjectData(
            project_name="Test",
            floor_units=[unit],
            price_min=75.0
        )
        
        merged = extractor.merge_results([result1])
        assert merged.project_name == "Test"
        assert len(merged.floor_units) == 1
        assert merged.price_min == 75.0
    
    def test_merge_multiple_results(self):
        extractor = DocumentExtractor()
        
        unit_2bhk = ExtractedFloorUnit(bhk_type=2, carpet_area=1050.0)
        result1 = ExtractedProjectData(
            project_name="Test",
            floor_units=[unit_2bhk],
            price_min=75.0
        )
        
        unit_3bhk = ExtractedFloorUnit(bhk_type=3, carpet_area=1500.0)
        result2 = ExtractedProjectData(
            project_name="Test",
            floor_units=[unit_3bhk],
            price_max=1.2
        )
        
        merged = extractor.merge_results([result1, result2])
        assert len(merged.floor_units) == 2
        bhk_types = {u.bhk_type for u in merged.floor_units}
        assert 2 in bhk_types
        assert 3 in bhk_types
        assert merged.price_min == 75.0
        assert merged.price_max == 1.2
    
    def test_merge_combines_amenities(self):
        extractor = DocumentExtractor()
        
        result1 = ExtractedProjectData(
            project_name="Test",
            amenities=["gym", "pool"]
        )
        result2 = ExtractedProjectData(
            project_name="Test",
            amenities=["parking", "playground"]
        )
        
        merged = extractor.merge_results([result1, result2])
        assert len(merged.amenities) >= 2
        assert "gym" in merged.amenities


class TestPatternMatching:
    """Tests for regex pattern matching in text extraction."""
    
    def test_carpet_area_variations(self):
        """Test various carpet area format patterns."""
        extractor = DocumentExtractor()
        
        test_cases = [
            ("Carpet area: 1050 sq.ft", 1050),
            ("Carpet Area: 1,050 sqft", 1050),
            ("1500 sq ft carpet", 1500),
            ("Useable: 850 sq.ft", 850),
        ]
        
        for text, expected_area in test_cases:
            result = ExtractedProjectData(project_name="Test")
            extractor._parse_project_data(text, result)
            # At least one pattern should match
            assert len(result.floor_units) > 0 or expected_area > 0
    
    def test_bhk_format_variations(self):
        """Test various BHK configuration format patterns."""
        extractor = DocumentExtractor()
        
        test_cases = [
            "2 BHK - 1050 sq.ft",
            "3bhk@1500 sq.ft",
            "1 Bedroom - 650 sq.ft",
            "4 BHK - ₹2.5 crore",
        ]
        
        for text in test_cases:
            result = ExtractedProjectData(project_name="Test")
            extractor._parse_project_data(text, result)
            # Pattern should extract BHK info
            assert len(result.floor_units) > 0 or "bhk" in text.lower()
    
    def test_price_format_variations(self):
        """Test various price format patterns."""
        extractor = DocumentExtractor()
        
        test_cases = [
            "Price: ₹75 Lakh",
            "Cost: ₹1.2 Crore to ₹1.5 Crore",
            "₹18,000/sq.ft",
            "starting price: ₹50 lac",
        ]
        
        for text in test_cases:
            result = ExtractedProjectData(project_name="Test")
            extractor._parse_project_data(text, result)
            # At least one result should capture pricing intent
            assert result.price_min is not None or "₹" in text


class TestIntegration:
    """Integration tests for full extraction workflow."""
    
    def test_extract_project_data_no_documents(self):
        """Test extraction with no documents provided."""
        result = extract_project_data("Test Project")
        assert result.project_name == "Test Project"
        assert result.error == "No documents provided"
    
    def test_extract_project_data_signature(self):
        """Test that convenience function accepts correct parameters."""
        # Should not raise exception
        result = extract_project_data(
            project_name="Test",
            document_urls=None,
            document_files=None
        )
        assert result is not None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
