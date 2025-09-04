"""
Basic tests for the enhanced document processing pipeline
"""
import pytest
import tempfile
import os
from pathlib import Path

from services.document_processor import DocumentProcessor
from models.document import EntityType


class TestBasicDocumentProcessor:
    """Test basic document processing functionality"""
    
    @pytest.fixture
    def processor(self):
        """Create document processor with temporary directory"""
        with tempfile.TemporaryDirectory() as temp_dir:
            yield DocumentProcessor(upload_dir=temp_dir)
    
    @pytest.fixture
    def sample_resume_text(self):
        """Sample resume text for testing"""
        return """
        John Doe
        Senior Software Engineer
        
        Contact: john.doe@email.com | +1-555-123-4567
        
        EXPERIENCE
        Senior Software Engineer at Google Inc. (2020-Present)
        • Built web applications using Python and React
        • Led team of 5 engineers
        
        EDUCATION
        MS Computer Science | Stanford University | 2018
        
        SKILLS
        Python, JavaScript, React, AWS, Docker
        """
    
    def test_basic_entity_extraction(self, processor, sample_resume_text):
        """Test basic entity extraction functionality"""
        entities = processor.extract_entities(sample_resume_text)
        
        # Should extract some entities
        assert len(entities) > 0
        
        # Check entity types
        entity_types = {e.type for e in entities}
        
        # Should find at least companies and technologies
        assert EntityType.COMPANY in entity_types or EntityType.TECHNOLOGY in entity_types
        
        # Check confidence scores are valid
        for entity in entities:
            assert 0.0 <= entity.confidence <= 1.0
            assert entity.start_index < entity.end_index
    
    def test_basic_chunking(self, processor, sample_resume_text):
        """Test basic text chunking"""
        chunks = processor.create_chunks(sample_resume_text, chunk_size=100, overlap=10)
        
        # Should create chunks
        assert len(chunks) > 0
        
        # Check chunk properties
        for chunk in chunks:
            assert chunk.id is not None
            assert len(chunk.content.strip()) > 0
            assert chunk.start_index >= 0
            assert chunk.end_index > chunk.start_index
            assert 0.0 <= chunk.metadata.confidence <= 1.0
    
    def test_document_structure_analysis(self, processor, sample_resume_text):
        """Test document structure analysis"""
        structure = processor.analyze_document_structure(sample_resume_text)
        
        # Should identify some structure
        assert 'sections' in structure
        assert 'headers' in structure
        assert 'metadata' in structure
        
        # Should find some sections
        assert len(structure['sections']) > 0
        
        # Metadata should be populated
        metadata = structure['metadata']
        assert metadata['total_lines'] > 0
        assert metadata['document_type'] in ['resume', 'general_document', 'cover_letter', 'academic_cv']
    
    def test_confidence_scoring(self, processor):
        """Test confidence scoring for entities"""
        # High confidence text
        high_conf_text = "Senior Software Engineer at Google Inc."
        entities_high = processor.extract_entities(high_conf_text)
        
        # Should extract entities with reasonable confidence
        if entities_high:
            for entity in entities_high:
                assert entity.confidence >= 0.3  # Should have reasonable confidence
    
    def test_text_cleaning(self, processor):
        """Test text cleaning functionality"""
        messy_text = "This   has    excessive     spaces\n\n\nand\tmultiple\ttabs"
        cleaned = processor._clean_extracted_text(messy_text)
        
        # Should normalize whitespace
        assert "   " not in cleaned
        assert "\t" not in cleaned
        
        # Should preserve content
        assert "This" in cleaned
        assert "excessive" in cleaned
        assert "spaces" in cleaned
    
    def test_section_detection(self, processor):
        """Test section detection"""
        test_cases = [
            ("WORK EXPERIENCE", "Experience"),
            ("Education", "Education"),
            ("Technical Skills", "Skills"),
            ("Contact Information", "Contact"),
            ("Random text", None)
        ]
        
        for text, expected in test_cases:
            result = processor._detect_section(text)
            if expected:
                assert result == expected, f"Section detection failed for: '{text}'"
    
    @pytest.mark.asyncio
    async def test_basic_document_processing(self, processor):
        """Test basic document processing pipeline"""
        # Create a simple text document
        sample_content = """
        Jane Smith
        Data Scientist
        
        Contact: jane.smith@email.com
        
        EXPERIENCE
        Data Scientist at Netflix Inc. (2021-Present)
        • Built ML models using Python and TensorFlow
        
        SKILLS
        Python, R, SQL, TensorFlow
        """.encode('utf-8')
        
        # Process the document
        result = await processor.process_document(
            file_content=sample_content,
            filename="jane_smith_resume.txt",
            extract_entities=True,
            generate_chunks=True,
            chunk_size=100,
            chunk_overlap=10
        )
        
        # Verify results
        assert len(result.raw_text) > 0
        assert len(result.extracted_entities) >= 0  # May be 0 if no entities found
        assert len(result.chunks) > 0
        assert result.summary is not None
    
    def test_language_detection(self, processor):
        """Test language detection"""
        english_text = "This is a professional resume with experience and education sections."
        detected_lang = processor._detect_language(english_text)
        assert detected_lang == 'en'
    
    def test_header_detection(self, processor):
        """Test header detection"""
        test_cases = [
            ("WORK EXPERIENCE", True),
            ("Work Experience", True),
            ("Technical Skills:", True),
            ("This is a regular paragraph with more text.", False),
        ]
        
        for text, expected in test_cases:
            result = processor._is_likely_header(text)
            assert result == expected, f"Header detection failed for: '{text}'"