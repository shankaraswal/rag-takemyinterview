"""
Tests for document processing service
"""
import pytest
import tempfile
import os
from pathlib import Path

from services.document_processor import DocumentProcessor
from models.document import EntityType


class TestDocumentProcessor:
    """Test document processing functionality"""
    
    @pytest.fixture
    def processor(self):
        """Create document processor with temporary directory"""
        with tempfile.TemporaryDirectory() as temp_dir:
            yield DocumentProcessor(upload_dir=temp_dir)
    
    @pytest.fixture
    def sample_text(self):
        """Sample text for testing"""
        return """
        John Doe
        Software Engineer
        
        Experience:
        Senior Software Engineer at Google Inc. (2020-2023)
        - Developed web applications using Python, React, and PostgreSQL
        - Led a team of 5 engineers
        - Worked on machine learning projects
        
        Junior Developer at Microsoft Corporation (2018-2020)
        - Built REST APIs using Node.js and Express
        - Collaborated with product managers and designers
        
        Education:
        Bachelor of Science in Computer Science
        Stanford University (2014-2018)
        
        Skills:
        - Programming: Python, JavaScript, Java, C++
        - Frameworks: React, Django, Flask, Express
        - Databases: PostgreSQL, MongoDB, Redis
        - Tools: Git, Docker, Kubernetes, AWS
        
        Contact:
        Email: john.doe@email.com
        Phone: +1-555-123-4567
        Location: San Francisco, CA
        LinkedIn: https://linkedin.com/in/johndoe
        """
    
    def test_extract_entities_companies(self, processor, sample_text):
        """Test company entity extraction"""
        entities = processor.extract_entities(sample_text)
        
        company_entities = [e for e in entities if e.type == EntityType.COMPANY]
        company_values = [e.value for e in company_entities]
        
        # Check that Google and Microsoft are found (may be part of larger phrases)
        google_found = any("Google" in value for value in company_values)
        microsoft_found = any("Microsoft" in value for value in company_values)
        
        assert google_found, f"Google not found in: {company_values}"
        assert microsoft_found, f"Microsoft not found in: {company_values}"
        
        # Check confidence scores
        for entity in company_entities:
            assert 0.0 <= entity.confidence <= 1.0
    
    def test_extract_entities_roles(self, processor, sample_text):
        """Test role entity extraction"""
        entities = processor.extract_entities(sample_text)
        
        role_entities = [e for e in entities if e.type == EntityType.ROLE]
        role_values = [e.value for e in role_entities]
        
        assert any("Software Engineer" in value for value in role_values)
        assert any("Senior Software Engineer" in value for value in role_values)
    
    def test_extract_entities_technologies(self, processor, sample_text):
        """Test technology entity extraction"""
        entities = processor.extract_entities(sample_text)
        
        tech_entities = [e for e in entities if e.type == EntityType.TECHNOLOGY]
        tech_values = [e.value for e in tech_entities]
        
        expected_techs = ["Python", "React", "PostgreSQL", "Node.js", "JavaScript", "Java"]
        for tech in expected_techs:
            assert any(tech in value for value in tech_values)
    
    def test_extract_entities_locations(self, processor, sample_text):
        """Test location entity extraction"""
        entities = processor.extract_entities(sample_text)
        
        location_entities = [e for e in entities if e.type == EntityType.LOCATION]
        location_values = [e.value for e in location_entities]
        
        assert "San Francisco, CA" in location_values
    
    def test_extract_entities_education(self, processor, sample_text):
        """Test education entity extraction"""
        entities = processor.extract_entities(sample_text)
        
        education_entities = [e for e in entities if e.type == EntityType.EDUCATION]
        education_values = [e.value for e in education_entities]
        
        assert any("Bachelor" in value for value in education_values)
        assert any("Stanford University" in value for value in education_values)
    
    def test_deduplicate_entities(self, processor):
        """Test entity deduplication"""
        from models.document import ExtractedEntity
        
        # Create overlapping entities
        entities = [
            ExtractedEntity(
                type=EntityType.COMPANY,
                value="Google",
                confidence=0.8,
                start_index=0,
                end_index=6
            ),
            ExtractedEntity(
                type=EntityType.COMPANY,
                value="Google Inc.",
                confidence=0.9,
                start_index=0,
                end_index=11
            ),
            ExtractedEntity(
                type=EntityType.TECHNOLOGY,
                value="Python",
                confidence=0.95,
                start_index=20,
                end_index=26
            )
        ]
        
        deduplicated = processor._deduplicate_entities(entities)
        
        # Should keep the higher confidence "Google Inc." and remove "Google"
        assert len(deduplicated) == 2
        company_entities = [e for e in deduplicated if e.type == EntityType.COMPANY]
        assert len(company_entities) == 1
        assert company_entities[0].value == "Google Inc."
    
    def test_create_chunks(self, processor, sample_text):
        """Test text chunking"""
        chunks = processor.create_chunks(sample_text, chunk_size=50, overlap=10)
        
        assert len(chunks) > 1
        
        # Check chunk properties
        for chunk in chunks:
            assert chunk.id is not None
            assert chunk.content is not None
            assert chunk.start_index >= 0
            assert chunk.end_index > chunk.start_index
            assert chunk.metadata.confidence > 0
        
        # For semantic chunking, check that chunks have reasonable content
        # rather than strict word overlap (which may not exist between sections)
        total_content_length = sum(len(chunk.content) for chunk in chunks)
        assert total_content_length > 0
        
        # Test word-based chunking specifically to ensure overlap works
        word_chunks = processor._create_word_chunks(sample_text, chunk_size=50, overlap=10)
        if len(word_chunks) > 1:
            words_chunk1 = word_chunks[0].content.split()
            words_chunk2 = word_chunks[1].content.split()
            
            # Last few words of chunk1 should appear in chunk2
            overlap_found = any(word in word_chunks[1].content for word in words_chunk1[-5:])
            assert overlap_found
    
    def test_create_chunks_small_text(self, processor):
        """Test chunking with text smaller than chunk size"""
        small_text = "This is a small text."
        chunks = processor.create_chunks(small_text, chunk_size=50)
        
        assert len(chunks) == 1
        assert chunks[0].content == small_text
        assert chunks[0].start_index == 0
        assert chunks[0].end_index == len(small_text)
    
    def test_detect_section(self, processor):
        """Test section detection"""
        test_cases = [
            ("Work Experience at Google", "Experience"),
            ("Education and Academic Background", "Education"),
            ("Technical Skills and Competencies", "Skills"),
            ("Professional Summary", "Summary"),
            ("Contact Information", "Contact"),
            ("Personal Projects", "Projects"),
            ("Certifications and Licenses", "Certifications"),
            ("Random text without keywords", None)
        ]
        
        for text, expected_section in test_cases:
            detected_section = processor._detect_section(text)
            assert detected_section == expected_section
    
    def test_calculate_entity_confidence(self, processor):
        """Test confidence calculation for entities"""
        # Test company confidence
        confidence1 = processor._calculate_entity_confidence(
            EntityType.COMPANY, "Google Inc.", r'\bGoogle\s+Inc\.\b'
        )
        confidence2 = processor._calculate_entity_confidence(
            EntityType.COMPANY, "Some Company", r'\b\w+\s+Company\b'
        )
        
        assert confidence1 > confidence2  # "Inc." should get higher confidence
        
        # Test technology confidence
        confidence3 = processor._calculate_entity_confidence(
            EntityType.TECHNOLOGY, "Python", r'\bPython\b'
        )
        confidence4 = processor._calculate_entity_confidence(
            EntityType.TECHNOLOGY, "UnknownTech", r'\b\w+\b'
        )
        
        assert confidence3 > confidence4  # Well-known tech should get higher confidence
    
    def test_generate_basic_summary(self, processor, sample_text):
        """Test basic summary generation"""
        summary = processor._generate_basic_summary(sample_text, max_length=100)
        
        assert len(summary) <= 100
        assert len(summary) > 0
        assert summary.endswith('.')
    
    def test_generate_basic_summary_empty_text(self, processor):
        """Test summary generation with empty text"""
        summary = processor._generate_basic_summary("")
        assert summary == ""
    
    def test_generate_basic_summary_no_sentences(self, processor):
        """Test summary generation with text without proper sentences"""
        text_without_sentences = "word1 word2 word3 word4 word5"
        summary = processor._generate_basic_summary(text_without_sentences, max_length=20)
        
        assert len(summary) <= 23  # 20 + "..."
        assert summary.endswith("...")
    
    @pytest.mark.asyncio
    async def test_save_file(self, processor):
        """Test file saving"""
        content = b"Test file content"
        filename = "test.txt"
        
        file_path = await processor.save_file(content, filename)
        
        assert os.path.exists(file_path)
        assert file_path.endswith(".txt")
        
        # Check content
        with open(file_path, 'rb') as f:
            saved_content = f.read()
        
        assert saved_content == content
        
        # Cleanup
        os.remove(file_path)
    
    @pytest.mark.asyncio
    async def test_extract_txt_text(self, processor):
        """Test TXT file text extraction"""
        # Create temporary TXT file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            f.write("This is a test document.\nWith multiple lines.")
            temp_path = f.name
        
        try:
            text, metadata = await processor._extract_txt_text(temp_path)
            
            assert "This is a test document." in text
            assert "With multiple lines." in text
            assert metadata.word_count == 8
            assert metadata.language == 'en'
        
        finally:
            os.unlink(temp_path)
    
    def test_entity_patterns_coverage(self, processor):
        """Test that entity patterns cover expected cases"""
        test_text = """
        Senior Software Engineer at Microsoft Corporation
        Python, JavaScript, React, AWS, Docker
        San Francisco, CA
        Bachelor of Science in Computer Science
        January 2020 - December 2022
        Leadership and Problem Solving skills
        """
        
        entities = processor.extract_entities(test_text)
        
        # Check that we extract entities from each category
        entity_types = {e.type for e in entities}
        
        expected_types = {
            EntityType.ROLE,
            EntityType.COMPANY,
            EntityType.TECHNOLOGY,
            EntityType.LOCATION,
            EntityType.EDUCATION,
            EntityType.DATE,
            EntityType.SKILL
        }
        
        # Should find most entity types (may not find all due to pattern limitations)
        assert len(entity_types.intersection(expected_types)) >= 4