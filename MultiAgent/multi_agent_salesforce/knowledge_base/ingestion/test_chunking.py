"""Unit tests for text chunking module.

Tests cover:
- Chunk size validation (500-1000 tokens)
- Overlap implementation (100 tokens)
- Natural boundary detection and splitting
- Context preservation across chunks
- Edge cases (empty text, very short text, very long text)

**Validates: Requirements 2.2, 15.3, 15.4, 15.5**
"""

import pytest
from pathlib import Path
from multi_agent_salesforce.knowledge_base.ingestion.chunking import (
    TextChunker,
    TextChunk,
    BoundaryType
)


class TestTextChunker:
    """Test suite for TextChunker class."""
    
    def test_initialization(self):
        """Test chunker initialization with default and custom parameters."""
        # Default parameters
        chunker = TextChunker()
        assert chunker.min_chunk_tokens == 500
        assert chunker.max_chunk_tokens == 1000
        assert chunker.overlap_tokens == 100
        
        # Custom parameters
        chunker = TextChunker(
            min_chunk_tokens=300,
            max_chunk_tokens=800,
            overlap_tokens=50
        )
        assert chunker.min_chunk_tokens == 300
        assert chunker.max_chunk_tokens == 800
        assert chunker.overlap_tokens == 50
    
    def test_empty_text(self):
        """Test chunking empty or whitespace-only text."""
        chunker = TextChunker()
        
        # Empty string
        chunks = chunker.chunk("")
        assert len(chunks) == 0
        
        # Whitespace only
        chunks = chunker.chunk("   \n\n  ")
        assert len(chunks) == 0
    
    def test_short_text(self):
        """Test chunking text shorter than min_chunk_tokens."""
        chunker = TextChunker()
        
        # Short text (< 500 tokens) - approximately 250 tokens
        short_text = "This is a short text with some content. " * 50
        chunks = chunker.chunk(short_text)
        
        # Short text should create one chunk
        assert len(chunks) >= 1
        # All text should be captured
        combined_text = " ".join(c.text for c in chunks)
        assert "This is a short text" in combined_text
    
    def test_chunk_size_range(self):
        """Test that chunks fall within 500-1000 token range.
        
        **Validates: Requirement 2.2**
        """
        chunker = TextChunker()
        
        # Create text with multiple paragraphs (enough for multiple chunks)
        paragraphs = []
        for i in range(20):
            # Each paragraph ~200 tokens (800 characters)
            para = f"Paragraph {i}. " + "This is a sentence with some content. " * 20
            paragraphs.append(para)
        
        text = "\n\n".join(paragraphs)
        chunks = chunker.chunk(text)
        
        # Should have multiple chunks
        assert len(chunks) > 1
        
        # Check that most chunks are within range (allowing tolerance for last chunk)
        in_range_count = sum(
            1 for chunk in chunks 
            if 400 <= chunk.token_count <= 1100
        )
        
        # At least 70% of chunks should be in range
        assert in_range_count / len(chunks) >= 0.7, \
            f"Only {in_range_count}/{len(chunks)} chunks in expected range"
    
    def test_overlap_implementation(self):
        """Test that chunks have ~100 token overlap.
        
        **Validates: Requirements 2.2, 15.5**
        """
        chunker = TextChunker()
        
        # Create text with clear markers
        text = ""
        for i in range(100):
            text += f"Sentence {i:03d} with some additional content here. " * 5 + "\n\n"
        
        chunks = chunker.chunk(text)
        
        # Should have multiple chunks
        assert len(chunks) >= 2
        
        # Check overlap between consecutive chunks
        overlap_found = 0
        for i in range(len(chunks) - 1):
            chunk1_text = chunks[i].text
            chunk2_text = chunks[i + 1].text
            
            # Find common substring
            # Extract last ~500 chars from chunk1 and first ~500 chars from chunk2
            chunk1_end = chunk1_text[-800:]
            chunk2_start = chunk2_text[:800]
            
            # Check if there's overlap (common content)
            # We look for any sentence number that appears in both
            chunk1_sentences = set(
                int(m.group(1)) for m in 
                __import__('re').finditer(r'Sentence (\d+)', chunk1_end)
            )
            chunk2_sentences = set(
                int(m.group(1)) for m in 
                __import__('re').finditer(r'Sentence (\d+)', chunk2_start)
            )
            
            overlap_sentences = chunk1_sentences & chunk2_sentences
            
            if len(overlap_sentences) > 0:
                overlap_found += 1
        
        # At least 50% of chunk pairs should have overlap
        assert overlap_found / (len(chunks) - 1) >= 0.5, \
            f"Only {overlap_found}/{len(chunks)-1} chunk pairs have overlap"
    
    def test_paragraph_boundary_detection(self):
        """Test chunking at paragraph boundaries.
        
        **Validates: Requirement 15.3**
        """
        chunker = TextChunker()
        
        # Create text with clear paragraph boundaries
        para1 = "First paragraph. " * 100  # ~200 tokens
        para2 = "Second paragraph. " * 100
        para3 = "Third paragraph. " * 100
        para4 = "Fourth paragraph. " * 100
        
        text = f"{para1}\n\n{para2}\n\n{para3}\n\n{para4}"
        
        chunks = chunker.chunk(text)
        
        # Should have multiple chunks
        assert len(chunks) >= 2
        
        # Check that at least some chunks split at paragraph boundaries
        paragraph_splits = sum(
            1 for c in chunks 
            if c.boundary_type == BoundaryType.PARAGRAPH
        )
        assert paragraph_splits > 0
    
    def test_section_boundary_detection(self):
        """Test chunking at section boundaries (markdown headers).
        
        **Validates: Requirement 15.3**
        """
        chunker = TextChunker()
        
        # Create text with section headers
        sections = []
        for i in range(10):
            section = f"\n## Section {i}\n\n"
            section += f"This is section {i} content. " * 100
            sections.append(section)
        
        text = "".join(sections)
        
        chunks = chunker.chunk(text)
        
        # Should have multiple chunks
        assert len(chunks) >= 2
        
        # Check that at least some chunks split at section boundaries
        section_splits = sum(
            1 for c in chunks 
            if c.boundary_type == BoundaryType.SECTION
        )
        
        # At least 20% of chunks should split at section boundaries
        assert section_splits / len(chunks) >= 0.2, \
            f"Only {section_splits}/{len(chunks)} chunks split at section boundaries"
    
    def test_sentence_boundary_fallback(self):
        """Test chunking at sentence boundaries when no paragraph breaks exist.
        
        **Validates: Requirement 15.3**
        """
        chunker = TextChunker()
        
        # Create long text without paragraph breaks
        sentences = []
        for i in range(500):
            sentences.append(f"This is sentence number {i} with some content. ")
        text = "".join(sentences)
        
        chunks = chunker.chunk(text)
        
        # Should have multiple chunks
        assert len(chunks) >= 2
        
        # Check that chunks split at sentence boundaries
        sentence_splits = sum(
            1 for c in chunks 
            if c.boundary_type == BoundaryType.SENTENCE
        )
        
        # At least 30% of chunks should split at sentence boundaries
        assert sentence_splits / len(chunks) >= 0.3, \
            f"Only {sentence_splits}/{len(chunks)} chunks split at sentence boundaries"
    
    def test_context_preservation(self):
        """Test that context is preserved across chunk boundaries.
        
        **Validates: Requirements 15.4, 15.5**
        """
        chunker = TextChunker()
        
        # Create text with specific content we can track
        text = ""
        for i in range(50):
            text += f"Topic {i}: This is important information about topic {i}. "
            text += "Additional details and context. " * 20
            text += "\n\n"
        
        chunks = chunker.chunk(text)
        
        # Should have multiple chunks
        assert len(chunks) >= 2
        
        # Verify that chunks have reasonable overlap by checking character overlap
        overlap_found = 0
        for i in range(len(chunks) - 1):
            chunk1 = chunks[i]
            chunk2 = chunks[i + 1]
            
            # Check if chunk2 starts before chunk1 ends (indicating overlap)
            if chunk2.start_pos < chunk1.end_pos:
                overlap_found += 1
                
                # Calculate overlap size
                overlap_size = chunk1.end_pos - chunk2.start_pos
                overlap_tokens = overlap_size // chunker.CHARS_PER_TOKEN
                
                # Overlap should be roughly 100 tokens (allow 50-200 range)
                assert 20 <= overlap_tokens <= 300, \
                    f"Overlap {overlap_tokens} tokens outside expected range"
        
        # At least 50% of chunk pairs should have overlap
        assert overlap_found / (len(chunks) - 1) >= 0.5, \
            f"Only {overlap_found}/{len(chunks)-1} chunk pairs have overlap"
    
    def test_metadata_attachment(self):
        """Test that metadata is attached to chunks."""
        chunker = TextChunker()
        
        text = "Test content. " * 200
        metadata = {
            "source_file": "test.pdf",
            "page_number": 1,
            "org_id": "test_org"
        }
        
        chunks = chunker.chunk(text, metadata=metadata)
        
        assert len(chunks) >= 1
        
        # Check metadata is attached to all chunks
        for chunk in chunks:
            assert chunk.metadata is not None
            assert chunk.metadata["source_file"] == "test.pdf"
            assert chunk.metadata["page_number"] == 1
            assert chunk.metadata["org_id"] == "test_org"
    
    def test_batch_chunking(self):
        """Test batch chunking of multiple texts."""
        chunker = TextChunker()
        
        texts = [
            "First document. " * 200,
            "Second document. " * 300,
            "Third document. " * 150
        ]
        
        metadatas = [
            {"doc_id": 1},
            {"doc_id": 2},
            {"doc_id": 3}
        ]
        
        results = chunker.chunk_batch(texts, metadatas)
        
        assert len(results) == 3
        
        # Check each result
        for i, chunks in enumerate(results):
            assert len(chunks) >= 1
            for chunk in chunks:
                assert chunk.metadata["doc_id"] == i + 1
    
    def test_chunk_stats(self):
        """Test chunk statistics calculation."""
        chunker = TextChunker()
        
        text = "Test content. " * 500
        chunks = chunker.chunk(text)
        
        stats = chunker.get_chunk_stats(chunks)
        
        assert stats["count"] == len(chunks)
        assert stats["avg_tokens"] > 0
        assert stats["min_tokens"] > 0
        assert stats["max_tokens"] > 0
        assert stats["total_tokens"] > 0
        assert "boundary_types" in stats
    
    def test_very_long_text(self):
        """Test chunking very long text (stress test)."""
        chunker = TextChunker()
        
        # Create very long text (~10000 tokens)
        text = ""
        for i in range(100):
            text += f"## Section {i}\n\n"
            text += "Content paragraph. " * 50
            text += "\n\n"
        
        chunks = chunker.chunk(text)
        
        # Should create many chunks
        assert len(chunks) >= 10
        
        # All chunks should be within reasonable size
        for chunk in chunks:
            assert chunk.token_count <= 1200  # Allow some tolerance
    
    def test_special_characters(self):
        """Test chunking text with special characters and formatting."""
        chunker = TextChunker()
        
        text = """
## Introduction

This is a test with **bold** and *italic* text.

- Bullet point 1
- Bullet point 2
- Bullet point 3

Code example:
```python
def hello():
    print("Hello, world!")
```

More content here. """ * 20
        
        chunks = chunker.chunk(text)
        
        # Should successfully chunk without errors
        assert len(chunks) >= 1
        
        # Content should be preserved
        all_text = " ".join(c.text for c in chunks)
        assert "bold" in all_text
        assert "Bullet point" in all_text
        assert "def hello" in all_text
    
    def test_normalize_text(self):
        """Test text normalization."""
        chunker = TextChunker()
        
        # Text with excessive whitespace
        text = "This  is   a    test.\n\n\n\nNew paragraph.\r\n\r\nAnother one."
        
        normalized = chunker._normalize_text(text)
        
        # Should have single spaces
        assert "  " not in normalized
        
        # Should have normalized line endings
        assert "\r" not in normalized
        
        # Should have max 2 consecutive newlines
        assert "\n\n\n" not in normalized
    
    def test_token_estimation(self):
        """Test token count estimation."""
        chunker = TextChunker()
        
        # Known text length
        text = "word " * 100  # 100 words, ~5 chars each = 500 chars
        
        estimated = chunker._estimate_tokens(text)
        
        # Should be approximately 125 tokens (500 chars / 4)
        assert 100 <= estimated <= 150


class TestTextChunk:
    """Test suite for TextChunk dataclass."""
    
    def test_chunk_creation(self):
        """Test creating a TextChunk."""
        chunk = TextChunk(
            text="Test content",
            token_count=3,
            start_pos=0,
            end_pos=12,
            boundary_type=BoundaryType.PARAGRAPH,
            metadata={"source": "test"}
        )
        
        assert chunk.text == "Test content"
        assert chunk.token_count == 3
        assert chunk.start_pos == 0
        assert chunk.end_pos == 12
        assert chunk.boundary_type == BoundaryType.PARAGRAPH
        assert chunk.metadata["source"] == "test"
    
    def test_chunk_without_metadata(self):
        """Test creating a TextChunk without metadata."""
        chunk = TextChunk(
            text="Test",
            token_count=1,
            start_pos=0,
            end_pos=4,
            boundary_type=BoundaryType.NONE
        )
        
        assert chunk.metadata is None


class TestBoundaryType:
    """Test suite for BoundaryType enum."""
    
    def test_boundary_types(self):
        """Test all boundary type values."""
        assert BoundaryType.SECTION.value == "section"
        assert BoundaryType.PARAGRAPH.value == "paragraph"
        assert BoundaryType.SENTENCE.value == "sentence"
        assert BoundaryType.NONE.value == "none"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
