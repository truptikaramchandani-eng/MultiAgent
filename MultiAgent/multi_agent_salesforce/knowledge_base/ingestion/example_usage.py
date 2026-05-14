"""Example usage of the PDF parser module.

This script demonstrates how to use the PDFParser to extract text,
tables, and metadata from PDF files.
"""

from pathlib import Path
from pdf_parser import PDFParser


def main():
    """Demonstrate PDF parser usage."""
    # Initialize the parser with OCR enabled
    parser = PDFParser(use_ocr=True)
    
    # Example 1: Parse a single PDF
    pdf_path = Path("../raw_pdfs/sample.pdf")
    
    if pdf_path.exists():
        print(f"Parsing {pdf_path}...")
        result = parser.parse(pdf_path)
        
        if result.success:
            print(f"✓ Successfully parsed PDF")
            print(f"  Pages: {len(result.pages)}")
            print(f"  Tables: {len(result.tables)}")
            print(f"  Title: {result.metadata.title}")
            print(f"  Author: {result.metadata.author}")
            print(f"  Page count: {result.metadata.page_count}")
            
            # Print first page content (truncated)
            if result.pages:
                print(f"\nFirst page content (first 200 chars):")
                print(result.pages[0][:200])
            
            # Print first table if available
            if result.tables:
                print(f"\nFirst table:")
                print(result.tables[0])
        else:
            print(f"✗ Failed to parse PDF: {result.error_message}")
    else:
        print(f"PDF file not found: {pdf_path}")
    
    # Example 2: Batch parse multiple PDFs
    raw_pdfs_dir = Path("../raw_pdfs")
    
    if raw_pdfs_dir.exists():
        pdf_files = list(raw_pdfs_dir.glob("*.pdf"))
        
        if pdf_files:
            print(f"\n\nBatch parsing {len(pdf_files)} PDFs...")
            results = parser.parse_batch(pdf_files)
            
            successful = sum(1 for r in results if r.success)
            failed = len(results) - successful
            
            print(f"✓ Successfully parsed: {successful}")
            print(f"✗ Failed: {failed}")
            
            # Show details for each result
            for pdf_file, result in zip(pdf_files, results):
                status = "✓" if result.success else "✗"
                print(f"  {status} {pdf_file.name}: {len(result.pages)} pages")
        else:
            print(f"No PDF files found in {raw_pdfs_dir}")
    else:
        print(f"Directory not found: {raw_pdfs_dir}")


if __name__ == "__main__":
    main()
