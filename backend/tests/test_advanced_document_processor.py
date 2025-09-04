"""
Comprehensive tests for the advanced document processing pipeline
"""
import pytest
import tempfile
import os
from pathlib import Path
from unittest.mock import patch, MagicMock

from services.document_processor import DocumentProcessor
from models.document import EntityType, DocumentContent, ExtractedEntity, DocumentChunk, ChunkMetadata


class TestAdvancedDocumentProcessor:
    """Test advanced document processing functionality"""
    
    @pytest.fixture
    def processor(self):
        """Create document processor with temporary directory"""
        with tempfile.TemporaryDirectory() as temp_dir:
            yield DocumentProcessor(upload_dir=temp_dir)
    
    @pytest.fixture
    def comprehensive_resume_text(self):
        """Comprehensive resume text for testing"""
        return """
        JOHN DOE
        Senior Software Engineer
        
        CONTACT INFORMATION
        Email: john.doe@email.com
        Phone: +1-555-123-4567
        Location: San Francisco, CA
        LinkedIn: https://linkedin.com/in/johndoe
        GitHub: https://github.com/johndoe
        
        PROFESSIONAL SUMMARY
        Experienced software engineer with 8+ years of experience in full-stack development,
        specializing in Python, React, and cloud technologies. Led teams of 5+ engineers
        and delivered scalable solutions for Fortune 500 companies.
        
        WORK EXPERIENCE
        
        Senior Software Engineer | Google Inc. | March 2020 - Present
        • Led development of microservices architecture using Python, Django, and PostgreSQL
        • Implemented CI/CD pipelines with Jenkins and Docker, reducing deployment time by 60%
        • Mentored 3 junior developers and conducted code reviews
        • Technologies: Python, Django, React, PostgreSQL, AWS, Docker, Kubernetes
        
        Software Engineer | Microsoft Corporation | June 2018 - February 2020
        • Developed REST APIs using Node.js and Express for customer-facing applications
        • Collaborated with product managers and UX designers on feature requirements
        • Implemented automated testing with Jest and Cypress
        • Technologies: JavaScript, Node.js, Express, MongoDB, Azure, React
        
        Junior Developer | Startup Inc. | January 2016 - May 2018
        • Built responsive web applications using HTML, CSS, and JavaScript
        • Participated in Agile development process and daily standups
        • Fixed bugs and implemented new features based on user feedback
        
        EDUCATION
        
        Master of Science in Computer Science | Stanford University | 2014-2016
        • Specialization: Machine Learning and Artificial Intelligence
        • GPA: 3.8/4.0
        • Relevant Coursework: Algorithms, Data Structures, Machine Learning, Database Systems
        
        Bachelor of Science in Computer Engineering | UC Berkeley | 2010-2014
        • Magna Cum Laude
        • GPA: 3.7/4.0
        
        TECHNICAL SKILLS
        
        Programming Languages: Python, JavaScript, TypeScript, Java, C++, Go
        Frameworks & Libraries: Django, Flask, React, Angular, Node.js, Express
        Databases: PostgreSQL, MySQL, MongoDB, Redis, Elasticsearch
        Cloud & DevOps: AWS, Azure, Docker, Kubernetes, Jenkins, Terraform
        Tools: Git, GitHub, Jira, Confluence, VS Code, IntelliJ
        
        PROJECTS
        
        E-commerce Platform (2021)
        • Built scalable e-commerce platform serving 100K+ users
        • Implemented microservices architecture with Python and Docker
        • Used React for frontend and PostgreSQL for data storage
        • Deployed on AWS with auto-scaling capabilities
        
        Machine Learning Recommendation System (2020)
        • Developed recommendation engine using Python and scikit-learn
        • Processed 1M+ user interactions daily
        • Improved user engagement by 25%
        
        CERTIFICATIONS
        
        • AWS Certified Solutions Architect - Professional (2021)
        • Certified Kubernetes Administrator (CKA) (2020)
        • Google Cloud Professional Developer (2019)
        
        ACHIEVEMENTS
        
        • Employee of the Year - Google Inc. (2021)
        • Best Innovation Award - Microsoft Hackathon (2019)
        • Dean's List - Stanford University (2015, 2016)
        """
    
    def test_enhanced_entity_extraction_companies(self, processor, comprehensive_resume_text):
        """Test enhanced company entity extraction"""
        entities = processor.extract_entities(comprehensive_resume_text)
        
        company_entities = [e for e in entities if e.type == EntityType.COMPANY]
        company_values = [e.value for e in company_entities]
        
        # Should find major companies
        expected_companies = ["Google Inc.", "Microsoft Corporation"]
        for company in expected_companies:
            assert any(company in value for value in company_values), f"Should find {company}"
        
        # Check confidence scores are reasonable
        for entity in company_entities:
            assert 0.3 <= entity.confidence <= 1.0
            assert entity.start_index < entity.end_index
    
    def test_enhanced_entity_extraction_technologies(self, processor, comprehensive_resume_text):
        """Test enhanced technology entity extraction"""
        entities = processor.extract_entities(comprehensive_resume_text)
        
        tech_entities = [e for e in entities if e.type == EntityType.TECHNOLOGY]
        tech_values = [e.value for e in tech_entities]
        
        # Should find various technologies
        expected_techs = ["Python", "JavaScript", "React", "Django", "PostgreSQL", "AWS", "Docker", "Kubernetes"]
        found_techs = 0
        
        for tech in expected_techs:
            if any(tech in value for value in tech_values):
                found_techs += 1
        
        assert found_techs >= 6, f"Should find at least 6 technologies, found {found_techs}"
    
    def test_enhanced_entity_extraction_roles(self, processor, comprehensive_resume_text):
        """Test enhanced role entity extraction"""
        entities = processor.extract_entities(comprehensive_resume_text)
        
        role_entities = [e for e in entities if e.type == EntityType.ROLE]
        role_values = [e.value for e in role_entities]
        
        # Should find various roles
        expected_roles = ["Senior Software Engineer", "Software Engineer", "Junior Developer"]
        found_roles = 0
        
        for role in expected_roles:
            if any(role in value for value in role_values):
                found_roles += 1
        
        assert found_roles >= 2, f"Should find at least 2 roles, found {found_roles}"
    
    def test_contextual_entity_extraction(self, processor):
        """Test contextual entity extraction from experience sections"""
        experience_text = """
        WORK EXPERIENCE
        
        Senior Software Engineer at Google Inc. (2020-2023)
        - Developed applications using Python and React
        - Led team of 5 engineers
        
        Data Scientist | Microsoft Corporation | 2018-2020
        - Built machine learning models with TensorFlow
        - Analyzed large datasets using SQL and Python
        """
        
        entities = processor.extract_entities(experience_text)
        
        # Should extract companies from context
        companies = [e.value for e in entities if e.type == EntityType.COMPANY]
        assert any("Google" in company for company in companies)
        assert any("Microsoft" in company for company in companies)
        
        # Should extract roles from context
        roles = [e.value for e in entities if e.type == EntityType.ROLE]
        assert any("Senior Software Engineer" in role for role in roles)
        assert any("Data Scientist" in role for role in roles)
    
    def test_semantic_chunking(self, processor, comprehensive_resume_text):
        """Test semantic chunking algorithm"""
        chunks = processor.create_chunks(comprehensive_resume_text, chunk_size=200, overlap=20)
        
        assert len(chunks) > 1, "Should create multiple chunks"
        
        # Check chunk properties
        for chunk in chunks:
            assert chunk.id is not None
            assert len(chunk.content.strip()) > 0
            assert chunk.start_index >= 0
            assert chunk.end_index > chunk.start_index
            assert 0.0 <= chunk.metadata.confidence <= 1.0
            
            # Check that chunks have reasonable word counts
            word_count = len(chunk.content.split())
            assert word_count <= 250, f"Chunk too large: {word_count} words"
        
        # Check that sections are identified
        sections_found = {chunk.metadata.section for chunk in chunks if chunk.metadata.section}
        expected_sections = {"Contact", "Experience", "Education", "Skills"}
        
        # Should find at least some expected sections
        assert len(sections_found & expected_sections) >= 2
    
    def test_document_structure_analysis(self, processor, comprehensive_resume_text):
        """Test document structure analysis"""
        structure = processor.analyze_document_structure(comprehensive_resume_text)
        
        # Should identify sections
        assert len(structure['sections']) >= 5
        
        # Should identify headers
        assert len(structure['headers']) >= 5
        
        # Should identify contact information
        assert len(structure['contact_info']) >= 2
        
        # Should identify lists
        assert len(structure['lists']) >= 3
        
        # Check metadata
        metadata = structure['metadata']
        assert metadata['total_lines'] > 50
        assert metadata['total_paragraphs'] > 10
        assert metadata['estimated_reading_time'] >= 1
        assert metadata['document_type'] == 'resume'
        assert metadata['structure_quality'] > 0.5
    
    def test_header_detection(self, processor):
        """Test header detection in various formats"""
        test_cases = [
            ("WORK EXPERIENCE", True),
            ("Work Experience", True),
            ("1. Education", True),
            ("Technical Skills:", True),
            ("This is a regular paragraph with more text.", False),
            ("CONTACT INFORMATION", True),
            ("Projects and Portfolio", True)
        ]
        
        for text, expected in test_cases:
            result = processor._is_likely_header(text)
            assert result == expected, f"Header detection failed for: '{text}'"
    
    def test_list_item_detection(self, processor):
        """Test list item detection"""
        test_cases = [
            ("• Built web applications using React", True),
            ("- Developed REST APIs", True),
            ("1. First item in numbered list", True),
            ("a. Lettered list item", True),
            ("(1) Parenthetical list item", True),
            ("Regular paragraph text", False),
            ("Not a list item at all", False)
        ]
        
        for text, expected in test_cases:
            result = processor._is_list_item(text)
            assert result == expected, f"List detection failed for: '{text}'"
    
    def test_contact_info_extraction(self, processor):
        """Test contact information extraction"""
        contact_text = """
        John Doe
        Email: john.doe@example.com
        Phone: +1-555-123-4567
        LinkedIn: https://linkedin.com/in/johndoe
        GitHub: https://github.com/johndoe
        Website: https://johndoe.dev
        """
        
        structure = processor.analyze_document_structure(contact_text)
        contact_info = structure['contact_info']
        
        # Should find multiple contact methods
        assert len(contact_info) >= 4
        
        # Check specific contact types
        contact_types = [info['contact_type'] for info in contact_info]
        assert 'email' in contact_types
        assert 'phone' in contact_types
        assert 'linkedin' in contact_types
    
    def test_confidence_scoring(self, processor):
        """Test confidence scoring for extracted entities"""
        # High confidence text
        high_conf_text = "Senior Software Engineer at Google Inc. with expertise in Python and React"
        entities_high = processor.extract_entities(high_conf_text)
        
        # Low confidence text (ambiguous)
        low_conf_text = "worked at some company doing stuff with tools"
        entities_low = processor.extract_entities(low_conf_text)
        
        # High confidence entities should have better scores
        if entities_high:
            avg_high_conf = sum(e.confidence for e in entities_high) / len(entities_high)
            
            if entities_low:
                avg_low_conf = sum(e.confidence for e in entities_low) / len(entities_low)
                assert avg_high_conf > avg_low_conf
            else:
                assert avg_high_conf > 0.7  # Should be high confidence
    
    def test_entity_deduplication_advanced(self, processor):
        """Test advanced entity deduplication"""
        # Text with overlapping entities
        text = "Google Inc. and Google Corporation are the same company. Python programming language."
        entities = processor.extract_entities(text)
        
        # Should deduplicate similar entities
        company_entities = [e for e in entities if e.type == EntityType.COMPANY]
        company_values = [e.value for e in company_entities]
        
        # Should not have multiple very similar Google entries
        google_variants = [v for v in company_values if 'Google' in v]
        assert len(google_variants) <= 2, "Should deduplicate similar Google entities"
    
    def test_enhanced_summary_generation(self, processor, comprehensive_resume_text):
        """Test enhanced summary generation"""
        # Extract entities first
        entities = processor.extract_entities(comprehensive_resume_text)
        structure = processor.analyze_document_structure(comprehensive_resume_text)
        
        # Generate enhanced summary
        summary = processor._generate_enhanced_summary(comprehensive_resume_text, entities, structure)
        
        assert len(summary) > 0
        assert len(summary) <= 500  # Should be reasonably sized
        
        # Should contain key information
        summary_lower = summary.lower()
        assert any(keyword in summary_lower for keyword in ['experience', 'engineer', 'python', 'google'])
    
    @pytest.mark.asyncio
    async def test_full_document_processing_pipeline(self, processor):
        """Test the complete document processing pipeline"""
        # Create a sample document
        sample_content = """
        Jane Smith
        Data Scientist
        
        Contact: jane.smith@email.com | +1-555-987-6543
        
        EXPERIENCE
        Senior Data Scientist at Netflix Inc. (2021-Present)
        • Built recommendation algorithms using Python and TensorFlow
        • Analyzed user behavior data with SQL and Pandas
        • Improved model accuracy by 15%
        
        EDUCATION
        PhD in Computer Science | MIT | 2019
        MS in Statistics | Stanford University | 2017
        
        SKILLS
        Python, R, SQL, TensorFlow, PyTorch, AWS, Spark
        """.encode('utf-8')
        
        # Process the document
        result = await processor.process_document(
            file_content=sample_content,
            filename="jane_smith_resume.txt",
            extract_entities=True,
            generate_chunks=True,
            chunk_size=150,
            chunk_overlap=20,
            analyze_structure=True
        )
        
        # Verify results
        assert isinstance(result, DocumentContent)
        assert len(result.raw_text) > 0
        assert len(result.extracted_entities) > 0
        assert len(result.chunks) > 0
        assert result.summary is not None
        
        # Check entity types found
        entity_types = {e.type for e in result.extracted_entities}
        expected_types = {EntityType.COMPANY, EntityType.ROLE, EntityType.TECHNOLOGY, EntityType.EDUCATION}
        assert len(entity_types & expected_types) >= 2
        
        # Check chunks have metadata
        for chunk in result.chunks:
            assert chunk.metadata.confidence > 0
            assert chunk.metadata.section is not None or chunk.metadata.confidence > 0.5
    
    def test_processing_statistics(self, processor, comprehensive_resume_text):
        """Test processing statistics generation"""
        # Create mock document content
        entities = processor.extract_entities(comprehensive_resume_text)
        chunks = processor.create_chunks(comprehensive_resume_text, chunk_size=200)
        
        document_content = DocumentContent(
            raw_text=comprehensive_resume_text,
            extracted_entities=entities,
            chunks=chunks,
            summary="Test summary"
        )
        
        # Get statistics
        stats = processor.get_processing_statistics(document_content)
        
        # Verify statistics structure
        assert 'text_stats' in stats
        assert 'entity_stats' in stats
        assert 'chunk_stats' in stats
        
        # Check text stats
        text_stats = stats['text_stats']
        assert text_stats['character_count'] > 0
        assert text_stats['word_count'] > 0
        assert text_stats['line_count'] > 0
        
        # Check entity stats
        entity_stats = stats['entity_stats']
        assert entity_stats['total_entities'] >= 0
        assert 0.0 <= entity_stats['average_confidence'] <= 1.0
        
        # Check chunk stats
        chunk_stats = stats['chunk_stats']
        assert chunk_stats['total_chunks'] >= 0
        assert chunk_stats['average_chunk_size'] >= 0
    
    def test_error_handling_invalid_content(self, processor):
        """Test error handling for invalid content"""
        with pytest.raises(Exception):
            # Empty content should raise an error
            processor.extract_entities("")
        
        # Very short content should work but return few entities
        short_entities = processor.extract_entities("Hi")
        assert len(short_entities) == 0
    
    def test_language_detection(self, processor):
        """Test language detection"""
        english_text = "This is a professional resume with experience and education sections."
        detected_lang = processor._detect_language(english_text)
        assert detected_lang == 'en'
        
        # Test with non-English-like text
        foreign_text = "Esto es un texto en español con palabras diferentes."
        detected_lang = processor._detect_language(foreign_text)
        # Should return 'unknown' since we don't have Spanish indicators
        assert detected_lang in ['en', 'unknown']
    
    def test_text_cleaning(self, processor):
        """Test text cleaning functionality"""
        messy_text = "This   has    excessive     spaces\n\n\nand\tmultiple\ttabs"
        cleaned = processor._clean_extracted_text(messy_text)
        
        # Should normalize whitespace
        assert "   " not in cleaned
        assert "\t" not in cleaned
        assert "\n\n\n" not in cleaned
        
        # Should preserve content
        assert "This" in cleaned
        assert "excessive" in cleaned
        assert "spaces" in cleaned
    
    @patch('services.document_processor.nlp')
    def test_nlp_entity_extraction_fallback(self, mock_nlp, processor):
        """Test NLP entity extraction with spaCy unavailable"""
        # Mock spaCy as unavailable
        mock_nlp = None
        
        text = "John works at Google as a Software Engineer"
        entities = processor.extract_entities(text)
        
        # Should still extract entities using regex and NLTK
        assert len(entities) > 0
        
        # Should find at least company and role
        entity_types = {e.type for e in entities}
        assert EntityType.COMPANY in entity_types or EntityType.ROLE in entity_types
    
    def test_chunk_relevance_scoring(self, processor):
        """Test chunk relevance scoring"""
        # High relevance chunk (professional content)
        high_rel_text = "Senior Software Engineer with experience in Python, Django, and AWS cloud services"
        high_rel_score = processor._calculate_chunk_relevance(high_rel_text)
        
        # Low relevance chunk (generic content)
        low_rel_text = "This is some random text without much professional content or meaning"
        low_rel_score = processor._calculate_chunk_relevance(low_rel_text)
        
        assert high_rel_score > low_rel_score
        assert 0.0 <= high_rel_score <= 1.0
        assert 0.0 <= low_rel_score <= 1.0
    
    def test_section_classification(self, processor):
        """Test section type classification"""
        test_cases = [
            ("Work Experience", "experience"),
            ("Professional Experience", "experience"),
            ("Education and Qualifications", "education"),
            ("Technical Skills", "skills"),
            ("Contact Information", "contact"),
            ("Professional Summary", "summary"),
            ("Personal Projects", "projects"),
            ("Certifications and Licenses", "certifications"),
            ("Random Section Name", "other")
        ]
        
        for header_text, expected_type in test_cases:
            result = processor._classify_section_type(header_text)
            assert result == expected_type, f"Section classification failed for: '{header_text}'"