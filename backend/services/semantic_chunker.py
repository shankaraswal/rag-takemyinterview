"""
Semantic chunking service for creating meaningful document chunks with embeddings
"""
import re
import uuid
import logging
from typing import List, Dict, Any, Optional, Tuple
import numpy as np
from sentence_transformers import SentenceTransformer

from models.document import DocumentChunk, ChunkMetadata
from services.vector_database import VectorDatabase

logger = logging.getLogger(__name__)


class SemanticChunker:
    """
    Service for creating semantic chunks from document text with intelligent splitting
    """
    
    def __init__(self, 
                 vector_db: VectorDatabase,
                 chunk_size: int = 500,
                 chunk_overlap: int = 50,
                 min_chunk_size: int = 100):
        """
        Initialize the semantic chunker
        
        Args:
            vector_db: VectorDatabase instance for storing embeddings
            chunk_size: Target size for chunks (in characters)
            chunk_overlap: Overlap between consecutive chunks
            min_chunk_size: Minimum chunk size to avoid very small chunks
        """
        self.vector_db = vector_db
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.min_chunk_size = min_chunk_size
        
        # Sentence boundary patterns
        self.sentence_endings = re.compile(r'[.!?]+\s+')
        self.paragraph_breaks = re.compile(r'\n\s*\n')
        
        # Section header patterns (from document processor)
        self.header_patterns = [
            r'^[A-Z\s]{3,}$',  # All caps headers
            r'^[A-Z][a-z\s]+:?\s*$',  # Title case headers
            r'^\d+\.\s+[A-Z][a-z\s]+$',  # Numbered headers
            r'^[A-Z][A-Z\s]+[A-Z]$'  # Headers in all caps
        ]
    
    def create_chunks(self, 
                     text: str, 
                     document_id: str,
                     metadata: Optional[Dict[str, Any]] = None) -> List[DocumentChunk]:
        """
        Create semantic chunks from document text
        
        Args:
            text: Input text to chunk
            document_id: ID of the source document
            metadata: Additional metadata to include in chunks
            
        Returns:
            List of DocumentChunk objects with embeddings
        """
        if not text or len(text.strip()) < self.min_chunk_size:
            logger.warning(f"Text too short for chunking: {len(text)} characters")
            return []
        
        try:
            # First, identify document structure
            sections = self._identify_sections(text)
            
            # Create chunks respecting document structure
            chunks = []
            for section in sections:
                section_chunks = self._chunk_section(
                    section['content'], 
                    section['title'], 
                    section['start_index'],
                    document_id,
                    metadata
                )
                chunks.extend(section_chunks)
            
            # Generate embeddings for all chunks
            self._generate_embeddings_batch(chunks)
            
            logger.info(f"Created {len(chunks)} chunks from document {document_id}")
            return chunks
            
        except Exception as e:
            logger.error(f"Failed to create chunks: {e}")
            return []
    
    def _identify_sections(self, text: str) -> List[Dict[str, Any]]:
        """
        Identify sections in the document based on headers and structure
        
        Args:
            text: Input text
            
        Returns:
            List of section dictionaries with title, content, and start_index
        """
        sections = []
        lines = text.split('\n')
        current_section = {'title': None, 'content': [], 'start_index': 0}
        current_index = 0
        
        for line in lines:
            line_stripped = line.strip()
            
            # Check if this line is a header
            is_header = self._is_header(line_stripped)
            
            if is_header and current_section['content']:
                # Save current section and start new one
                current_section['content'] = '\n'.join(current_section['content'])
                if current_section['content'].strip():  # Only add if has content
                    sections.append(current_section)
                
                current_section = {
                    'title': line_stripped,
                    'content': [],
                    'start_index': current_index
                }
            elif is_header and not current_section['content']:
                # Update title of current section
                current_section['title'] = line_stripped
                current_section['start_index'] = current_index
            else:
                # Add line to current section
                current_section['content'].append(line)
            
            current_index += len(line) + 1  # +1 for newline
        
        # Add final section
        if current_section['content']:
            current_section['content'] = '\n'.join(current_section['content'])
            if current_section['content'].strip():  # Only add if has content
                sections.append(current_section)
        
        # If no sections were identified, treat entire text as one section
        if not sections:
            sections = [{
                'title': None,
                'content': text,
                'start_index': 0
            }]
        
        return sections
    
    def _is_header(self, line: str) -> bool:
        """
        Determine if a line is likely a header
        
        Args:
            line: Text line to check
            
        Returns:
            True if line appears to be a header
        """
        if not line or len(line) > 100:  # Headers are usually short
            return False
        
        # Check against header patterns
        for pattern in self.header_patterns:
            if re.match(pattern, line):
                return True
        
        # Additional heuristics
        # All caps and short
        if line.isupper() and len(line.split()) <= 5:
            return True
        
        # Ends with colon and short
        if line.endswith(':') and len(line.split()) <= 4:
            return True
        
        # Common header words
        header_words = [
            'experience', 'education', 'skills', 'summary', 'objective', 
            'contact', 'projects', 'certifications', 'achievements', 
            'awards', 'publications', 'references', 'work history',
            'employment', 'qualifications', 'background', 'profile'
        ]
        
        line_lower = line.lower()
        if any(word in line_lower for word in header_words) and len(line.split()) <= 3:
            return True
        
        return False
    
    def _chunk_section(self, 
                      content: str, 
                      section_title: Optional[str],
                      section_start_index: int,
                      document_id: str,
                      metadata: Optional[Dict[str, Any]] = None) -> List[DocumentChunk]:
        """
        Create chunks from a document section
        
        Args:
            content: Section content
            section_title: Title of the section (if any)
            section_start_index: Starting index of section in document
            document_id: ID of the source document
            metadata: Additional metadata
            
        Returns:
            List of DocumentChunk objects
        """
        if not content or len(content.strip()) < self.min_chunk_size:
            return []
        
        chunks = []
        
        # Try to split by paragraphs first
        paragraphs = self.paragraph_breaks.split(content)
        
        if len(paragraphs) > 1:
            # Process each paragraph separately
            current_pos = section_start_index
            for paragraph in paragraphs:
                if paragraph.strip():
                    para_chunks = self._chunk_text(
                        paragraph.strip(), 
                        current_pos, 
                        section_title,
                        document_id,
                        metadata
                    )
                    chunks.extend(para_chunks)
                    current_pos += len(paragraph) + 2  # +2 for paragraph break
        else:
            # Single paragraph or no clear paragraph breaks
            chunks = self._chunk_text(
                content, 
                section_start_index, 
                section_title,
                document_id,
                metadata
            )
        
        return chunks
    
    def _chunk_text(self, 
                   text: str, 
                   start_index: int,
                   section_title: Optional[str],
                   document_id: str,
                   metadata: Optional[Dict[str, Any]] = None) -> List[DocumentChunk]:
        """
        Create chunks from text using intelligent splitting
        
        Args:
            text: Text to chunk
            start_index: Starting index in the document
            section_title: Title of the section containing this text
            document_id: ID of the source document
            metadata: Additional metadata
            
        Returns:
            List of DocumentChunk objects
        """
        chunks = []
        
        # Skip if text is too short
        if len(text.strip()) < self.min_chunk_size:
            return chunks
        
        if len(text) <= self.chunk_size:
            # Text fits in one chunk
            chunk = self._create_chunk(
                text, 
                start_index, 
                start_index + len(text),
                section_title,
                document_id,
                metadata
            )
            chunks.append(chunk)
            return chunks
        
        # Split text into sentences for better boundaries
        sentences = self._split_into_sentences(text)
        
        current_chunk = ""
        current_start = start_index
        sentence_start = 0
        
        for sentence in sentences:
            # Check if adding this sentence would exceed chunk size
            if len(current_chunk) + len(sentence) > self.chunk_size and current_chunk:
                # Create chunk with current content
                chunk_end = current_start + len(current_chunk)
                chunk = self._create_chunk(
                    current_chunk.strip(),
                    current_start,
                    chunk_end,
                    section_title,
                    document_id,
                    metadata
                )
                chunks.append(chunk)
                
                # Start new chunk with overlap
                overlap_text = self._get_overlap_text(current_chunk, self.chunk_overlap)
                current_chunk = overlap_text + sentence
                current_start = chunk_end - len(overlap_text)
            else:
                # Add sentence to current chunk
                if current_chunk:
                    current_chunk += " " + sentence
                else:
                    current_chunk = sentence
        
        # Add final chunk if there's remaining content and it meets minimum size
        if current_chunk.strip() and len(current_chunk.strip()) >= self.min_chunk_size:
            chunk_end = current_start + len(current_chunk)
            chunk = self._create_chunk(
                current_chunk.strip(),
                current_start,
                chunk_end,
                section_title,
                document_id,
                metadata
            )
            chunks.append(chunk)
        
        return chunks
    
    def _split_into_sentences(self, text: str) -> List[str]:
        """
        Split text into sentences using regex patterns
        
        Args:
            text: Input text
            
        Returns:
            List of sentences
        """
        # Split on sentence endings
        sentences = self.sentence_endings.split(text)
        
        # Clean up and filter empty sentences
        cleaned_sentences = []
        for sentence in sentences:
            sentence = sentence.strip()
            if sentence and len(sentence) > 10:  # Avoid very short fragments
                cleaned_sentences.append(sentence)
        
        # If no good sentence splits found, split by length
        if not cleaned_sentences:
            # Fallback to word-based splitting
            words = text.split()
            sentence_length = 20  # words per sentence
            
            for i in range(0, len(words), sentence_length):
                sentence = ' '.join(words[i:i + sentence_length])
                if sentence.strip():
                    cleaned_sentences.append(sentence)
        
        return cleaned_sentences
    
    def _get_overlap_text(self, text: str, overlap_size: int) -> str:
        """
        Get the last part of text for overlap with next chunk
        
        Args:
            text: Source text
            overlap_size: Number of characters for overlap
            
        Returns:
            Overlap text
        """
        if len(text) <= overlap_size:
            return text
        
        # Try to find a good word boundary for overlap
        overlap_text = text[-overlap_size:]
        
        # Find the first space to avoid cutting words
        space_index = overlap_text.find(' ')
        if space_index > 0:
            overlap_text = overlap_text[space_index + 1:]
        
        return overlap_text
    
    def _create_chunk(self, 
                     content: str, 
                     start_index: int, 
                     end_index: int,
                     section_title: Optional[str],
                     document_id: str,
                     metadata: Optional[Dict[str, Any]] = None) -> DocumentChunk:
        """
        Create a DocumentChunk object
        
        Args:
            content: Chunk content
            start_index: Starting index in document
            end_index: Ending index in document
            section_title: Title of the section
            document_id: ID of the source document
            metadata: Additional metadata
            
        Returns:
            DocumentChunk object
        """
        chunk_id = str(uuid.uuid4())
        
        # Calculate confidence based on chunk quality
        confidence = self._calculate_chunk_confidence(content)
        
        chunk_metadata = ChunkMetadata(
            section=section_title,
            confidence=confidence,
            relevance_score=None  # Will be set during retrieval
        )
        
        # Add any additional metadata
        if metadata:
            # Store additional metadata in a custom way if needed
            pass
        
        return DocumentChunk(
            id=chunk_id,
            content=content,
            start_index=start_index,
            end_index=end_index,
            metadata=chunk_metadata,
            embedding=None  # Will be generated later
        )
    
    def _calculate_chunk_confidence(self, content: str) -> float:
        """
        Calculate confidence score for a chunk based on content quality
        
        Args:
            content: Chunk content
            
        Returns:
            Confidence score between 0.0 and 1.0
        """
        if not content:
            return 0.0
        
        confidence = 0.5  # Base confidence
        
        # Adjust based on length
        if len(content) >= self.min_chunk_size:
            confidence += 0.2
        
        # Adjust based on sentence completeness
        if content.strip().endswith(('.', '!', '?')):
            confidence += 0.1
        
        # Adjust based on word count
        word_count = len(content.split())
        if word_count >= 20:
            confidence += 0.1
        
        # Penalize very short chunks
        if len(content) < self.min_chunk_size // 2:
            confidence -= 0.2
        
        # Ensure confidence is within bounds
        return max(0.0, min(1.0, confidence))
    
    def _generate_embeddings_batch(self, chunks: List[DocumentChunk]) -> None:
        """
        Generate embeddings for a batch of chunks
        
        Args:
            chunks: List of DocumentChunk objects to generate embeddings for
        """
        if not chunks:
            return
        
        try:
            # Extract content for embedding generation
            texts = [chunk.content for chunk in chunks]
            
            # Generate embeddings in batch
            embeddings = self.vector_db.generate_embeddings_batch(texts)
            
            # Assign embeddings to chunks
            for chunk, embedding in zip(chunks, embeddings):
                chunk.embedding = embedding.tolist()
            
            logger.debug(f"Generated embeddings for {len(chunks)} chunks")
            
        except Exception as e:
            logger.error(f"Failed to generate embeddings for chunks: {e}")
            # Generate embeddings individually as fallback
            for chunk in chunks:
                try:
                    embedding = self.vector_db.generate_embedding(chunk.content)
                    chunk.embedding = embedding.tolist()
                except Exception as chunk_error:
                    logger.error(f"Failed to generate embedding for chunk {chunk.id}: {chunk_error}")
    
    def add_chunks_to_database(self, chunks: List[DocumentChunk]) -> int:
        """
        Add chunks to the vector database
        
        Args:
            chunks: List of DocumentChunk objects to add
            
        Returns:
            Number of successfully added chunks
        """
        return self.vector_db.add_chunks_batch(chunks)
    
    def update_chunk_settings(self, 
                            chunk_size: Optional[int] = None,
                            chunk_overlap: Optional[int] = None,
                            min_chunk_size: Optional[int] = None) -> None:
        """
        Update chunking settings
        
        Args:
            chunk_size: New chunk size
            chunk_overlap: New chunk overlap
            min_chunk_size: New minimum chunk size
        """
        if chunk_size is not None:
            self.chunk_size = chunk_size
        if chunk_overlap is not None:
            self.chunk_overlap = chunk_overlap
        if min_chunk_size is not None:
            self.min_chunk_size = min_chunk_size
        
        logger.info(f"Updated chunking settings: size={self.chunk_size}, overlap={self.chunk_overlap}, min_size={self.min_chunk_size}")