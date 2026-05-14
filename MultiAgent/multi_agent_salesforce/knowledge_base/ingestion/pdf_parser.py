"""PDF parsing module for knowledge base ingestion.

This module provides functionality to parse PDF files, extract text content,
handle OCR for image-based PDFs, extract tables, and extract metadata.

**Validates: Requirements 2.1, 2.6, 15.1, 15.2, 15.6**
"""

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, List
import PyPDF2
import pdfplumber
from PIL import Image
import io

# Optional OCR support
try:
    import pytesseract
    OCR_AVAILABLE = True
except ImportError:
    OCR_AVAILABLE = False
    logging.warning("pytesseract not available. OCR fallback will be disabled.")


logger = logging.getLogger(__name__)


@dataclass
class PDFMetadata:
    """Metadata extracted from a PDF file.
    
    Attributes:
        title: Document title
        author: Document author
        page_count: Number of pages in the document
        subject: Document subject
        creator: PDF creator application
        producer: PDF producer application
    """
    title: Optional[str] = None
    author: Optional[str] = None
    page_count: int = 0
    subject: Optional[str] = None
    creator: Optional[str] = None
    producer: Optional[str] = None


@dataclass
class PDFParseResult:
    """Result of PDF parsing operation.
    
    Attributes:
        pages: List of text content per page
        metadata: Extracted PDF metadata
        tables: List of extracted tables (as structured text)
        success: Whether parsing was successful
        error_message: Error message if parsing failed
    """
    pages: List[str]
    metadata: PDFMetadata
    tables: List[str]
    success: bool
    error_message: Optional[str] = None


class PDFParser:
    """Parser for extracting text, tables, and metadata from PDF files.
    
    This parser uses PyPDF2 and pdfplumber for text extraction, with OCR
    fallback using pytesseract for image-based PDFs. It also extracts tables
    and converts them to structured text format.
    """
    
    def __init__(self, use_ocr: bool = True):
        """Initialize the PDF parser.
        
        Args:
            use_ocr: Whether to use OCR fallback for image-based PDFs
        """
        self.use_ocr = use_ocr and OCR_AVAILABLE
        if use_ocr and not OCR_AVAILABLE:
            logger.warning("OCR requested but pytesseract not available")
    
    def parse(self, pdf_path: Path) -> PDFParseResult:
        """Parse a PDF file and extract text, tables, and metadata.
        
        **Validates: Requirements 2.1, 15.1, 15.2**
        
        Args:
            pdf_path: Path to the PDF file
            
        Returns:
            PDFParseResult containing extracted content and metadata
        """
        if not pdf_path.exists():
            logger.error(f"PDF file not found: {pdf_path}")
            return PDFParseResult(
                pages=[],
                metadata=PDFMetadata(),
                tables=[],
                success=False,
                error_message=f"File not found: {pdf_path}"
            )
        
        try:
            # Extract metadata first
            metadata = self._extract_metadata(pdf_path)
            
            # Try pdfplumber first (better for tables and complex layouts)
            pages, tables = self._extract_with_pdfplumber(pdf_path)
            
            # If pdfplumber fails or returns empty content, try PyPDF2
            if not pages or all(not page.strip() for page in pages):
                logger.info(f"pdfplumber extraction empty, trying PyPDF2 for {pdf_path}")
                pages = self._extract_with_pypdf2(pdf_path)
            
            # If still no content and OCR is enabled, try OCR
            if (not pages or all(not page.strip() for page in pages)) and self.use_ocr:
                logger.info(f"Text extraction failed, attempting OCR for {pdf_path}")
                pages = self._extract_with_ocr(pdf_path)
            
            # Check if we got any content
            if not pages or all(not page.strip() for page in pages):
                logger.warning(f"No text content extracted from {pdf_path}")
                return PDFParseResult(
                    pages=[],
                    metadata=metadata,
                    tables=tables,
                    success=False,
                    error_message="No text content could be extracted from PDF"
                )
            
            logger.info(f"Successfully parsed {pdf_path}: {len(pages)} pages, {len(tables)} tables")
            return PDFParseResult(
                pages=pages,
                metadata=metadata,
                tables=tables,
                success=True
            )
            
        except Exception as e:
            logger.error(f"Error parsing PDF {pdf_path}: {str(e)}", exc_info=True)
            return PDFParseResult(
                pages=[],
                metadata=PDFMetadata(),
                tables=[],
                success=False,
                error_message=f"Error parsing PDF: {str(e)}"
            )
    
    def _extract_metadata(self, pdf_path: Path) -> PDFMetadata:
        """Extract metadata from PDF file.
        
        **Validates: Requirement 15.6**
        
        Args:
            pdf_path: Path to the PDF file
            
        Returns:
            PDFMetadata object with extracted metadata
        """
        metadata = PDFMetadata()
        
        try:
            with open(pdf_path, 'rb') as file:
                reader = PyPDF2.PdfReader(file)
                metadata.page_count = len(reader.pages)
                
                # Extract document info
                if reader.metadata:
                    metadata.title = reader.metadata.get('/Title', None)
                    metadata.author = reader.metadata.get('/Author', None)
                    metadata.subject = reader.metadata.get('/Subject', None)
                    metadata.creator = reader.metadata.get('/Creator', None)
                    metadata.producer = reader.metadata.get('/Producer', None)
                
                logger.debug(f"Extracted metadata from {pdf_path}: {metadata}")
                
        except Exception as e:
            logger.warning(f"Error extracting metadata from {pdf_path}: {str(e)}")
        
        return metadata
    
    def _extract_with_pdfplumber(self, pdf_path: Path) -> tuple[List[str], List[str]]:
        """Extract text and tables using pdfplumber.
        
        **Validates: Requirements 15.1, 15.2**
        
        Args:
            pdf_path: Path to the PDF file
            
        Returns:
            Tuple of (pages, tables) where pages is list of text per page
            and tables is list of formatted table strings
        """
        pages = []
        tables = []
        
        try:
            with pdfplumber.open(pdf_path) as pdf:
                for page_num, page in enumerate(pdf.pages, start=1):
                    # Extract text
                    text = page.extract_text()
                    if text:
                        pages.append(text)
                    else:
                        pages.append("")
                    
                    # Extract tables
                    page_tables = page.extract_tables()
                    if page_tables:
                        for table_idx, table in enumerate(page_tables):
                            formatted_table = self._format_table(table, page_num, table_idx)
                            tables.append(formatted_table)
                            logger.debug(f"Extracted table {table_idx} from page {page_num}")
                
        except Exception as e:
            logger.warning(f"Error extracting with pdfplumber from {pdf_path}: {str(e)}")
        
        return pages, tables
    
    def _extract_with_pypdf2(self, pdf_path: Path) -> List[str]:
        """Extract text using PyPDF2 as fallback.
        
        **Validates: Requirement 15.1**
        
        Args:
            pdf_path: Path to the PDF file
            
        Returns:
            List of text content per page
        """
        pages = []
        
        try:
            with open(pdf_path, 'rb') as file:
                reader = PyPDF2.PdfReader(file)
                for page_num, page in enumerate(reader.pages, start=1):
                    text = page.extract_text()
                    pages.append(text if text else "")
                    
        except Exception as e:
            logger.warning(f"Error extracting with PyPDF2 from {pdf_path}: {str(e)}")
        
        return pages
    
    def _extract_with_ocr(self, pdf_path: Path) -> List[str]:
        """Extract text using OCR as last resort fallback.
        
        **Validates: Requirement 2.6**
        
        Args:
            pdf_path: Path to the PDF file
            
        Returns:
            List of text content per page extracted via OCR
        """
        if not self.use_ocr:
            return []
        
        pages = []
        
        try:
            import fitz  # PyMuPDF for rendering PDF to images
            
            doc = fitz.open(pdf_path)
            for page_num in range(len(doc)):
                page = doc[page_num]
                # Render page to image
                pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))  # 2x zoom for better OCR
                img_data = pix.tobytes("png")
                img = Image.open(io.BytesIO(img_data))
                
                # Perform OCR
                text = pytesseract.image_to_string(img)
                pages.append(text)
                logger.debug(f"OCR extracted {len(text)} chars from page {page_num + 1}")
            
            doc.close()
            
        except ImportError:
            logger.warning("PyMuPDF (fitz) not available for OCR. Install with: pip install PyMuPDF")
        except Exception as e:
            logger.warning(f"Error during OCR extraction from {pdf_path}: {str(e)}")
        
        return pages
    
    def _format_table(self, table: List[List[str]], page_num: int, table_idx: int) -> str:
        """Convert table data to structured text format.
        
        **Validates: Requirement 15.2**
        
        Args:
            table: Table data as list of rows (each row is list of cells)
            page_num: Page number where table was found
            table_idx: Index of table on the page
            
        Returns:
            Formatted table as structured text
        """
        if not table:
            return ""
        
        # Build structured text representation
        lines = [f"[Table {table_idx + 1} from Page {page_num}]"]
        
        # Process header row if present
        if len(table) > 0:
            header = table[0]
            # Clean None values
            header = [str(cell) if cell is not None else "" for cell in header]
            lines.append(" | ".join(header))
            lines.append("-" * (sum(len(cell) for cell in header) + len(header) * 3))
        
        # Process data rows
        for row in table[1:]:
            # Clean None values
            row = [str(cell) if cell is not None else "" for cell in row]
            lines.append(" | ".join(row))
        
        return "\n".join(lines)
    
    def parse_batch(self, pdf_paths: List[Path]) -> List[PDFParseResult]:
        """Parse multiple PDF files in batch.
        
        Args:
            pdf_paths: List of paths to PDF files
            
        Returns:
            List of PDFParseResult objects
        """
        results = []
        for pdf_path in pdf_paths:
            result = self.parse(pdf_path)
            results.append(result)
        
        return results
