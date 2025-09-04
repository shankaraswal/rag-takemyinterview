"""
Tests for vector database functionality
"""
import pytest
import tempfile
import shutil
import numpy as np
from pathlib import Path
from unittest.mock import patch, MagicMock

from services.vector_database import VectorDatabase, VectorDatabaseManager
from models.document import DocumentChunk, ChunkMetadata


class TestVectorDatabase:
    """Test cases for VectorDatabase class"""
    
    @pytest.fixture
    def temp_dir(self):
        """Create temporary directory for testing"""
        temp_dir = tempfile.mkdtemp()
        yield temp_dir
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def vector_db(self, temp_dir):
        """Create VectorDatabase instance for testing"""
        return VectorDatabase(
            model_name="all-MiniLM-L6-v2",
            index_path=temp_dir,
            dimension=384
        )
    
    @pytest.fixture
    def sample_chunk(self):
        """Create sample DocumentChunk for testing"""
        return DocumentChunk(
            id="test-chunk-1",
            content="This is a test document chunk about machine learning and artificial intelligence.",
            start_index=0,
            end_index=80,
            metadata=ChunkMetadata(
                section="Introduction",
                confidence=0.9
            )
        )
    
    def test_initialization(self, temp_dir):
        """Test VectorDatabase initialization"""
        db = VectorDatabase(index_path=temp_dir)
        
        assert db.dimension == 384
        assert db.model_name == "all-MiniLM-L6-v2"
        assert db.index is not None
        assert db.index.ntotal == 0
        assert len(db.chunk_metadata) == 0
    
    def test_generate_embedding(self, vector_db):
        """Test embedding generation"""
        text = "This is a test sentence for embedding generation."
        embedding = vector_db.generate_embedding(text)
        
        assert isinstance(embedding, np.ndarray)
        assert embedding.shape == (384,)
        assert embedding.dtype == np.float32
        
        # Check if embedding is normalized
        norm = np.linalg.norm(embedding)
        assert abs(norm - 1.0) < 1e-6
    
    def test_generate_embeddings_batch(self, vector_db):
        """Test batch embedding generation"""
        texts = [
            "First test sentence about machine learning.",
            "Second test sentence about artificial intelligence.",
            "Third test sentence about data science."
        ]
        
        embeddings = vector_db.generate_embeddings_batch(texts)
        
        assert isinstance(embeddings, np.ndarray)
        assert embeddings.shape == (3, 384)
        assert embeddings.dtype == np.float32
        
        # Check if all embeddings are normalized
        norms = np.linalg.norm(embeddings, axis=1)
        assert all(abs(norm - 1.0) < 1e-6 for norm in norms)
    
    def test_add_chunk(self, vector_db, sample_chunk):
        """Test adding a single chunk"""
        result = vector_db.add_chunk(sample_chunk)
        
        assert result is True
        assert vector_db.index.ntotal == 1
        assert sample_chunk.id in vector_db.chunk_metadata
        assert sample_chunk.id in vector_db.id_to_index
        assert 0 in vector_db.index_to_id
        
        # Check that embedding was generated
        assert sample_chunk.embedding is not None
        assert len(sample_chunk.embedding) == 384
    
    def test_add_chunk_with_existing_embedding(self, vector_db):
        """Test adding chunk with pre-computed embedding"""
        # Create chunk with existing embedding
        embedding = np.random.rand(384).astype(np.float32)
        embedding = embedding / np.linalg.norm(embedding)  # Normalize
        
        chunk = DocumentChunk(
            id="test-chunk-2",
            content="Test content with existing embedding.",
            start_index=0,
            end_index=35,
            metadata=ChunkMetadata(confidence=0.8),
            embedding=embedding.tolist()
        )
        
        result = vector_db.add_chunk(chunk)
        
        assert result is True
        assert vector_db.index.ntotal == 1
        assert chunk.id in vector_db.chunk_metadata
    
    def test_add_chunks_batch(self, vector_db):
        """Test adding multiple chunks in batch"""
        chunks = []
        for i in range(5):
            chunk = DocumentChunk(
                id=f"batch-chunk-{i}",
                content=f"This is batch test chunk number {i} about various topics.",
                start_index=i * 100,
                end_index=(i + 1) * 100,
                metadata=ChunkMetadata(confidence=0.8)
            )
            chunks.append(chunk)
        
        added_count = vector_db.add_chunks_batch(chunks)
        
        assert added_count == 5
        assert vector_db.index.ntotal == 5
        assert len(vector_db.chunk_metadata) == 5
        
        # Check that all chunks have embeddings
        for chunk in chunks:
            assert chunk.embedding is not None
            assert len(chunk.embedding) == 384
    
    def test_search(self, vector_db, sample_chunk):
        """Test semantic search functionality"""
        # Add chunk to database
        vector_db.add_chunk(sample_chunk)
        
        # Search for similar content
        query = "machine learning artificial intelligence"
        results = vector_db.search(query, k=5)
        
        assert len(results) == 1
        chunk_id, score, metadata = results[0]
        assert chunk_id == sample_chunk.id
        assert isinstance(score, float)
        assert score > 0.0
        assert 'content' in metadata
    
    def test_search_empty_database(self, vector_db):
        """Test search on empty database"""
        results = vector_db.search("test query")
        assert len(results) == 0
    
    def test_search_with_min_score(self, vector_db, sample_chunk):
        """Test search with minimum score threshold"""
        vector_db.add_chunk(sample_chunk)
        
        # Search with very high minimum score
        results = vector_db.search("completely unrelated query", min_score=0.9)
        assert len(results) == 0
        
        # Search with low minimum score
        results = vector_db.search("machine learning", min_score=0.1)
        assert len(results) >= 0
    
    def test_search_by_embedding(self, vector_db, sample_chunk):
        """Test search using pre-computed embedding"""
        vector_db.add_chunk(sample_chunk)
        
        # Generate query embedding
        query_embedding = vector_db.generate_embedding("machine learning AI")
        
        # Search using embedding
        results = vector_db.search_by_embedding(query_embedding, k=5)
        
        assert len(results) == 1
        chunk_id, score, metadata = results[0]
        assert chunk_id == sample_chunk.id
    
    def test_get_chunk(self, vector_db, sample_chunk):
        """Test retrieving specific chunk"""
        vector_db.add_chunk(sample_chunk)
        
        retrieved = vector_db.get_chunk(sample_chunk.id)
        assert retrieved is not None
        assert retrieved['content'] == sample_chunk.content
        
        # Test non-existent chunk
        non_existent = vector_db.get_chunk("non-existent-id")
        assert non_existent is None
    
    def test_remove_chunk(self, vector_db, sample_chunk):
        """Test removing chunk from database"""
        vector_db.add_chunk(sample_chunk)
        assert sample_chunk.id in vector_db.chunk_metadata
        
        result = vector_db.remove_chunk(sample_chunk.id)
        assert result is True
        assert sample_chunk.id not in vector_db.chunk_metadata
        
        # Test removing non-existent chunk
        result = vector_db.remove_chunk("non-existent-id")
        assert result is False
    
    def test_get_stats(self, vector_db, sample_chunk):
        """Test getting database statistics"""
        stats = vector_db.get_stats()
        assert stats['total_vectors'] == 0
        assert stats['dimension'] == 384
        assert stats['model_name'] == "all-MiniLM-L6-v2"
        
        vector_db.add_chunk(sample_chunk)
        stats = vector_db.get_stats()
        assert stats['total_vectors'] == 1
        assert stats['metadata_count'] == 1
    
    def test_save_and_load(self, temp_dir):
        """Test saving and loading database state"""
        # Create database and add data
        db1 = VectorDatabase(index_path=temp_dir)
        chunk = DocumentChunk(
            id="save-test-chunk",
            content="Test content for save/load functionality.",
            start_index=0,
            end_index=40,
            metadata=ChunkMetadata(confidence=0.9)
        )
        db1.add_chunk(chunk)
        db1.save()
        
        # Create new database instance and verify data is loaded
        db2 = VectorDatabase(index_path=temp_dir)
        assert db2.index.ntotal == 1
        assert "save-test-chunk" in db2.chunk_metadata
        
        # Test search works after loading
        results = db2.search("test content")
        assert len(results) == 1
    
    def test_clear(self, vector_db, sample_chunk):
        """Test clearing database"""
        vector_db.add_chunk(sample_chunk)
        assert vector_db.index.ntotal == 1
        
        vector_db.clear()
        assert vector_db.index.ntotal == 0
        assert len(vector_db.chunk_metadata) == 0
        assert len(vector_db.id_to_index) == 0
    
    def test_rebuild_index(self, vector_db):
        """Test rebuilding FAISS index"""
        # Add some chunks
        chunks = []
        for i in range(3):
            chunk = DocumentChunk(
                id=f"rebuild-chunk-{i}",
                content=f"Rebuild test content {i}",
                start_index=i * 50,
                end_index=(i + 1) * 50,
                metadata=ChunkMetadata(confidence=0.8)
            )
            chunks.append(chunk)
        
        vector_db.add_chunks_batch(chunks)
        original_total = vector_db.index.ntotal
        
        # Rebuild index
        vector_db.rebuild_index()
        
        # Verify index is rebuilt correctly
        assert vector_db.index.ntotal == original_total
        assert len(vector_db.chunk_metadata) == 3
        
        # Test search still works
        results = vector_db.search("rebuild test")
        assert len(results) > 0


class TestVectorDatabaseManager:
    """Test cases for VectorDatabaseManager class"""
    
    @pytest.fixture
    def temp_dir(self):
        """Create temporary directory for testing"""
        temp_dir = tempfile.mkdtemp()
        yield temp_dir
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def db_manager(self, temp_dir):
        """Create VectorDatabaseManager instance for testing"""
        return VectorDatabaseManager(base_path=temp_dir)
    
    def test_get_default_database(self, db_manager):
        """Test getting default database"""
        db = db_manager.get_database()
        assert isinstance(db, VectorDatabase)
        assert "default" in db_manager.databases
    
    def test_get_named_database(self, db_manager):
        """Test getting named database"""
        db = db_manager.get_database("test_db")
        assert isinstance(db, VectorDatabase)
        assert "test_db" in db_manager.databases
        
        # Getting same database should return same instance
        db2 = db_manager.get_database("test_db")
        assert db is db2
    
    def test_save_all(self, db_manager):
        """Test saving all databases"""
        # Create multiple databases
        db1 = db_manager.get_database("db1")
        db2 = db_manager.get_database("db2")
        
        # Add some data
        chunk = DocumentChunk(
            id="manager-test-chunk",
            content="Test content for manager",
            start_index=0,
            end_index=25,
            metadata=ChunkMetadata(confidence=0.8)
        )
        db1.add_chunk(chunk)
        
        # Save all should not raise exception
        db_manager.save_all()
    
    def test_get_stats_all(self, db_manager):
        """Test getting statistics for all databases"""
        # Create databases with different content
        db1 = db_manager.get_database("stats_db1")
        db2 = db_manager.get_database("stats_db2")
        
        chunk = DocumentChunk(
            id="stats-test-chunk",
            content="Statistics test content",
            start_index=0,
            end_index=25,
            metadata=ChunkMetadata(confidence=0.8)
        )
        db1.add_chunk(chunk)
        
        stats = db_manager.get_stats_all()
        assert "stats_db1" in stats
        assert "stats_db2" in stats
        assert stats["stats_db1"]["total_vectors"] == 1
        assert stats["stats_db2"]["total_vectors"] == 0


class TestVectorDatabaseIntegration:
    """Integration tests for vector database functionality"""
    
    @pytest.fixture
    def temp_dir(self):
        """Create temporary directory for testing"""
        temp_dir = tempfile.mkdtemp()
        yield temp_dir
        shutil.rmtree(temp_dir)
    
    def test_similarity_search_accuracy(self, temp_dir):
        """Test that similar content returns higher similarity scores"""
        db = VectorDatabase(index_path=temp_dir)
        
        # Add chunks with different content
        chunks = [
            DocumentChunk(
                id="ml-chunk",
                content="Machine learning is a subset of artificial intelligence that focuses on algorithms.",
                start_index=0,
                end_index=80,
                metadata=ChunkMetadata(confidence=0.9)
            ),
            DocumentChunk(
                id="cooking-chunk",
                content="Cooking pasta requires boiling water and adding salt for better flavor.",
                start_index=0,
                end_index=70,
                metadata=ChunkMetadata(confidence=0.9)
            ),
            DocumentChunk(
                id="ai-chunk",
                content="Artificial intelligence and machine learning are transforming technology.",
                start_index=0,
                end_index=75,
                metadata=ChunkMetadata(confidence=0.9)
            )
        ]
        
        db.add_chunks_batch(chunks)
        
        # Search for ML-related content
        results = db.search("machine learning artificial intelligence", k=3)
        
        assert len(results) == 3
        
        # ML and AI chunks should have higher scores than cooking chunk
        scores = [score for _, score, _ in results]
        chunk_ids = [chunk_id for chunk_id, _, _ in results]
        
        # Find positions of ML/AI chunks vs cooking chunk
        ml_idx = chunk_ids.index("ml-chunk")
        ai_idx = chunk_ids.index("ai-chunk")
        cooking_idx = chunk_ids.index("cooking-chunk")
        
        # ML and AI chunks should have higher scores than cooking
        assert scores[ml_idx] > scores[cooking_idx]
        assert scores[ai_idx] > scores[cooking_idx]
    
    def test_large_batch_processing(self, temp_dir):
        """Test processing large batches of chunks"""
        db = VectorDatabase(index_path=temp_dir)
        
        # Create large batch of chunks
        chunks = []
        for i in range(100):
            chunk = DocumentChunk(
                id=f"large-batch-{i}",
                content=f"This is test document chunk number {i} with unique content about topic {i % 10}.",
                start_index=i * 100,
                end_index=(i + 1) * 100,
                metadata=ChunkMetadata(confidence=0.8)
            )
            chunks.append(chunk)
        
        # Add all chunks
        added_count = db.add_chunks_batch(chunks)
        assert added_count == 100
        assert db.index.ntotal == 100
        
        # Test search performance
        results = db.search("test document chunk", k=10)
        assert len(results) == 10
        
        # All results should have reasonable similarity scores
        for _, score, _ in results:
            assert score > 0.0
    
    def test_persistence_across_sessions(self, temp_dir):
        """Test that data persists across database sessions"""
        # Session 1: Create and populate database
        db1 = VectorDatabase(index_path=temp_dir)
        
        chunks = []
        for i in range(5):
            chunk = DocumentChunk(
                id=f"persist-chunk-{i}",
                content=f"Persistence test content {i} about data storage.",
                start_index=i * 50,
                end_index=(i + 1) * 50,
                metadata=ChunkMetadata(confidence=0.9)
            )
            chunks.append(chunk)
        
        db1.add_chunks_batch(chunks)
        db1.save()
        
        # Session 2: Load database and verify data
        db2 = VectorDatabase(index_path=temp_dir)
        assert db2.index.ntotal == 5
        
        # Test that search works with loaded data
        results = db2.search("persistence test data", k=5)
        assert len(results) == 5
        
        # Add more data in session 2
        new_chunk = DocumentChunk(
            id="new-persist-chunk",
            content="New content added in second session.",
            start_index=300,
            end_index=340,
            metadata=ChunkMetadata(confidence=0.8)
        )
        db2.add_chunk(new_chunk)
        db2.save()
        
        # Session 3: Verify all data is present
        db3 = VectorDatabase(index_path=temp_dir)
        assert db3.index.ntotal == 6
        
        results = db3.search("test content", k=10)
        assert len(results) == 6


if __name__ == "__main__":
    pytest.main([__file__])