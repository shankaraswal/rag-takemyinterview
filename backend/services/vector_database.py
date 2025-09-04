"""
Vector database service using FAISS for local vector storage and similarity search
"""
import os
import json
import pickle
import logging
import numpy as np
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path
import faiss
from sentence_transformers import SentenceTransformer
import uuid

from models.document import DocumentChunk, ChunkMetadata

logger = logging.getLogger(__name__)


class VectorDatabase:
    """
    FAISS-based vector database for storing and searching document embeddings
    """
    
    def __init__(self, 
                 model_name: str = "all-MiniLM-L6-v2",
                 index_path: str = "./data/vector_db",
                 dimension: int = 384):
        """
        Initialize the vector database
        
        Args:
            model_name: Name of the sentence transformer model
            index_path: Path to store the FAISS index and metadata
            dimension: Dimension of the embeddings (384 for all-MiniLM-L6-v2)
        """
        self.model_name = model_name
        self.index_path = Path(index_path)
        self.dimension = dimension
        
        # Create directory if it doesn't exist
        self.index_path.mkdir(parents=True, exist_ok=True)
        
        # Initialize sentence transformer model
        try:
            self.encoder = SentenceTransformer(model_name)
            logger.info(f"Loaded sentence transformer model: {model_name}")
        except Exception as e:
            logger.error(f"Failed to load sentence transformer model: {e}")
            raise
        
        # Initialize FAISS index
        self.index = None
        self.chunk_metadata = {}  # Maps index ID to chunk metadata
        self.id_to_index = {}     # Maps chunk ID to FAISS index position
        self.index_to_id = {}     # Maps FAISS index position to chunk ID
        
        # Load existing index if available
        self._load_index()
    
    def _load_index(self) -> None:
        """Load existing FAISS index and metadata from disk"""
        index_file = self.index_path / "faiss_index.bin"
        metadata_file = self.index_path / "metadata.json"
        mappings_file = self.index_path / "mappings.pkl"
        
        try:
            if index_file.exists() and metadata_file.exists() and mappings_file.exists():
                # Load FAISS index
                self.index = faiss.read_index(str(index_file))
                
                # Load metadata
                with open(metadata_file, 'r') as f:
                    self.chunk_metadata = json.load(f)
                
                # Load ID mappings
                with open(mappings_file, 'rb') as f:
                    mappings = pickle.load(f)
                    self.id_to_index = mappings.get('id_to_index', {})
                    self.index_to_id = mappings.get('index_to_id', {})
                
                logger.info(f"Loaded existing index with {self.index.ntotal} vectors")
            else:
                # Create new index
                self._create_new_index()
                
        except Exception as e:
            logger.warning(f"Failed to load existing index: {e}. Creating new index.")
            self._create_new_index()
    
    def _create_new_index(self) -> None:
        """Create a new FAISS index"""
        # Use IndexFlatIP for cosine similarity (after L2 normalization)
        self.index = faiss.IndexFlatIP(self.dimension)
        self.chunk_metadata = {}
        self.id_to_index = {}
        self.index_to_id = {}
        logger.info(f"Created new FAISS index with dimension {self.dimension}")
    
    def _save_index(self) -> None:
        """Save FAISS index and metadata to disk"""
        try:
            index_file = self.index_path / "faiss_index.bin"
            metadata_file = self.index_path / "metadata.json"
            mappings_file = self.index_path / "mappings.pkl"
            
            # Save FAISS index
            faiss.write_index(self.index, str(index_file))
            
            # Save metadata
            with open(metadata_file, 'w') as f:
                json.dump(self.chunk_metadata, f, indent=2, default=str)
            
            # Save ID mappings
            mappings = {
                'id_to_index': self.id_to_index,
                'index_to_id': self.index_to_id
            }
            with open(mappings_file, 'wb') as f:
                pickle.dump(mappings, f)
            
            logger.info(f"Saved index with {self.index.ntotal} vectors")
            
        except Exception as e:
            logger.error(f"Failed to save index: {e}")
            raise
    
    def generate_embedding(self, text: str) -> np.ndarray:
        """
        Generate embedding for a text string
        
        Args:
            text: Input text to embed
            
        Returns:
            Normalized embedding vector
        """
        try:
            # Generate embedding
            embedding = self.encoder.encode([text], convert_to_numpy=True)[0]
            
            # Normalize for cosine similarity
            embedding = embedding / np.linalg.norm(embedding)
            
            return embedding.astype(np.float32)
            
        except Exception as e:
            logger.error(f"Failed to generate embedding: {e}")
            raise
    
    def generate_embeddings_batch(self, texts: List[str]) -> np.ndarray:
        """
        Generate embeddings for a batch of texts
        
        Args:
            texts: List of input texts to embed
            
        Returns:
            Array of normalized embedding vectors
        """
        try:
            # Generate embeddings in batch for efficiency
            embeddings = self.encoder.encode(texts, convert_to_numpy=True)
            
            # Normalize each embedding for cosine similarity
            norms = np.linalg.norm(embeddings, axis=1, keepdims=True)
            embeddings = embeddings / norms
            
            return embeddings.astype(np.float32)
            
        except Exception as e:
            logger.error(f"Failed to generate batch embeddings: {e}")
            raise
    
    def add_chunk(self, chunk: DocumentChunk) -> bool:
        """
        Add a document chunk to the vector database
        
        Args:
            chunk: DocumentChunk object with content and metadata
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Generate embedding if not provided
            if chunk.embedding is None:
                embedding = self.generate_embedding(chunk.content)
                chunk.embedding = embedding.tolist()
            else:
                embedding = np.array(chunk.embedding, dtype=np.float32)
                # Ensure it's normalized
                embedding = embedding / np.linalg.norm(embedding)
            
            # Get next index position
            next_index = self.index.ntotal
            
            # Add to FAISS index
            self.index.add(embedding.reshape(1, -1))
            
            # Store metadata and mappings
            self.chunk_metadata[chunk.id] = {
                'content': chunk.content,
                'start_index': chunk.start_index,
                'end_index': chunk.end_index,
                'metadata': chunk.metadata.model_dump(),
                'embedding_norm': float(np.linalg.norm(embedding))
            }
            
            self.id_to_index[chunk.id] = next_index
            self.index_to_id[next_index] = chunk.id
            
            logger.debug(f"Added chunk {chunk.id} to index at position {next_index}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to add chunk {chunk.id}: {e}")
            return False
    
    def add_chunks_batch(self, chunks: List[DocumentChunk]) -> int:
        """
        Add multiple document chunks to the vector database in batch
        
        Args:
            chunks: List of DocumentChunk objects
            
        Returns:
            Number of successfully added chunks
        """
        if not chunks:
            return 0
        
        try:
            # Prepare embeddings
            texts_to_embed = []
            chunks_to_add = []
            
            for chunk in chunks:
                if chunk.embedding is None:
                    texts_to_embed.append(chunk.content)
                    chunks_to_add.append(chunk)
                else:
                    # Use existing embedding
                    embedding = np.array(chunk.embedding, dtype=np.float32)
                    embedding = embedding / np.linalg.norm(embedding)
                    chunk.embedding = embedding.tolist()
                    chunks_to_add.append(chunk)
            
            # Generate embeddings in batch if needed
            if texts_to_embed:
                embeddings = self.generate_embeddings_batch(texts_to_embed)
                embed_idx = 0
                
                for chunk in chunks_to_add:
                    if chunk.embedding is None:
                        chunk.embedding = embeddings[embed_idx].tolist()
                        embed_idx += 1
            
            # Prepare embeddings matrix
            embeddings_matrix = np.array([chunk.embedding for chunk in chunks_to_add], dtype=np.float32)
            
            # Get starting index position
            start_index = self.index.ntotal
            
            # Add all embeddings to FAISS index
            self.index.add(embeddings_matrix)
            
            # Store metadata and mappings
            added_count = 0
            for i, chunk in enumerate(chunks_to_add):
                try:
                    index_pos = start_index + i
                    
                    self.chunk_metadata[chunk.id] = {
                        'content': chunk.content,
                        'start_index': chunk.start_index,
                        'end_index': chunk.end_index,
                        'metadata': chunk.metadata.model_dump(),
                        'embedding_norm': float(np.linalg.norm(chunk.embedding))
                    }
                    
                    self.id_to_index[chunk.id] = index_pos
                    self.index_to_id[index_pos] = chunk.id
                    added_count += 1
                    
                except Exception as e:
                    logger.error(f"Failed to store metadata for chunk {chunk.id}: {e}")
            
            logger.info(f"Added {added_count}/{len(chunks)} chunks to index")
            return added_count
            
        except Exception as e:
            logger.error(f"Failed to add chunks in batch: {e}")
            return 0
    
    def search(self, 
               query: str, 
               k: int = 10, 
               min_score: float = 0.0) -> List[Tuple[str, float, Dict[str, Any]]]:
        """
        Search for similar chunks using semantic similarity
        
        Args:
            query: Search query text
            k: Number of results to return
            min_score: Minimum similarity score threshold
            
        Returns:
            List of tuples (chunk_id, similarity_score, metadata)
        """
        if self.index.ntotal == 0:
            logger.warning("Index is empty, no results to return")
            return []
        
        try:
            # Generate query embedding
            query_embedding = self.generate_embedding(query)
            
            # Search in FAISS index
            scores, indices = self.index.search(query_embedding.reshape(1, -1), k)
            
            results = []
            for score, idx in zip(scores[0], indices[0]):
                # FAISS returns -1 for invalid indices
                if idx == -1:
                    continue
                
                # Convert cosine similarity score (higher is better)
                similarity_score = float(score)
                
                # Apply minimum score threshold
                if similarity_score < min_score:
                    continue
                
                # Get chunk ID and metadata
                chunk_id = self.index_to_id.get(idx)
                if chunk_id and chunk_id in self.chunk_metadata:
                    metadata = self.chunk_metadata[chunk_id]
                    results.append((chunk_id, similarity_score, metadata))
            
            logger.debug(f"Found {len(results)} results for query: {query[:50]}...")
            return results
            
        except Exception as e:
            logger.error(f"Search failed: {e}")
            return []
    
    def search_by_embedding(self, 
                           embedding: np.ndarray, 
                           k: int = 10, 
                           min_score: float = 0.0) -> List[Tuple[str, float, Dict[str, Any]]]:
        """
        Search for similar chunks using a pre-computed embedding
        
        Args:
            embedding: Query embedding vector
            k: Number of results to return
            min_score: Minimum similarity score threshold
            
        Returns:
            List of tuples (chunk_id, similarity_score, metadata)
        """
        if self.index.ntotal == 0:
            return []
        
        try:
            # Ensure embedding is normalized
            embedding = embedding / np.linalg.norm(embedding)
            embedding = embedding.astype(np.float32)
            
            # Search in FAISS index
            scores, indices = self.index.search(embedding.reshape(1, -1), k)
            
            results = []
            for score, idx in zip(scores[0], indices[0]):
                if idx == -1:
                    continue
                
                similarity_score = float(score)
                
                if similarity_score < min_score:
                    continue
                
                chunk_id = self.index_to_id.get(idx)
                if chunk_id and chunk_id in self.chunk_metadata:
                    metadata = self.chunk_metadata[chunk_id]
                    results.append((chunk_id, similarity_score, metadata))
            
            return results
            
        except Exception as e:
            logger.error(f"Embedding search failed: {e}")
            return []
    
    def get_chunk(self, chunk_id: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve a specific chunk by ID
        
        Args:
            chunk_id: ID of the chunk to retrieve
            
        Returns:
            Chunk metadata and content, or None if not found
        """
        return self.chunk_metadata.get(chunk_id)
    
    def remove_chunk(self, chunk_id: str) -> bool:
        """
        Remove a chunk from the vector database
        Note: FAISS doesn't support efficient removal, so this marks as deleted
        
        Args:
            chunk_id: ID of the chunk to remove
            
        Returns:
            True if successful, False otherwise
        """
        try:
            if chunk_id in self.chunk_metadata:
                # Remove from metadata
                del self.chunk_metadata[chunk_id]
                
                # Remove from mappings
                if chunk_id in self.id_to_index:
                    index_pos = self.id_to_index[chunk_id]
                    del self.id_to_index[chunk_id]
                    del self.index_to_id[index_pos]
                
                logger.debug(f"Removed chunk {chunk_id} from metadata")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Failed to remove chunk {chunk_id}: {e}")
            return False
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Get statistics about the vector database
        
        Returns:
            Dictionary with database statistics
        """
        return {
            'total_vectors': self.index.ntotal if self.index else 0,
            'dimension': self.dimension,
            'model_name': self.model_name,
            'index_path': str(self.index_path),
            'metadata_count': len(self.chunk_metadata),
            'mapping_count': len(self.id_to_index)
        }
    
    def save(self) -> None:
        """Save the current state to disk"""
        self._save_index()
    
    def clear(self) -> None:
        """Clear all data from the vector database"""
        try:
            self._create_new_index()
            self._save_index()
            logger.info("Cleared vector database")
        except Exception as e:
            logger.error(f"Failed to clear database: {e}")
            raise
    
    def rebuild_index(self) -> None:
        """
        Rebuild the FAISS index from existing metadata
        Useful for optimization or after bulk deletions
        """
        try:
            if not self.chunk_metadata:
                logger.info("No chunks to rebuild index from")
                return
            
            # Create new index
            new_index = faiss.IndexFlatIP(self.dimension)
            new_id_to_index = {}
            new_index_to_id = {}
            
            # Collect all embeddings and rebuild mappings
            embeddings = []
            chunk_ids = []
            
            for chunk_id, metadata in self.chunk_metadata.items():
                # Get embedding from the chunk metadata
                # The embedding should be stored in the chunk metadata during add_chunk
                if chunk_id in self.id_to_index:
                    # Get the embedding from the original index
                    old_index_pos = self.id_to_index[chunk_id]
                    if old_index_pos < self.index.ntotal:
                        # Reconstruct embedding from FAISS index
                        embedding = self.index.reconstruct(old_index_pos)
                        embeddings.append(embedding)
                        chunk_ids.append(chunk_id)
            
            if embeddings:
                # Add all embeddings to new index
                embeddings_matrix = np.array(embeddings, dtype=np.float32)
                new_index.add(embeddings_matrix)
                
                # Rebuild mappings
                for i, chunk_id in enumerate(chunk_ids):
                    new_id_to_index[chunk_id] = i
                    new_index_to_id[i] = chunk_id
            
            # Replace old index and mappings
            self.index = new_index
            self.id_to_index = new_id_to_index
            self.index_to_id = new_index_to_id
            
            logger.info(f"Rebuilt index with {self.index.ntotal} vectors")
            
        except Exception as e:
            logger.error(f"Failed to rebuild index: {e}")
            raise


class VectorDatabaseManager:
    """
    Manager class for handling multiple vector databases or collections
    """
    
    def __init__(self, base_path: str = "./data/vector_db"):
        self.base_path = Path(base_path)
        self.databases = {}
        self.default_db_name = "default"
    
    def get_database(self, name: str = None) -> VectorDatabase:
        """
        Get or create a vector database instance
        
        Args:
            name: Name of the database (uses default if None)
            
        Returns:
            VectorDatabase instance
        """
        if name is None:
            name = self.default_db_name
        
        if name not in self.databases:
            db_path = self.base_path / name
            self.databases[name] = VectorDatabase(index_path=str(db_path))
        
        return self.databases[name]
    
    def save_all(self) -> None:
        """Save all database instances"""
        for db in self.databases.values():
            db.save()
    
    def get_stats_all(self) -> Dict[str, Dict[str, Any]]:
        """Get statistics for all databases"""
        return {name: db.get_stats() for name, db in self.databases.items()}