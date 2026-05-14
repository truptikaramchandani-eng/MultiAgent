"""Text chunking module for knowledge base ingestion.

This module provides intelligent text chunking functionality that splits text
into manageable chunks for embedding generation while preserving context and
respecting natural boundaries.

**Validates: Requirements 2.2, 15.3, 15.4, 15.5**
"""

import logging
import re
from dataclasses import dataclass
from typing import List, Optional
from enum import Enum


logger = logging.getLogger(__name__)


class BoundaryType(Enum):
    """Types of natural text boundaries for chunking."""
    SECTION = "section"  # Section headers (##, ###, etc.)
    PARAGRAPH = "paragraph"  # Double newlines
    SENTENCE = "sentence"  # Sentence endings
    NONE = "none"  # No natural boundary


@dataclass
class TextChunk:
    """A chunk of text with metadata.
    
    Attributes:
        text: The chunk text content
        token_count: Approximate token count
        start_pos: Starting character position in original text
        end_pos: Ending character position in original text
        boundary_type: Type of boundary where chunk was split
        metadata: Additional metadata (source, page, etc.)
    """
    text: str
    token_count: int
    start_pos: int
    end_pos: int
    boundary_type: BoundaryType
    metadata: Optional[dict] = None


class TextChunker:
    """Intelligent text chunker that splits text at natural boundaries.
    
    This chunker implements a strategy that:
    - Targets chunk sizes between 500-1000 tokens
    - Implements 100 token overlap between consecutive chunks
    - Prefers splitting at natural boundaries (sections, paragraphs, sentences)
    - Preserves context across chunk boundaries
    
    **Validates: Requirements 2.2, 15.3, 15.4, 15.5**
    """
    
    # Token estimation: ~4 characters per token (rough approximation)
    CHARS_PER_TOKEN = 4
    
    def __init__(
        self,
        min_chunk_tokens: int = 500,
        max_chunk_tokens: int = 1000,
        overlap_tokens: int = 100
    ):
        """Initialize the text chunker.
        
        Args:
            min_chunk_tokens: Minimum tokens per chunk (default: 500)
            max_chunk_tokens: Maximum tokens per chunk (default: 1000)
            overlap_tokens: Token overlap between chunks (default: 100)
        """
        self.min_chunk_tokens = min_chunk_tokens
        self.max_chunk_tokens = max_chunk_tokens
        self.overlap_tokens = overlap_tokens
        
        # Convert to character counts for processing
        self.min_chunk_chars = min_chunk_tokens * self.CHARS_PER_TOKEN
        self.max_chunk_chars = max_chunk_tokens * self.CHARS_PER_TOKEN
        self.overlap_chars = overlap_tokens * self.CHARS_PER_TOKEN
        
        logger.debug(
            f"TextChunker initialized: {min_chunk_tokens}-{max_chunk_tokens} tokens, "
            f"{overlap_tokens} token overlap"
        )
    
    def chunk(self, text: str, metadata: Optional[dict] = None) -> List[TextChunk]:
        """Chunk text into segments at natural boundaries.
        
        **Validates: Requirements 2.2, 15.3, 15.4, 15.5**
        
        Args:
            text: Text to chunk
            metadata: Optional metadata to attach to all chunks
            
        Returns:
            List of TextChunk objects
        """
        if not text or not text.strip():
            logger.warning("Empty text provided for chunking")
            return []
        
        # Normalize whitespace
        text = self._normalize_text(text)
        
        # Find all natural boundaries
        boundaries = self._find_boundaries(text)
        
        # Create chunks using boundaries
        chunks = self._create_chunks(text, boundaries, metadata)
        
        logger.info(
            f"Chunked text into {len(chunks)} chunks "
            f"(avg {sum(c.token_count for c in chunks) / len(chunks):.0f} tokens/chunk)"
        )
        
        return chunks
    
    def chunk_batch(
        self,
        texts: List[str],
        metadatas: Optional[List[dict]] = None
    ) -> List[List[TextChunk]]:
        """Chunk multiple texts in batch.
        
        Args:
            texts: List of texts to chunk
            metadatas: Optional list of metadata dicts (one per text)
            
        Returns:
            List of chunk lists (one list per input text)
        """
        if metadatas is None:
            metadatas = [None] * len(texts)
        
        results = []
        for text, metadata in zip(texts, metadatas):
            chunks = self.chunk(text, metadata)
            results.append(chunks)
        
        return results
    
    def _normalize_text(self, text: str) -> str:
        """Normalize text whitespace and formatting.
        
        Args:
            text: Input text
            
        Returns:
            Normalized text
        """
        # Replace multiple spaces with single space
        text = re.sub(r' +', ' ', text)
        
        # Normalize line endings
        text = text.replace('\r\n', '\n').replace('\r', '\n')
        
        # Remove excessive blank lines (more than 2 consecutive)
        text = re.sub(r'\n{3,}', '\n\n', text)
        
        return text.strip()
    
    def _find_boundaries(self, text: str) -> List[tuple[int, BoundaryType]]:
        """Find all natural text boundaries in the text.
        
        **Validates: Requirement 15.3**
        
        Args:
            text: Text to analyze
            
        Returns:
            List of (position, boundary_type) tuples, sorted by position
        """
        boundaries = []
        
        # Find section headers (markdown-style)
        # Matches: ## Header, ### Header, etc.
        for match in re.finditer(r'\n#{1,6}\s+.+?\n', text):
            boundaries.append((match.start(), BoundaryType.SECTION))
        
        # Find paragraph boundaries (double newlines)
        for match in re.finditer(r'\n\n+', text):
            boundaries.append((match.start(), BoundaryType.PARAGRAPH))
        
        # Find sentence boundaries
        # Matches: . ! ? followed by space and capital letter or newline
        for match in re.finditer(r'[.!?][\s\n]+(?=[A-Z]|\n|$)', text):
            # Only add if not already covered by paragraph boundary
            pos = match.end()
            if not any(abs(b[0] - pos) < 3 for b in boundaries):
                boundaries.append((pos, BoundaryType.SENTENCE))
        
        # Sort by position
        boundaries.sort(key=lambda x: x[0])
        
        logger.debug(f"Found {len(boundaries)} natural boundaries in text")
        
        return boundaries
    
    def _create_chunks(
        self,
        text: str,
        boundaries: List[tuple[int, BoundaryType]],
        metadata: Optional[dict]
    ) -> List[TextChunk]:
        """Create chunks from text using identified boundaries.
        
        **Validates: Requirements 15.4, 15.5**
        
        Args:
            text: Full text to chunk
            boundaries: List of (position, boundary_type) tuples
            metadata: Metadata to attach to chunks
            
        Returns:
            List of TextChunk objects
        """
        chunks = []
        text_len = len(text)
        current_pos = 0
        last_pos = -1  # Track last position to prevent infinite loops
        
        while current_pos < text_len:
            # Safety check to prevent infinite loops
            if current_pos == last_pos:
                logger.warning(f"Infinite loop detected at position {current_pos}, breaking")
                break
            last_pos = current_pos
            
            # Determine chunk end position
            chunk_end = self._find_chunk_end(
                text, current_pos, boundaries, text_len
            )
            
            # Extract chunk text
            chunk_text = text[current_pos:chunk_end].strip()
            
            if chunk_text:
                # Estimate token count
                token_count = self._estimate_tokens(chunk_text)
                
                # Determine boundary type
                boundary_type = self._get_boundary_type_at_position(
                    chunk_end, boundaries
                )
                
                # Create chunk
                chunk = TextChunk(
                    text=chunk_text,
                    token_count=token_count,
                    start_pos=current_pos,
                    end_pos=chunk_end,
                    boundary_type=boundary_type,
                    metadata=metadata.copy() if metadata else None
                )
                chunks.append(chunk)
                
                logger.debug(
                    f"Created chunk {len(chunks)}: {token_count} tokens, "
                    f"boundary={boundary_type.value}"
                )
            
            # Move to next chunk with overlap
            next_pos = self._calculate_next_position(
                current_pos, chunk_end, text
            )
            
            # Ensure we're making progress
            if next_pos <= current_pos:
                next_pos = chunk_end
            
            current_pos = next_pos
        
        return chunks
    
    def _find_chunk_end(
        self,
        text: str,
        start_pos: int,
        boundaries: List[tuple[int, BoundaryType]],
        text_len: int
    ) -> int:
        """Find the optimal end position for a chunk.
        
        **Validates: Requirement 15.3**
        
        Strategy:
        1. Try to find a boundary within [min_chunk, max_chunk] range
        2. Prefer section > paragraph > sentence boundaries
        3. If no boundary in range, split at max_chunk
        
        Args:
            text: Full text
            start_pos: Starting position for this chunk
            boundaries: List of boundary positions
            text_len: Total text length
            
        Returns:
            End position for the chunk
        """
        # Calculate target range
        min_end = min(start_pos + self.min_chunk_chars, text_len)
        max_end = min(start_pos + self.max_chunk_chars, text_len)
        
        # If we're near the end, just take the rest
        if max_end >= text_len:
            return text_len
        
        # Find boundaries in the target range
        candidates = [
            (pos, btype) for pos, btype in boundaries
            if min_end <= pos <= max_end
        ]
        
        if not candidates:
            # No natural boundary found, split at max_chunk
            logger.debug(f"No natural boundary found, splitting at max_chunk")
            return max_end
        
        # Prioritize boundary types: section > paragraph > sentence
        priority = {
            BoundaryType.SECTION: 3,
            BoundaryType.PARAGRAPH: 2,
            BoundaryType.SENTENCE: 1,
            BoundaryType.NONE: 0
        }
        
        # Sort by priority (descending) then by position (prefer later splits)
        candidates.sort(key=lambda x: (priority[x[1]], x[0]), reverse=True)
        
        # Return the best boundary position
        best_pos, best_type = candidates[0]
        logger.debug(f"Splitting at {best_type.value} boundary")
        
        return best_pos
    
    def _calculate_next_position(
        self,
        current_pos: int,
        chunk_end: int,
        text: str
    ) -> int:
        """Calculate the starting position for the next chunk with overlap.
        
        **Validates: Requirements 2.2, 15.5**
        
        Args:
            current_pos: Current chunk start position
            chunk_end: Current chunk end position
            text: Full text
            
        Returns:
            Starting position for next chunk
        """
        # If chunk is smaller than min size, don't overlap (just continue)
        chunk_size = chunk_end - current_pos
        if chunk_size < self.min_chunk_chars:
            return chunk_end
        
        # Calculate overlap start position
        overlap_start = max(current_pos, chunk_end - self.overlap_chars)
        
        # Ensure we're making progress
        if overlap_start <= current_pos:
            return chunk_end
        
        # Try to start at a word boundary within the overlap region
        # Look for space after overlap_start
        search_start = overlap_start
        search_end = min(chunk_end, len(text))
        
        # Find the first space after overlap_start
        space_match = re.search(r'\s', text[search_start:search_end])
        if space_match:
            next_pos = search_start + space_match.start() + 1
        else:
            # No space found, just use the overlap position
            next_pos = overlap_start
        
        # Ensure we're making progress
        if next_pos <= current_pos:
            next_pos = chunk_end
        
        return next_pos
    
    def _get_boundary_type_at_position(
        self,
        position: int,
        boundaries: List[tuple[int, BoundaryType]]
    ) -> BoundaryType:
        """Get the boundary type at or near a position.
        
        Args:
            position: Position to check
            boundaries: List of boundaries
            
        Returns:
            BoundaryType at the position
        """
        # Look for boundary within 10 characters of position
        for pos, btype in boundaries:
            if abs(pos - position) <= 10:
                return btype
        
        return BoundaryType.NONE
    
    def _estimate_tokens(self, text: str) -> int:
        """Estimate token count for text.
        
        Uses a simple heuristic: ~4 characters per token.
        This is a rough approximation but sufficient for chunking purposes.
        
        Args:
            text: Text to estimate
            
        Returns:
            Estimated token count
        """
        return len(text) // self.CHARS_PER_TOKEN
    
    def get_chunk_stats(self, chunks: List[TextChunk]) -> dict:
        """Get statistics about a list of chunks.
        
        Args:
            chunks: List of chunks to analyze
            
        Returns:
            Dictionary with statistics
        """
        if not chunks:
            return {
                "count": 0,
                "avg_tokens": 0,
                "min_tokens": 0,
                "max_tokens": 0,
                "total_tokens": 0
            }
        
        token_counts = [c.token_count for c in chunks]
        
        return {
            "count": len(chunks),
            "avg_tokens": sum(token_counts) / len(token_counts),
            "min_tokens": min(token_counts),
            "max_tokens": max(token_counts),
            "total_tokens": sum(token_counts),
            "boundary_types": {
                btype.value: sum(1 for c in chunks if c.boundary_type == btype)
                for btype in BoundaryType
            }
        }
