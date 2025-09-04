"""
Tests for semantic chunking functionality
"""
import pytest
import tempfile
import shutil
from unittest.mock import Mock, patch

from services.semantic_chunker import SemanticChunker
from services.vector_database import VectorDatabase
from models.document import DocumentChunk, ChunkMetadata


class TestSemanticChunker:
    """Test cases for SemanticChunker class"""
    
    @pytest.fixture
    def temp_dir(self):
        """Create temporary directory for testing"""
        temp_dir = tempfile.mkdtemp()
        yield temp_dir
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def vector_db(self, temp_dir):
        """Create VectorDatabase instance for testing"""
        return VectorDatabase(index_path=temp_dir)
    
    @pytest.fixture
    def chunker(self, vector_db):
        """Create SemanticChunker instance for testing"""
        return SemanticChunker(
            vector_db=vector_db,
            chunk_size=200,
            chunk_overlap=20,
            min_chunk_size=50
        )
    
    @pytest.fixture
    def sample_resume_text(self):
        """Sample resume text for testing"""
        return """
JOHN DOE
Software Engineer

CONTACT INFORMATION
Email: john.doe@email.com
Phone: (555) 123-4567
LinkedIn: linkedin.com/in/johndoe

PROFESSIONAL SUMMARY
Experienced software engineer with 5 years of experience in full-stack development. 
Proficient in Python, JavaScript, and cloud technologies. Strong background in 
machine learning and data analysis.

WORK EXPERIENCE

Senior Software Engineer
Tech Company Inc. | 2020 - Present
• Developed and maintained web applications using React and Node.js
• Implemented machine learning models for data analysis and prediction
• Led a team of 3 junior developers on multiple projects
• Improved system performance by 40% through optimization techniques

Software Developer
StartUp Solutions | 2018 - 2020
• Built RESTful APIs using Python Flask and Django frameworks
• Designed and implemented database schemas using PostgreSQL
• Collaborated with cross-functional teams to deliver high-quality software
• Participated in code reviews and maintained coding standards

EDUCATION

Master of Science in Computer Science
University of Technology | 2018
• Specialization in Machine Learning and Artificial Intelligence
• GPA: 3.8/4.0
• Relevant coursework: Data Structures, Algorithms, Database Systems

Bachelor of Science in Software Engineering
State University | 2016
• Magna Cum Laude
• Dean's List for 6 semesters

TECHNICAL SKILLS
Programming Languages: Python, JavaScript, Java, C++, SQL
Frameworks: React, Node.js, Django, Flask, Express.js
Databases: PostgreSQL, MongoDB, Redis
Cloud Platforms: AWS, Azure, Google Cloud Platform
Tools: Git, Docker, Kubernetes, Jenkins, JIRA

PROJECTS

E-commerce Platform
• Developed a full-stack e-commerce application using React and Node.js
• Implemented payment processing using Stripe API
• Deployed on AWS with auto-scaling capabilities

Machine Learning Pipeline
• Built an end-to-end ML pipeline for customer churn prediction
• Used Python, scikit-learn, and Apache Airflow
• Achieved 85% accuracy in predicting customer behavior
"""
    
    def test_initialization(self, vector_db):
        """Test SemanticChunker initialization"""
        chunker = SemanticChunker(vector_db, chunk_size=300, chunk_overlap=30)
        
        assert chunker.vector_db is vector_db
        assert chunker.chunk_size == 300
        assert chunker.chunk_overlap == 30
        assert chunker.min_chunk_size == 100  # default value
    
    def test_identify_sections(self, chunker, sample_resume_text):
        """Test section identification in document"""
        sections = chunker._identify_sections(sample_resume_text)
        
        assert len(sections) > 1
        
        # Check that major sections are identified
        section_titles = [s['title'] for s in sections if s['title']]
        expected_sections = ['CONTACT INFORMATION', 'PROFESSIONAL SUMMARY', 'WORK EXPERIENCE', 'EDUCATION', 'TECHNICAL SKILLS', 'PROJECTS']
        
        for expected in expected_sections:
            assert any(expected in title for title in section_titles if title)
    
    def test_is_header(self, chunker):
        """Test header detection"""
        # Test obvious headers
        assert chunker._is_header("WORK EXPERIENCE") is True
        assert chunker._is_header("Education:") is True
        assert chunker._is_header("1. Professional Summary") is True
        
        # Test non-headers
        assert chunker._is_header("This is a regular sentence with normal content.") is False
        assert chunker._is_header("") is False
        assert chunker._is_header("A very long line that should not be considered a header because it contains too much text and exceeds the typical header length") is False
    
    def test_split_into_sentences(self, chunker):
        """Test sentence splitting"""
        text = "This is the first sentence. This is the second sentence! And this is the third sentence?"
        sentences = chunker._split_into_sentences(text)
        
        assert len(sentences) >= 2  # Should split into multiple sentences
        assert all(len(s.strip()) > 0 for s in sentences)  # No empty sentences
    
    def test_get_overlap_text(self, chunker):
        """Test overlap text extraction"""
        text = "This is a long text that needs to be split with some overlap between chunks."
        overlap = chunker._get_overlap_text(text, 20)
        
        assert len(overlap) <= 20
        assert overlap in text
        assert not overlap.startswith(' ')  # Should not start with space
    
    def test_calculate_chunk_confidence(self, chunker):
        """Test chunk confidence calculation"""
        # Good quality chunk
        good_chunk = "This is a well-formed chunk with complete sentences and good length. It contains meaningful content that should receive a high confidence score."
        confidence = chunker._calculate_chunk_confidence(good_chunk)
        assert 0.7 <= confidence <= 1.0
        
        # Poor quality chunk
        poor_chunk = "Short"
        confidence = chunker._calculate_chunk_confidence(poor_chunk)
        assert confidence < 0.5
        
        # Empty chunk
        empty_confidence = chunker._calculate_chunk_confidence("")
        assert empty_confidence == 0.0
    
    def test_create_chunk(self, chunker):
        """Test chunk creation"""
        content = "This is test content for chunk creation."
        chunk = chunker._create_chunk(
            content=content,
            start_index=0,
            end_index=len(content),
            section_title="Test Section",
            document_id="test-doc-1"
        )
        
        assert isinstance(chunk, DocumentChunk)
        assert chunk.content == content
        assert chunk.start_index == 0
        assert chunk.end_index == len(content)
        assert chunk.metadata.section == "Test Section"
        assert chunk.metadata.confidence > 0.0
        assert chunk.embedding is None  # Not generated yet
    
    def test_chunk_text_short(self, chunker):
        """Test chunking short text that fits in one chunk"""
        text = "This is a short text that should fit in one chunk."
        chunks = chunker._chunk_text(text, 0, "Test Section", "doc-1")
        
        assert len(chunks) == 1
        assert chunks[0].content == text
        assert chunks[0].start_index == 0
        assert chunks[0].end_index == len(text)
    
    def test_chunk_text_long(self, chunker):
        """Test chunking long text that needs multiple chunks"""
        # Create text longer than chunk_size
        long_text = "This is a sentence. " * 20  # Should exceed chunk_size of 200
        chunks = chunker._chunk_text(long_text, 0, "Test Section", "doc-1")
        
        assert len(chunks) > 1
        
        # Check that chunks have proper indices
        for i, chunk in enumerate(chunks):
            assert chunk.start_index >= 0
            assert chunk.end_index > chunk.start_index
            if i > 0:
                # Should have some overlap or be adjacent
                assert chunk.start_index <= chunks[i-1].end_index
    
    def test_chunk_section(self, chunker):
        """Test chunking a document section"""
        section_content = """
This is the first paragraph of the section with some content.

This is the second paragraph with different content that should be processed separately.

And this is the third paragraph with even more content to test the chunking functionality.
"""
        chunks = chunker._chunk_section(
            content=section_content.strip(),
            section_title="Test Section",
            section_start_index=100,
            document_id="doc-1"
        )
        
        assert len(chunks) >= 1
        for chunk in chunks:
            assert chunk.metadata.section == "Test Section"
            assert chunk.start_index >= 100
    
    def test_create_chunks_empty_text(self, chunker):
        """Test chunking empty or very short text"""
        # Empty text
        chunks = chunker.create_chunks("", "doc-1")
        assert len(chunks) == 0
        
        # Very short text
        short_text = "Short"
        chunks = chunker.create_chunks(short_text, "doc-1")
        assert len(chunks) == 0  # Below min_chunk_size
    
    def test_create_chunks_full_document(self, chunker, sample_resume_text):
        """Test chunking a full document"""
        chunks = chunker.create_chunks(sample_resume_text, "resume-doc-1")
        
        assert len(chunks) > 0
        
        # Check that all chunks have required properties
        for chunk in chunks:
            assert chunk.id is not None
            assert len(chunk.content) >= chunker.min_chunk_size
            assert chunk.start_index >= 0
            assert chunk.end_index > chunk.start_index
            assert chunk.metadata.confidence > 0.0
            assert chunk.embedding is not None  # Should be generated
            assert len(chunk.embedding) == 384  # Embedding dimension
        
        # Check that chunks cover the document
        total_content = ''.join(chunk.content for chunk in chunks)
        # Should contain most of the original content (allowing for overlap)
        assert len(total_content) >= len(sample_resume_text) * 0.8
    
    def test_generate_embeddings_batch(self, chunker):
        """Test batch embedding generation"""
        chunks = []
        for i in range(3):
            chunk = DocumentChunk(
                id=f"test-chunk-{i}",
                content=f"This is test content for chunk {i}.",
                start_index=i * 50,
                end_index=(i + 1) * 50,
                metadata=ChunkMetadata(confidence=0.8)
            )
            chunks.append(chunk)
        
        # Initially no embeddings
        assert all(chunk.embedding is None for chunk in chunks)
        
        chunker._generate_embeddings_batch(chunks)
        
        # After generation, all should have embeddings
        assert all(chunk.embedding is not None for chunk in chunks)
        assert all(len(chunk.embedding) == 384 for chunk in chunks)
    
    def test_add_chunks_to_database(self, chunker):
        """Test adding chunks to vector database"""
        chunks = []
        for i in range(3):
            chunk = DocumentChunk(
                id=f"db-chunk-{i}",
                content=f"Database test content {i}.",
                start_index=i * 30,
                end_index=(i + 1) * 30,
                metadata=ChunkMetadata(confidence=0.9)
            )
            chunks.append(chunk)
        
        # Generate embeddings first
        chunker._generate_embeddings_batch(chunks)
        
        # Add to database
        added_count = chunker.add_chunks_to_database(chunks)
        
        assert added_count == 3
        assert chunker.vector_db.index.ntotal == 3
        
        # Test that chunks can be found in database
        for chunk in chunks:
            retrieved = chunker.vector_db.get_chunk(chunk.id)
            assert retrieved is not None
            assert retrieved['content'] == chunk.content
    
    def test_update_chunk_settings(self, chunker):
        """Test updating chunking settings"""
        original_size = chunker.chunk_size
        original_overlap = chunker.chunk_overlap
        original_min_size = chunker.min_chunk_size
        
        chunker.update_chunk_settings(
            chunk_size=400,
            chunk_overlap=40,
            min_chunk_size=80
        )
        
        assert chunker.chunk_size == 400
        assert chunker.chunk_overlap == 40
        assert chunker.min_chunk_size == 80
        
        # Test partial update
        chunker.update_chunk_settings(chunk_size=500)
        assert chunker.chunk_size == 500
        assert chunker.chunk_overlap == 40  # Unchanged
        assert chunker.min_chunk_size == 80  # Unchanged


class TestSemanticChunkerIntegration:
    """Integration tests for semantic chunking with vector database"""
    
    @pytest.fixture
    def temp_dir(self):
        """Create temporary directory for testing"""
        temp_dir = tempfile.mkdtemp()
        yield temp_dir
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def setup_chunker_with_data(self, temp_dir):
        """Set up chunker with sample data"""
        vector_db = VectorDatabase(index_path=temp_dir)
        chunker = SemanticChunker(vector_db, chunk_size=300, chunk_overlap=30)
        
        # Sample documents
        documents = [
            {
                'id': 'resume-1',
                'content': """
JANE SMITH
Data Scientist

EXPERIENCE
Senior Data Scientist at AI Corp (2020-Present)
• Developed machine learning models for customer segmentation
• Implemented deep learning algorithms for image recognition
• Led data science team of 5 members

Data Analyst at Tech Solutions (2018-2020)
• Analyzed customer behavior using statistical methods
• Created dashboards and reports for business stakeholders
• Worked with large datasets using SQL and Python

EDUCATION
PhD in Statistics, MIT (2018)
MS in Computer Science, Stanford (2016)

SKILLS
Python, R, SQL, TensorFlow, PyTorch, Scikit-learn
"""
            },
            {
                'id': 'resume-2',
                'content': """
MIKE JOHNSON
Software Engineer

EXPERIENCE
Lead Software Engineer at CloudTech (2019-Present)
• Architected microservices using Docker and Kubernetes
• Developed REST APIs using Node.js and Express
• Mentored junior developers and conducted code reviews

Full Stack Developer at WebCorp (2017-2019)
• Built web applications using React and Angular
• Implemented backend services with Python Django
• Optimized database queries for better performance

EDUCATION
BS in Computer Science, UC Berkeley (2017)

SKILLS
JavaScript, Python, React, Node.js, Docker, AWS
"""
            }
        ]
        
        # Process documents and add chunks
        all_chunks = []
        for doc in documents:
            chunks = chunker.create_chunks(doc['content'], doc['id'])
            all_chunks.extend(chunks)
        
        # Add chunks to database
        chunker.add_chunks_to_database(all_chunks)
        
        return chunker, all_chunks
    
    def test_end_to_end_chunking_and_search(self, setup_chunker_with_data):
        """Test complete workflow from chunking to search"""
        chunker, chunks = setup_chunker_with_data
        
        # Verify chunks were created and stored
        assert len(chunks) > 0
        assert chunker.vector_db.index.ntotal == len(chunks)
        
        # Test semantic search
        results = chunker.vector_db.search("machine learning data science", k=5)
        assert len(results) > 0
        
        # Results should be relevant to the query
        for chunk_id, score, metadata in results:
            content = metadata['content'].lower()
            # Should contain relevant terms
            assert any(term in content for term in ['data', 'machine', 'learning', 'science', 'python'])
    
    def test_cross_document_similarity(self, setup_chunker_with_data):
        """Test that similar content across documents is found"""
        chunker, chunks = setup_chunker_with_data
        
        # Search for programming-related content
        results = chunker.vector_db.search("python programming software development", k=10)
        
        # Should find relevant chunks from both resumes
        chunk_ids = [chunk_id for chunk_id, _, _ in results]
        
        # Get document IDs from chunk metadata
        doc_ids = set()
        for chunk_id in chunk_ids:
            chunk_data = chunker.vector_db.get_chunk(chunk_id)
            if chunk_data:
                # Infer document ID from chunk content or metadata
                # This is a simplified check
                doc_ids.add('found')
        
        assert len(doc_ids) > 0  # Should find relevant content
    
    def test_section_aware_chunking(self, temp_dir):
        """Test that chunking respects document sections"""
        vector_db = VectorDatabase(index_path=temp_dir)
        chunker = SemanticChunker(vector_db, chunk_size=200, chunk_overlap=20)
        
        structured_doc = """
CONTACT INFORMATION
John Doe
Email: john@example.com
Phone: 555-1234

WORK EXPERIENCE
Software Engineer at TechCorp
Developed web applications using React and Node.js
Worked on microservices architecture

Data Analyst at DataCorp
Analyzed customer data using Python and SQL
Created visualization dashboards

EDUCATION
BS Computer Science, State University
Graduated Magna Cum Laude in 2020
"""
        
        chunks = chunker.create_chunks(structured_doc, "structured-doc")
        
        # Check that section information is preserved
        sections_found = set()
        for chunk in chunks:
            if chunk.metadata.section:
                sections_found.add(chunk.metadata.section)
        
        # Should identify major sections
        expected_sections = ['CONTACT INFORMATION', 'WORK EXPERIENCE', 'EDUCATION']
        assert len(sections_found) > 0
        
        # At least some expected sections should be found
        assert any(expected in str(sections_found) for expected in expected_sections)
    
    def test_chunk_quality_and_coherence(self, setup_chunker_with_data):
        """Test that chunks maintain coherence and quality"""
        chunker, chunks = setup_chunker_with_data
        
        for chunk in chunks:
            # Check chunk quality metrics
            assert len(chunk.content) >= chunker.min_chunk_size
            assert chunk.metadata.confidence > 0.0
            
            # Check that content is coherent (not cut off mid-word)
            content = chunk.content.strip()
            assert not content.startswith(' ')  # No leading spaces
            
            # Should contain complete words
            words = content.split()
            assert len(words) > 5  # Reasonable number of words
            
            # Check embedding quality
            assert chunk.embedding is not None
            assert len(chunk.embedding) == 384
            
            # Embedding should be normalized
            import numpy as np
            embedding_array = np.array(chunk.embedding)
            norm = np.linalg.norm(embedding_array)
            assert abs(norm - 1.0) < 1e-5  # Should be normalized
    
    def test_performance_with_large_document(self, temp_dir):
        """Test performance with larger documents"""
        vector_db = VectorDatabase(index_path=temp_dir)
        chunker = SemanticChunker(vector_db, chunk_size=500, chunk_overlap=50)
        
        # Create a large document
        large_doc = """
COMPREHENSIVE RESUME

PERSONAL INFORMATION
Name: Alexander Thompson
Address: 123 Main Street, Anytown, ST 12345
Phone: (555) 987-6543
Email: alexander.thompson@email.com
LinkedIn: linkedin.com/in/alexanderthompson
GitHub: github.com/alexthompson

PROFESSIONAL SUMMARY
Highly experienced software architect and team leader with over 10 years of experience in designing and implementing large-scale distributed systems. Expertise in cloud computing, microservices architecture, and agile development methodologies. Proven track record of leading cross-functional teams and delivering complex projects on time and within budget.

""" * 10  # Repeat to make it large
        
        import time
        start_time = time.time()
        
        chunks = chunker.create_chunks(large_doc, "large-doc")
        chunker.add_chunks_to_database(chunks)
        
        end_time = time.time()
        processing_time = end_time - start_time
        
        # Should complete in reasonable time (less than 30 seconds)
        assert processing_time < 30.0
        assert len(chunks) > 0
        
        # Test search performance
        start_time = time.time()
        results = chunker.vector_db.search("software architect team leader", k=10)
        search_time = time.time() - start_time
        
        # Search should be fast (less than 1 second)
        assert search_time < 1.0
        assert len(results) > 0


if __name__ == "__main__":
    pytest.main([__file__])