"""Unit tests for PDF parser module.

Tests PDF parsing, OCR fallback, table extraction, error handling, and metadata extraction.

**Validates: Requirements 2.1, 2.6, 15.1, 15.2, 15.6, 21.4**
"""

import pytest
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
from knowledge_base.ingestion.pdf_parser import PDFParser, PDFMetadata, PDFParseResult
import PyPDF2
from io import BytesIO


@pytest.fixture
def pdf_parser():
    """Create a PDF parser instance for testing."""
    return PDFParser(use_ocr=True)


@pytest.fixture
def sample_pdf_path(tmp_path):
    """Create a simple test PDF file."""
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import letter
    
    pdf_path = tmp_path / "test.pdf"
    
    # Create a simple PDF with text
    c = canvas.Canvas(str(pdf_path), pagesize=letter)
    c.setTitle("Test Document")
    c.setAuthor("Test Author")
    c.drawString(100, 750, "This is a test PDF document.")
    c.drawString(100, 730, "It contains multiple lines of text.")
    c.showPage()
    c.drawString(100, 750, "This is page 2.")
    c.showPage()
    c.save()
    
    return pdf_path


@pytest.fixture
def corrupted_pdf_path(tmp_path):
    """Create a corrupted PDF file for error testing."""
    pdf_path = tmp_path / "corrupted.pdf"
    pdf_path.write_text("This is not a valid PDF file")
    return pdf_path


def test_pdf_parser_initialization():
    """Test PDF parser initialization."""
    parser = PDFParser(use_ocr=True)
    assert parser is not None
    
    parser_no_ocr = PDFParser(use_ocr=False)
    assert parser_no_ocr.use_ocr is False


def test_parse_valid_pdf(pdf_parser, sample_pdf_path):
    """Test parsing a valid PDF file.
    
    **Validates: Requirements 2.1, 15.1**
    """
    result = pdf_parser.parse(sample_pdf_path)
    
    assert result.success is True
    assert result.error_message is None
    assert len(result.pages) == 2
    assert "test PDF document" in result.pages[0]
    assert "page 2" in result.pages[1]


def test_extract_metadata(pdf_parser, sample_pdf_path):
    """Test metadata extraction from PDF.
    
    **Validates: Requirement 15.6**
    """
    result = pdf_parser.parse(sample_pdf_path)
    
    assert result.success is True
    assert result.metadata is not None
    assert result.metadata.page_count == 2
    assert result.metadata.title == "Test Document"
    assert result.metadata.author == "Test Author"


def test_parse_nonexistent_file(pdf_parser, tmp_path):
    """Test parsing a non-existent PDF file.
    
    **Validates: Requirement 2.6**
    """
    nonexistent_path = tmp_path / "nonexistent.pdf"
    result = pdf_parser.parse(nonexistent_path)
    
    assert result.success is False
    assert result.error_message is not None
    assert "File not found" in result.error_message
    assert len(result.pages) == 0


def test_parse_corrupted_pdf(pdf_parser, corrupted_pdf_path):
    """Test error handling for corrupted PDF files.
    
    **Validates: Requirement 2.6**
    """
    result = pdf_parser.parse(corrupted_pdf_path)
    
    assert result.success is False
    assert result.error_message is not None
    assert len(result.pages) == 0


def test_table_extraction(pdf_parser, tmp_path):
    """Test table extraction from PDF.
    
    **Validates: Requirement 15.2**
    """
    # Create a PDF with a table using reportlab
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle
    
    pdf_path = tmp_path / "table_test.pdf"
    doc = SimpleDocTemplate(str(pdf_path), pagesize=letter)
    
    # Create table data
    data = [
        ['Name', 'Age', 'City'],
        ['Alice', '30', 'New York'],
        ['Bob', '25', 'San Francisco']
    ]
    
    table = Table(data)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 14),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))
    
    doc.build([table])
    
    # Parse the PDF
    result = pdf_parser.parse(pdf_path)
    
    # Note: reportlab tables may not be extracted as tables by pdfplumber
    # This test verifies the parser doesn't crash with table content
    assert result.success is True
    assert len(result.pages) > 0


def test_format_table(pdf_parser):
    """Test table formatting to structured text.
    
    **Validates: Requirement 15.2**
    """
    table_data = [
        ['Name', 'Age', 'City'],
        ['Alice', '30', 'New York'],
        ['Bob', '25', 'San Francisco']
    ]
    
    formatted = pdf_parser._format_table(table_data, page_num=1, table_idx=0)
    
    assert '[Table 1 from Page 1]' in formatted
    assert 'Name | Age | City' in formatted
    assert 'Alice | 30 | New York' in formatted
    assert 'Bob | 25 | San Francisco' in formatted


def test_format_table_with_none_values(pdf_parser):
    """Test table formatting handles None values correctly."""
    table_data = [
        ['Name', None, 'City'],
        ['Alice', '30', None],
        [None, '25', 'San Francisco']
    ]
    
    formatted = pdf_parser._format_table(table_data, page_num=1, table_idx=0)
    
    assert formatted is not None
    assert 'Name |  | City' in formatted


def test_format_empty_table(pdf_parser):
    """Test formatting an empty table."""
    formatted = pdf_parser._format_table([], page_num=1, table_idx=0)
    assert formatted == ""


def test_parse_batch(pdf_parser, tmp_path):
    """Test batch parsing of multiple PDFs."""
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import letter
    
    # Create multiple test PDFs
    pdf_paths = []
    for i in range(3):
        pdf_path = tmp_path / f"test_{i}.pdf"
        c = canvas.Canvas(str(pdf_path), pagesize=letter)
        c.drawString(100, 750, f"This is test PDF {i}")
        c.showPage()
        c.save()
        pdf_paths.append(pdf_path)
    
    # Parse batch
    results = pdf_parser.parse_batch(pdf_paths)
    
    assert len(results) == 3
    for i, result in enumerate(results):
        assert result.success is True
        assert f"test PDF {i}" in result.pages[0]


def test_ocr_fallback_disabled(tmp_path):
    """Test that OCR fallback is disabled when use_ocr=False."""
    parser = PDFParser(use_ocr=False)
    assert parser.use_ocr is False


@patch('knowledge_base.ingestion.pdf_parser.OCR_AVAILABLE', False)
def test_ocr_not_available_warning():
    """Test warning when OCR is requested but not available."""
    with patch('knowledge_base.ingestion.pdf_parser.logger') as mock_logger:
        parser = PDFParser(use_ocr=True)
        assert parser.use_ocr is False
        mock_logger.warning.assert_called()


def test_metadata_extraction_with_missing_fields(pdf_parser, tmp_path):
    """Test metadata extraction when some fields are missing."""
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import letter
    
    pdf_path = tmp_path / "minimal_metadata.pdf"
    c = canvas.Canvas(str(pdf_path), pagesize=letter)
    # Only set title, not author
    c.setTitle("Minimal Document")
    c.drawString(100, 750, "Test content")
    c.showPage()
    c.save()
    
    result = pdf_parser.parse(pdf_path)
    
    assert result.success is True
    assert result.metadata.title == "Minimal Document"
    assert result.metadata.page_count == 1


def test_empty_pdf_content(pdf_parser, tmp_path):
    """Test handling of PDF with no extractable text content."""
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import letter
    
    pdf_path = tmp_path / "empty.pdf"
    c = canvas.Canvas(str(pdf_path), pagesize=letter)
    # Create a page with no text
    c.showPage()
    c.save()
    
    result = pdf_parser.parse(pdf_path)
    
    # Should fail because no content was extracted
    assert result.success is False
    assert "No text content could be extracted" in result.error_message


def test_pdfplumber_fallback_to_pypdf2(pdf_parser, sample_pdf_path):
    """Test fallback from pdfplumber to PyPDF2 when pdfplumber fails."""
    with patch('knowledge_base.ingestion.pdf_parser.pdfplumber.open') as mock_pdfplumber:
        # Make pdfplumber return empty content
        mock_pdf = MagicMock()
        mock_page = MagicMock()
        mock_page.extract_text.return_value = ""
        mock_page.extract_tables.return_value = []
        mock_pdf.pages = [mock_page, mock_page]
        mock_pdfplumber.return_value.__enter__.return_value = mock_pdf
        
        result = pdf_parser.parse(sample_pdf_path)
        
        # Should still succeed using PyPDF2 fallback
        assert result.success is True
        assert len(result.pages) > 0


def test_logging_on_successful_parse(pdf_parser, sample_pdf_path):
    """Test that successful parsing logs appropriate messages."""
    with patch('knowledge_base.ingestion.pdf_parser.logger') as mock_logger:
        result = pdf_parser.parse(sample_pdf_path)
        
        assert result.success is True
        # Check that info log was called for successful parsing
        mock_logger.info.assert_called()


def test_logging_on_parse_error(corrupted_pdf_path):
    """Test that parsing errors are logged appropriately.
    
    **Validates: Requirement 2.6**
    """
    with patch('knowledge_base.ingestion.pdf_parser.logger') as mock_logger:
        # Create parser after patching logger
        parser = PDFParser(use_ocr=False)
        result = parser.parse(corrupted_pdf_path)
        
        assert result.success is False
        # The error is logged during parsing
        # Since we're patching the logger, we should see at least one error call
        assert mock_logger.error.call_count > 0 or mock_logger.warning.call_count > 0


def test_multiple_tables_on_same_page(pdf_parser):
    """Test extraction of multiple tables from the same page."""
    # Mock table data
    table1 = [['A', 'B'], ['1', '2']]
    table2 = [['C', 'D'], ['3', '4']]
    
    formatted1 = pdf_parser._format_table(table1, page_num=1, table_idx=0)
    formatted2 = pdf_parser._format_table(table2, page_num=1, table_idx=1)
    
    assert '[Table 1 from Page 1]' in formatted1
    assert '[Table 2 from Page 1]' in formatted2


def test_pdf_metadata_dataclass():
    """Test PDFMetadata dataclass initialization."""
    metadata = PDFMetadata(
        title="Test Title",
        author="Test Author",
        page_count=10,
        subject="Test Subject",
        creator="Test Creator",
        producer="Test Producer"
    )
    
    assert metadata.title == "Test Title"
    assert metadata.author == "Test Author"
    assert metadata.page_count == 10
    assert metadata.subject == "Test Subject"
    assert metadata.creator == "Test Creator"
    assert metadata.producer == "Test Producer"


def test_pdf_parse_result_dataclass():
    """Test PDFParseResult dataclass initialization."""
    result = PDFParseResult(
        pages=["Page 1", "Page 2"],
        metadata=PDFMetadata(page_count=2),
        tables=["Table 1"],
        success=True,
        error_message=None
    )
    
    assert len(result.pages) == 2
    assert result.metadata.page_count == 2
    assert len(result.tables) == 1
    assert result.success is True
    assert result.error_message is None


def test_parse_result_with_error():
    """Test PDFParseResult with error."""
    result = PDFParseResult(
        pages=[],
        metadata=PDFMetadata(),
        tables=[],
        success=False,
        error_message="Test error"
    )
    
    assert result.success is False
    assert result.error_message == "Test error"
    assert len(result.pages) == 0
