# Knowledge Base Ingestion Module

This module provides functionality for ingesting documents into the knowledge base, including PDF parsing, text chunking, and embedding generation.

## Components

### PDF Parser (`pdf_parser.py`)

The PDF parser extracts text, tables, and metadata from PDF files with the following features:

- **Multiple extraction methods**: Uses pdfplumber and PyPDF2 for text extraction
- **OCR fallback**: Automatically falls back to OCR (pytesseract) for image-based PDFs
- **Table extraction**: Extracts and formats tables as structured text
- **Metadata extraction**: Extracts title, author, page count, and other metadata
- **Error handling**: Gracefully handles corrupted PDFs with detailed logging

#### Requirements Validated

- **Requirement 2.1**: PDF parsing from /raw_pdfs/ folder
- **Requirement 2.6**: Error handling for corrupted PDFs with logging
- **Requirement 15.1**: Text extraction with 95% accuracy for standard Salesforce documentation
- **Requirement 15.2**: Table extraction and conversion to structured text
- **Requirement 15.6**: Metadata extraction (title, author, page count)

### Text Chunker (`chunking.py`)

The text chunker splits text into manageable chunks for embedding generation with the following features:

- **Intelligent chunking**: Targets 500-1000 token chunks with 100 token overlap
- **Natural boundaries**: Prefers splitting at sections, paragraphs, and sentences
- **Context preservation**: Maintains overlap between chunks to preserve context
- **Metadata support**: Attaches metadata to each chunk for tracking
- **Batch processing**: Efficiently chunks multiple documents

#### Requirements Validated

- **Requirement 2.2**: Chunk text into 500-1000 tokens with 100 token overlap
- **Requirement 15.3**: Chunk at natural boundaries (paragraphs, sections)
- **Requirement 15.4**: Maintain chunk sizes between 500-1000 tokens
- **Requirement 15.5**: Implement 100 token overlap to preserve context

## Usage

### PDF Parser Usage

#### Basic Usage

```python
from knowledge_base.ingestion.pdf_parser import PDFParser

# Initialize parser with OCR enabled
parser = PDFParser(use_ocr=True)

# Parse a single PDF
result = parser.parse(Path("document.pdf"))

if result.success:
    print(f"Pages: {len(result.pages)}")
    print(f"Tables: {len(result.tables)}")
    print(f"Title: {result.metadata.title}")
    print(f"Author: {result.metadata.author}")
else:
    print(f"Error: {result.error_message}")
```

#### Batch Processing

```python
# Parse multiple PDFs
pdf_files = [Path("doc1.pdf"), Path("doc2.pdf"), Path("doc3.pdf")]
results = parser.parse_batch(pdf_files)

for pdf_file, result in zip(pdf_files, results):
    if result.success:
        print(f"✓ {pdf_file.name}: {len(result.pages)} pages")
    else:
        print(f"✗ {pdf_file.name}: {result.error_message}")
```

### Text Chunker Usage

#### Basic Chunking

```python
from knowledge_base.ingestion.chunking import TextChunker

# Initialize chunker with default settings (500-1000 tokens, 100 overlap)
chunker = TextChunker()

# Chunk text
text = "Your long document text here..."
chunks = chunker.chunk(text)

print(f"Created {len(chunks)} chunks")
for i, chunk in enumerate(chunks):
    print(f"Chunk {i+1}: {chunk.token_count} tokens")
```

#### Custom Settings

```python
# Create chunker with custom settings
chunker = TextChunker(
    min_chunk_tokens=300,
    max_chunk_tokens=600,
    overlap_tokens=150
)

chunks = chunker.chunk(text)
```

#### With Metadata

```python
# Attach metadata to chunks
metadata = {
    "source_file": "salesforce_guide.pdf",
    "page_number": 1,
    "org_id": "org_123"
}

chunks = chunker.chunk(text, metadata=metadata)

for chunk in chunks:
    print(f"Source: {chunk.metadata['source_file']}")
    print(f"Page: {chunk.metadata['page_number']}")
```

#### Batch Chunking

```python
# Chunk multiple documents
documents = [doc1_text, doc2_text, doc3_text]
metadatas = [
    {"doc_id": 1, "title": "Apex Guide"},
    {"doc_id": 2, "title": "LWC Tutorial"},
    {"doc_id": 3, "title": "Flow Builder"}
]

all_chunks = chunker.chunk_batch(documents, metadatas)

for doc_chunks in all_chunks:
    print(f"Document has {len(doc_chunks)} chunks")
```

#### Get Statistics

```python
chunks = chunker.chunk(text)
stats = chunker.get_chunk_stats(chunks)

print(f"Total chunks: {stats['count']}")
print(f"Average tokens: {stats['avg_tokens']:.0f}")
print(f"Min tokens: {stats['min_tokens']}")
print(f"Max tokens: {stats['max_tokens']}")
print(f"Boundary types: {stats['boundary_types']}")
```

### Embedding Generator Usage

#### Basic Usage

```python
from knowledge_base.ingestion.embeddings import EmbeddingGenerator

# Initialize generator with default model (all-MiniLM-L6-v2)
generator = EmbeddingGenerator()

# Generate embeddings for text chunks
texts = [
    "Salesforce is a cloud-based CRM platform.",
    "Apex is a strongly-typed programming language."
]

embeddings = generator.generate(texts)

print(f"Generated {len(embeddings)} embeddings")
for embedding in embeddings:
    print(f"Dimension: {embedding.dimension}")
    print(f"Vector length: {len(embedding.vector)}")
```

#### With Caching

```python
from pathlib import Path

# Initialize with caching enabled
generator = EmbeddingGenerator(
    cache_dir=Path("./embedding_cache")
)

# First generation (cache miss)
embeddings1 = generator.generate(texts, use_cache=True)

# Second generation (cache hit - much faster)
embeddings2 = generator.generate(texts, use_cache=True)

# Get cache statistics
stats = generator.get_cache_stats()
print(f"Cache files: {stats['total_files']}")
print(f"Cache size: {stats['total_size_mb']:.2f} MB")
```

#### With Metadata

```python
texts = ["Text 1", "Text 2"]
metadatas = [
    {"source": "doc1.pdf", "page": 1, "org_id": "org_001"},
    {"source": "doc2.pdf", "page": 2, "org_id": "org_001"}
]

embeddings = generator.generate(texts, metadatas=metadatas)

for embedding in embeddings:
    print(f"Metadata: {embedding.metadata}")
```

#### Query Embedding

```python
# Generate embedding for a search query
query = "How do I create a custom object in Salesforce?"
query_vector = generator.embed_query(query)

print(f"Query embedding dimension: {len(query_vector)}")
```

#### Batch Processing

```python
# Process large number of texts efficiently
generator = EmbeddingGenerator(batch_size=32)

texts = [f"Document text {i}" for i in range(1000)]
embeddings = generator.generate(texts)

print(f"Generated {len(embeddings)} embeddings in batches of 32")
```

### Complete Pipeline Example

```python
from pathlib import Path
from knowledge_base.ingestion import PDFParser, TextChunker, EmbeddingGenerator

# Initialize components
parser = PDFParser(use_ocr=True)
chunker = TextChunker()
generator = EmbeddingGenerator(
    cache_dir=Path("./embedding_cache")
)

# Parse PDF
pdf_path = Path("salesforce_documentation.pdf")
result = parser.parse(pdf_path)

if result.success:
    # Chunk each page
    all_chunks = []
    for page_num, page_text in enumerate(result.pages, start=1):
        metadata = {
            "source_file": pdf_path.name,
            "page_number": page_num,
            "title": result.metadata.title
        }
        
        page_chunks = chunker.chunk(page_text, metadata=metadata)
        all_chunks.extend(page_chunks)
    
    print(f"Created {len(all_chunks)} chunks from {len(result.pages)} pages")
    
    # Generate embeddings
    texts = [chunk.text for chunk in all_chunks]
    metadatas = [chunk.metadata for chunk in all_chunks]
    
    embeddings = generator.generate(texts, metadatas=metadatas)
    
    print(f"Generated {len(embeddings)} embeddings")
    
    # Store in vector DB (next step)
    for embedding in embeddings:
        # Your vector DB storage logic here
        pass
```

### Ingestion Pipeline Usage

#### Basic Usage

```python
from knowledge_base.ingestion import IngestionPipeline

# Initialize pipeline with default settings
pipeline = IngestionPipeline()

# Ingest all PDFs from raw_pdfs/ directory
stats = pipeline.ingest_pdfs()

print(f"Ingested {stats.successful_files} files")
print(f"Created {stats.total_chunks} chunks")
print(f"Stored {stats.total_stored} documents")
```

#### Custom Configuration

```python
from pathlib import Path
from knowledge_base.ingestion import IngestionPipeline, IngestionConfig
from knowledge_base.vector_store.chroma_store import VectorStoreConfig

# Create custom configuration
config = IngestionConfig(
    pdf_dir=Path("custom_pdfs"),
    use_ocr=True,
    min_chunk_tokens=300,
    max_chunk_tokens=600,
    overlap_tokens=150,
    embedding_cache_dir=Path("./embedding_cache"),
    vector_store_config=VectorStoreConfig(
        persist_directory="custom_vector_store",
        collection_name="custom_knowledge"
    ),
    stop_on_error=False
)

# Initialize pipeline with custom config
pipeline = IngestionPipeline(config=config)

# Ingest PDFs
stats = pipeline.ingest_pdfs()
```

#### Single PDF Ingestion

```python
from pathlib import Path
from knowledge_base.ingestion import IngestionPipeline

pipeline = IngestionPipeline()

# Ingest single PDF with org identifier
stats = pipeline.ingest_pdf(
    pdf_path=Path("salesforce_guide.pdf"),
    org_id="org_001",
    doc_type="documentation"
)

print(f"Pages: {stats.total_pages}")
print(f"Chunks: {stats.total_chunks}")
print(f"Stored: {stats.total_stored}")
```

#### Org Metadata Ingestion

```python
from knowledge_base.ingestion import IngestionPipeline

pipeline = IngestionPipeline()

# Sample Salesforce metadata
metadata = {
    "objects": {
        "Account": {
            "label": "Account",
            "description": "Business account",
            "fields": {
                "Name": {"type": "string", "label": "Account Name"},
                "Industry": {"type": "picklist", "label": "Industry"}
            }
        }
    },
    "relationships": {
        "Account_Contacts": {
            "from_object": "Account",
            "to_object": "Contact",
            "type": "one-to-many"
        }
    }
}

# Ingest metadata
stats = pipeline.ingest_org_metadata(
    org_id="org_001",
    metadata=metadata
)

print(f"Ingested {stats.total_chunks} metadata chunks")
```

#### Batch Ingestion with Org Tags

```python
from pathlib import Path
from knowledge_base.ingestion import IngestionPipeline

pipeline = IngestionPipeline()

# Ingest all PDFs for a specific org
stats = pipeline.ingest_pdfs(
    pdf_dir=Path("raw_pdfs"),
    org_id="org_salesforce_prod",
    doc_type="documentation"
)

print(f"Ingested {stats.successful_files} files for org_salesforce_prod")
print(f"Total documents in vector store: {pipeline.vector_store.count()}")
```

#### Error Handling

```python
from knowledge_base.ingestion import IngestionPipeline, IngestionConfig

# Configure to continue on errors
config = IngestionConfig(stop_on_error=False)
pipeline = IngestionPipeline(config=config)

# Ingest PDFs (continues even if some fail)
stats = pipeline.ingest_pdfs()

print(f"Successful: {stats.successful_files}")
print(f"Failed: {stats.failed_files}")

if stats.errors:
    print(f"\nErrors encountered:")
    for error in stats.errors:
        print(f"  - {error}")
```

#### Cache Management

```python
from pathlib import Path
from knowledge_base.ingestion import IngestionPipeline, IngestionConfig

# Enable caching
config = IngestionConfig(
    embedding_cache_dir=Path("./embedding_cache")
)
pipeline = IngestionPipeline(config=config)

# Get cache stats
cache_stats = pipeline.embedding_generator.get_cache_stats()
print(f"Cached embeddings: {cache_stats['total_files']}")
print(f"Cache size: {cache_stats['total_size_mb']:.2f} MB")

# Clear cache if needed
cleared = pipeline.clear_cache()
print(f"Cleared {cleared['embedding_cache_cleared']} cached embeddings")
```

#### Pipeline Statistics

```python
from knowledge_base.ingestion import IngestionPipeline

pipeline = IngestionPipeline()

# Get pipeline stats
stats = pipeline.get_stats()

print(f"Vector Store: {stats['vector_store']['total_documents']} documents")
print(f"Cache: {stats['embedding_cache']['total_files']} cached embeddings")
print(f"Config: {stats['config']}")
```

## Data Models

### PDF Parser Models

#### PDFMetadata

```python
@dataclass
class PDFMetadata:
    title: Optional[str] = None
    author: Optional[str] = None
    page_count: int = 0
    subject: Optional[str] = None
    creator: Optional[str] = None
    producer: Optional[str] = None
```

#### PDFParseResult

```python
@dataclass
class PDFParseResult:
    pages: List[str]              # Text content per page
    metadata: PDFMetadata          # Extracted metadata
    tables: List[str]              # Formatted tables
    success: bool                  # Whether parsing succeeded
    error_message: Optional[str]   # Error message if failed
```

### Text Chunker Models

#### TextChunk

```python
@dataclass
class TextChunk:
    text: str                      # Chunk text content
    token_count: int               # Approximate token count
    start_pos: int                 # Starting position in original text
    end_pos: int                   # Ending position in original text
    boundary_type: BoundaryType    # Type of boundary where chunk was split
    metadata: Optional[dict]       # Additional metadata
```

#### BoundaryType

```python
class BoundaryType(Enum):
    SECTION = "section"      # Section headers (##, ###, etc.)
    PARAGRAPH = "paragraph"  # Double newlines
    SENTENCE = "sentence"    # Sentence endings
    NONE = "none"           # No natural boundary
```

### Embedding Generator Models

#### Embedding

```python
@dataclass
class Embedding:
    chunk_id: str                  # Unique identifier for the chunk
    vector: List[float]            # The embedding vector (normalized)
    model_name: str                # Name of the model used
    dimension: int                 # Dimensionality of the embedding
    metadata: Optional[Dict]       # Additional metadata
```

### Ingestion Pipeline Models

#### IngestionConfig

```python
@dataclass
class IngestionConfig:
    pdf_dir: Path                           # Directory containing PDF files
    use_ocr: bool                           # Whether to use OCR
    min_chunk_tokens: int                   # Minimum tokens per chunk
    max_chunk_tokens: int                   # Maximum tokens per chunk
    overlap_tokens: int                     # Token overlap between chunks
    embedding_model: str                    # Sentence transformer model name
    embedding_batch_size: int               # Batch size for embeddings
    embedding_cache_dir: Optional[Path]     # Directory for embedding cache
    vector_store_config: Optional[VectorStoreConfig]  # Vector store config
    stop_on_error: bool                     # Whether to stop on first error
```

#### IngestionStats

```python
@dataclass
class IngestionStats:
    total_files: int                # Total number of files processed
    successful_files: int           # Number of successfully processed files
    failed_files: int               # Number of failed files
    total_pages: int                # Total pages processed
    total_chunks: int               # Total chunks created
    total_embeddings: int           # Total embeddings generated
    total_stored: int               # Total documents stored in vector DB
    errors: List[str]               # List of error messages
    start_time: Optional[datetime]  # When ingestion started
    end_time: Optional[datetime]    # When ingestion completed
    duration_seconds: float         # Total duration in seconds
```

## Dependencies

- `PyPDF2`: PDF text extraction
- `pdfplumber`: Advanced PDF parsing with table support
- `pytesseract` (optional): OCR for image-based PDFs
- `PyMuPDF` (optional): PDF rendering for OCR
- `Pillow`: Image processing
- `sentence-transformers`: Embedding generation
- `numpy`: Numerical operations

## Installation

```bash
pip install PyPDF2 pdfplumber Pillow sentence-transformers numpy

# Optional: For OCR support
pip install pytesseract PyMuPDF
```

## Testing

Run the test suite:

```bash
# Test PDF parser
pytest multi_agent_salesforce/knowledge_base/ingestion/test_pdf_parser.py -v

# Test text chunker
pytest multi_agent_salesforce/knowledge_base/ingestion/test_chunking.py -v

# Test embedding generator
pytest multi_agent_salesforce/knowledge_base/ingestion/test_embeddings.py -v

# Test all ingestion components
pytest multi_agent_salesforce/knowledge_base/ingestion/ -v
```

The test suites include:
- PDF parsing with various formats
- Metadata and table extraction
- Text chunking with different sizes
- Natural boundary detection
- Overlap implementation
- Context preservation
- Embedding generation with batch processing
- Embedding normalization
- Caching functionality
- Error handling
- Batch processing

## Error Handling

### PDF Parser

The parser handles various error conditions gracefully:

1. **File not found**: Returns error with descriptive message
2. **Corrupted PDF**: Logs error and returns failure result
3. **Empty content**: Attempts multiple extraction methods before failing
4. **OCR unavailable**: Warns user and continues without OCR

### Text Chunker

The chunker handles edge cases:

1. **Empty text**: Returns empty list
2. **Very short text**: Creates single chunk
3. **No natural boundaries**: Splits at max chunk size
4. **Infinite loop prevention**: Safety checks ensure progress

### Embedding Generator

The generator handles various error conditions gracefully:

1. **Model loading failure**: Raises exception with descriptive message
2. **Empty input**: Returns empty list
3. **Batch generation failure**: Skips failed batch and continues
4. **Cache errors**: Logs warning and continues without caching
5. **Input length mismatch**: Raises ValueError with clear message

All errors are logged with appropriate severity levels for debugging.

## Performance Considerations

### PDF Parser

- **Extraction method priority**: pdfplumber → PyPDF2 → OCR (slowest)
- **OCR overhead**: OCR is significantly slower; only used as last resort
- **Batch processing**: Process multiple PDFs efficiently with `parse_batch()`
- **Memory usage**: Large PDFs are processed page-by-page to manage memory

### Text Chunker

- **Token estimation**: Uses ~4 chars/token heuristic for fast estimation
- **Boundary detection**: Regex-based for efficient pattern matching
- **Overlap calculation**: Optimized to avoid redundant processing
- **Batch processing**: Efficiently chunks multiple documents

### Embedding Generator

- **Batch processing**: Processes 32 chunks per batch for optimal throughput
- **Caching**: Avoids regenerating embeddings for unchanged content
- **Normalization**: Built-in normalization during encoding (no extra pass)
- **Model loading**: Model loaded once and reused for all generations

### Embedding Generator (`embeddings.py`)

The embedding generator creates vector embeddings from text chunks using sentence transformers with the following features:

- **Sentence transformer model**: Uses all-MiniLM-L6-v2 (384 dimensions)
- **Batch processing**: Processes chunks in batches of 32 for efficiency
- **Normalization**: Normalizes embeddings to unit length for cosine similarity
- **Caching**: Caches embeddings to avoid regeneration
- **Error handling**: Gracefully handles failures and continues processing

#### Requirements Validated

- **Requirement 2.3**: Generate embeddings for text chunks
- **Requirement 16.1**: Use sentence transformer model with 384 dimensions
- **Requirement 16.2**: Generate embeddings within 100ms per chunk on average
- **Requirement 16.3**: Normalize embeddings to unit length
- **Requirement 16.4**: Batch embedding generation for efficiency
- **Requirement 16.5**: Cache embeddings to avoid regeneration
- **Requirement 16.6**: Handle errors gracefully without stopping pipeline

### Ingestion Pipeline Orchestrator (`ingest_pipeline.py`)

The ingestion pipeline orchestrator coordinates the complete ingestion workflow with the following features:

- **End-to-end orchestration**: Coordinates PDF parsing, chunking, embedding, and storage
- **Batch processing**: Efficiently processes multiple PDFs from a directory
- **Org-specific tagging**: Tags documents with organization identifiers
- **Metadata ingestion**: Converts Salesforce metadata to searchable text chunks
- **Error handling**: Gracefully handles errors without stopping the pipeline
- **Statistics tracking**: Provides detailed statistics about ingestion operations
- **Cache management**: Manages embedding cache for efficiency

#### Requirements Validated

- **Requirement 2.1**: Detect and parse PDFs from /raw_pdfs/ folder
- **Requirement 2.2**: Chunk text into 500-1000 tokens with 100 token overlap
- **Requirement 2.3**: Generate embeddings for text chunks
- **Requirement 2.4**: Store embeddings in Vector DB with metadata
- **Requirement 2.5**: Ingest Salesforce org metadata
- **Requirement 2.6**: Handle errors gracefully and log failed files
- **Requirement 2.7**: Create index entries in Vector DB

## Future Enhancements

The following features are planned for future releases:

1. **RAG retrieval** (Task 4.1): Implement RAG Engine for similarity search
2. **Session and memory management** (Phase 5): Implement session and conversation memory

## Example Scripts

- `example_usage.py`: PDF parser examples
- `example_chunking.py`: Text chunker examples
- `example_embeddings.py`: Embedding generator examples
- `example_pipeline.py`: Complete ingestion pipeline examples

Run examples:

```bash
python multi_agent_salesforce/knowledge_base/ingestion/example_usage.py
python multi_agent_salesforce/knowledge_base/ingestion/example_chunking.py
python multi_agent_salesforce/knowledge_base/ingestion/example_embeddings.py
python multi_agent_salesforce/knowledge_base/ingestion/example_pipeline.py
```
