"""
Integration tests for vector database with document processing
"""
import pytest
import tempfile
import shutil
import asyncio
from pathlib import Path
from unittest.mock import patch, MagicMock

from services.document_processor import DocumentProcessor
from services.vector_database import VectorDatabase
from services.semantic_chunker import SemanticChunker
from models.document import DocumentContent, ProcessingStatus


class TestVectorDatabaseIntegration:
    """Integration tests for vector database with document processing"""
    
    @pytest.fixture
    def temp_dir(self):
        """Create temporary directory for testing"""
        temp_dir = tempfile.mkdtemp()
        yield temp_dir
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def sample_text_file(self, temp_dir):
        """Create sample text file for testing"""
        content = """
JOHN DOE
Senior Software Engineer

PROFESSIONAL SUMMARY
Experienced software engineer with expertise in Python, JavaScript, and machine learning.
Strong background in full-stack development and data analysis.

WORK EXPERIENCE

Senior Software Engineer | TechCorp Inc. | 2020 - Present
• Developed scalable web applications using React and Node.js
• Implemented machine learning models for predictive analytics
• Led cross-functional teams to deliver high-quality software solutions
• Optimized database performance and reduced query response time by 40%

Software Developer | StartUp Solutions | 2018 - 2020
• Built RESTful APIs using Python Flask and Django frameworks
• Designed and implemented microservices architecture
• Collaborated with product managers to define technical requirements
• Mentored junior developers and conducted code reviews

EDUCATION

Master of Science in Computer Science | MIT | 2018
• Specialization: Machine Learning and Artificial Intelligence
• Thesis: "Deep Learning Applications in Natural Language Processing"
• GPA: 3.9/4.0

Bachelor of Science in Software Engineering | Stanford University | 2016
• Magna Cum Laude, Dean's List for 6 semesters
• Relevant Coursework: Data Structures, Algorithms, Database Systems

TECHNICAL SKILLS
Programming Languages: Python, JavaScript, Java, C++, SQL, R
Web Technologies: React, Angular, Node.js, Express.js, HTML5, CSS3
Frameworks: Django, Flask, Spring Boot, TensorFlow, PyTorch
Databases: PostgreSQL, MongoDB, Redis, MySQL
Cloud Platforms: AWS, Azure, Google Cloud Platform
Tools: Git, Docker, Kubernetes, Jenkins, JIRA, Confluence

PROJECTS

E-commerce Platform
• Developed full-stack e-commerce application using MERN stack
• Implemented secure payment processing with Stripe integration
• Built recommendation system using collaborative filtering
• Deployed on AWS with auto-scaling and load balancing

Machine Learning Pipeline
• Created end-to-end ML pipeline for customer churn prediction
• Used Python, scikit-learn, and Apache Airflow for workflow management
• Achieved 87% accuracy in predicting customer behavior
• Reduced customer acquisition costs by 25%

CERTIFICATIONS
• AWS Certified Solutions Architect - Associate
• Google Cloud Professional Data Engineer
• Certified Kubernetes Administrator (CKA)
"""
        
        file_path = Path(temp_dir) / "sample_resume.txt"
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
        
        return str(file_path)
    
    @pytest.fixture
    def document_processor(self, temp_dir):
        """Create DocumentProcessor with temporary directories"""
        upload_dir = Path(temp_dir) / "uploads"
        vector_db_dir = Path(temp_dir) / "vector_db"
        
        return DocumentProcessor(
            upload_dir=str(upload_dir),
            vector_db_path=str(vector_db_dir)
        )
    
    @pytest.mark.asyncio
    async def test_document_processing_with_embeddings(self, document_processor, sample_text_file):
        """Test complete document processing with embedding generation"""
        document_id = "test-resume-001"
        
        # Process document with embeddings
        content = await document_processor.process_document_with_embeddings(
            file_path=sample_text_file,
            document_id=document_id,
            generate_embeddings=True,
            chunk_size=400,
            chunk_overlap=40
        )
        
        # Verify document content
        assert isinstance(content, DocumentContent)
        assert len(content.raw_text) > 0
        assert len(content.extracted_entities) > 0
        assert len(content.chunks) > 0
        assert content.summary is not None
        
        # Verify chunks have embeddings
        for chunk in content.chunks:
            assert chunk.embedding is not None
            assert len(chunk.embedding) == 384  # Sentence transformer dimension
            assert chunk.metadata.confidence > 0.0
        
        # Verify chunks are stored in vector database
        stats = document_processor.get_vector_database_stats()
        assert stats['total_vectors'] == len(content.chunks)
        assert stats['metadata_count'] == len(content.chunks)
    
    @pytest.mark.asyncio
    async def test_document_processing_without_embeddings(self, document_processor, sample_text_file):
        """Test document processing without embedding generation"""
        document_id = "test-resume-002"
        
        # Process document without embeddings
        content = await document_processor.process_document_with_embeddings(
            file_path=sample_text_file,
            document_id=document_id,
            generate_embeddings=False
        )
        
        # Verify document content
        assert isinstance(content, DocumentContent)
        assert len(content.chunks) > 0
        
        # Verify chunks don't have embeddings
        for chunk in content.chunks:
            assert chunk.embedding is None
        
        # Verify no chunks are stored in vector database
        stats = document_processor.get_vector_database_stats()
        assert stats['total_vectors'] == 0
    
    @pytest.mark.asyncio
    async def test_semantic_search_functionality(self, document_processor, sample_text_file):
        """Test semantic search after document processing"""
        document_id = "test-resume-003"
        
        # Process document with embeddings
        await document_processor.process_document_with_embeddings(
            file_path=sample_text_file,
            document_id=document_id,
            generate_embeddings=True
        )
        
        # Test various search queries
        test_queries = [
            "machine learning artificial intelligence",
            "python programming software development",
            "web development react node.js",
            "database optimization performance",
            "AWS cloud computing"
        ]
        
        for query in test_queries:
            results = document_processor.search_similar_content(
                query=query,
                k=5,
                min_score=0.1
            )
            
            # Should find relevant results
            assert len(results) > 0
            
            # Verify result structure
            for result in results:
                assert 'chunk_id' in result
                assert 'similarity_score' in result
                assert 'content' in result
                assert 'metadata' in result
                assert isinstance(result['similarity_score'], float)
                assert result['similarity_score'] > 0.0
                assert len(result['content']) > 0
    
    @pytest.mark.asyncio
    async def test_multiple_documents_processing(self, document_processor, temp_dir):
        """Test processing multiple documents and cross-document search"""
        # Create multiple sample documents
        documents = [
            {
                'id': 'resume-ml-engineer',
                'content': """
ALICE CHEN
Machine Learning Engineer

EXPERIENCE
Senior ML Engineer at AI Innovations (2021-Present)
• Developed deep learning models for computer vision applications
• Implemented natural language processing systems using transformers
• Built MLOps pipelines for model deployment and monitoring

ML Researcher at DataTech (2019-2021)
• Researched novel neural network architectures
• Published papers on reinforcement learning algorithms
• Collaborated with academic institutions on AI research

SKILLS
Python, TensorFlow, PyTorch, Scikit-learn, Pandas, NumPy
Deep Learning, Computer Vision, NLP, Reinforcement Learning
"""
            },
            {
                'id': 'resume-backend-dev',
                'content': """
BOB SMITH
Backend Developer

EXPERIENCE
Senior Backend Developer at CloudSystems (2020-Present)
• Designed and implemented microservices using Go and Docker
• Built high-performance APIs handling millions of requests per day
• Optimized database queries and improved system scalability

Software Engineer at WebServices (2018-2020)
• Developed REST APIs using Node.js and Express
• Implemented caching strategies with Redis
• Worked with PostgreSQL and MongoDB databases

SKILLS
Go, Node.js, Python, JavaScript, SQL
Docker, Kubernetes, Redis, PostgreSQL, MongoDB
Microservices, API Design, Database Optimization
"""
            }
        ]
        
        # Create temporary files and process documents
        for doc in documents:
            file_path = Path(temp_dir) / f"{doc['id']}.txt"
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(doc['content'])
            
            await document_processor.process_document_with_embeddings(
                file_path=str(file_path),
                document_id=doc['id'],
                generate_embeddings=True
            )
        
        # Test cross-document search
        search_tests = [
            {
                'query': 'machine learning deep learning',
                'expected_doc': 'resume-ml-engineer'
            },
            {
                'query': 'backend API microservices',
                'expected_doc': 'resume-backend-dev'
            },
            {
                'query': 'python programming',
                'expected_docs': ['resume-ml-engineer', 'resume-backend-dev']  # Both mention Python
            }
        ]
        
        for test in search_tests:
            results = document_processor.search_similar_content(
                query=test['query'],
                k=10,
                min_score=0.1
            )
            
            assert len(results) > 0
            
            # Check that results are relevant
            result_contents = [r['content'].lower() for r in results]
            query_terms = test['query'].lower().split()
            
            # At least some results should contain query terms
            relevant_results = 0
            for content in result_contents:
                if any(term in content for term in query_terms):
                    relevant_results += 1
            
            assert relevant_results > 0, f"No relevant results found for query: {test['query']}"
    
    def test_vector_database_persistence(self, document_processor, sample_text_file):
        """Test that vector database persists data correctly"""
        document_id = "persistence-test"
        
        # Process document
        asyncio.run(document_processor.process_document_with_embeddings(
            file_path=sample_text_file,
            document_id=document_id,
            generate_embeddings=True
        ))
        
        # Save database
        document_processor.save_vector_database()
        
        # Get initial stats
        initial_stats = document_processor.get_vector_database_stats()
        initial_count = initial_stats['total_vectors']
        
        # Create new processor instance (simulating restart)
        new_processor = DocumentProcessor(
            upload_dir=document_processor.upload_dir,
            vector_db_path=document_processor.vector_db.index_path.parent
        )
        
        # Check that data was loaded
        loaded_stats = new_processor.get_vector_database_stats()
        assert loaded_stats['total_vectors'] == initial_count
        
        # Test that search still works
        results = new_processor.search_similar_content("software engineer python")
        assert len(results) > 0
    
    def test_chunking_settings_update(self, document_processor, sample_text_file):
        """Test updating chunking settings"""
        document_id = "chunking-test"
        
        # Process with default settings
        content1 = asyncio.run(document_processor.process_document_with_embeddings(
            file_path=sample_text_file,
            document_id=f"{document_id}-1",
            generate_embeddings=True,
            chunk_size=300,
            chunk_overlap=30
        ))
        
        # Update settings and process again
        content2 = asyncio.run(document_processor.process_document_with_embeddings(
            file_path=sample_text_file,
            document_id=f"{document_id}-2",
            generate_embeddings=True,
            chunk_size=600,
            chunk_overlap=60
        ))
        
        # Should have different number of chunks due to different chunk sizes
        # (Larger chunks should result in fewer total chunks)
        assert len(content1.chunks) != len(content2.chunks)
        
        # Verify chunk sizes are different
        avg_size_1 = sum(len(chunk.content) for chunk in content1.chunks) / len(content1.chunks)
        avg_size_2 = sum(len(chunk.content) for chunk in content2.chunks) / len(content2.chunks)
        
        # Larger chunk size should result in larger average chunk size
        assert avg_size_2 > avg_size_1
    
    def test_vector_database_operations(self, document_processor, sample_text_file):
        """Test vector database management operations"""
        document_id = "operations-test"
        
        # Process document
        asyncio.run(document_processor.process_document_with_embeddings(
            file_path=sample_text_file,
            document_id=document_id,
            generate_embeddings=True
        ))
        
        # Check stats
        stats = document_processor.get_vector_database_stats()
        assert stats['total_vectors'] > 0
        
        # Test search
        results = document_processor.search_similar_content("software engineer")
        assert len(results) > 0
        
        # Clear database
        document_processor.clear_vector_database()
        
        # Verify database is empty
        stats_after_clear = document_processor.get_vector_database_stats()
        assert stats_after_clear['total_vectors'] == 0
        
        # Search should return no results
        results_after_clear = document_processor.search_similar_content("software engineer")
        assert len(results_after_clear) == 0
    
    @pytest.mark.asyncio
    async def test_error_handling_in_processing(self, document_processor, temp_dir):
        """Test error handling in document processing with embeddings"""
        # Test with non-existent file
        with pytest.raises(Exception):
            await document_processor.process_document_with_embeddings(
                file_path="/non/existent/file.txt",
                document_id="error-test",
                generate_embeddings=True
            )
        
        # Test with empty file
        empty_file = Path(temp_dir) / "empty.txt"
        empty_file.write_text("")
        
        # Should handle empty file gracefully
        content = await document_processor.process_document_with_embeddings(
            file_path=str(empty_file),
            document_id="empty-test",
            generate_embeddings=True
        )
        
        # Should return content with empty or minimal chunks
        assert isinstance(content, DocumentContent)
        assert len(content.chunks) == 0  # Empty file should produce no chunks
    
    def test_search_with_filters(self, document_processor, sample_text_file):
        """Test search functionality with various filters"""
        document_id = "search-filter-test"
        
        # Process document
        asyncio.run(document_processor.process_document_with_embeddings(
            file_path=sample_text_file,
            document_id=document_id,
            generate_embeddings=True
        ))
        
        # Test search with different parameters
        # High similarity threshold
        high_threshold_results = document_processor.search_similar_content(
            query="machine learning",
            k=5,
            min_score=0.8
        )
        
        # Low similarity threshold
        low_threshold_results = document_processor.search_similar_content(
            query="machine learning",
            k=5,
            min_score=0.1
        )
        
        # Low threshold should return more or equal results
        assert len(low_threshold_results) >= len(high_threshold_results)
        
        # Test with different k values
        small_k_results = document_processor.search_similar_content(
            query="software engineer",
            k=2,
            min_score=0.0
        )
        
        large_k_results = document_processor.search_similar_content(
            query="software engineer",
            k=10,
            min_score=0.0
        )
        
        # Should respect k parameter
        assert len(small_k_results) <= 2
        assert len(large_k_results) >= len(small_k_results)


if __name__ == "__main__":
    pytest.main([__file__])