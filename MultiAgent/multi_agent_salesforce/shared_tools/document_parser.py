from __future__ import annotations
import io
from pathlib import Path
from typing import BinaryIO

def parse_requirement_document(file_obj: BinaryIO, filename: str) -> str:
    """Parse a document from a file-like object."""
    suffix = Path(filename).suffix.lower()
    
    if suffix == ".docx":
        try:
            import docx
            doc = docx.Document(file_obj)
            return "\n".join([para.text for para in doc.paragraphs])
        except Exception as e:
            return f"[Error parsing DOCX: {e}]"
            
    elif suffix == ".pdf":
        try:
            import PyPDF2
            reader = PyPDF2.PdfReader(file_obj)
            text = ""
            for page in reader.pages:
                text += page.extract_text() + "\n"
            return text
        except Exception as e:
            return f"[Error parsing PDF: {e}]"
            
    elif suffix in [".txt", ".md"]:
        return file_obj.read().decode("utf-8")
        
    return f"[Unsupported format: {suffix}]"

def parse_requirement_text(raw_text: str | None = None, file_path: str | None = None) -> str:
    if raw_text and raw_text.strip():
        return raw_text.strip()

    if not file_path:
        raise ValueError("Either raw_text or file_path must be provided.")

    path = Path(file_path)
    with open(path, "rb") as f:
        return parse_requirement_document(f, path.name)
