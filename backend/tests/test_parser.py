import pytest
from pathlib import Path
from services.document_parser import DocumentParser

SAMPLE_DIR = Path(__file__).resolve().parent.parent / "sample_data"

def test_parse_docx_file():
    docx_file = SAMPLE_DIR / "Commercial_Lease_Agreement_PS05_Demo.docx"
    assert docx_file.exists()
    
    with open(docx_file, "rb") as f:
        file_bytes = f.read()
    
    result = DocumentParser.parse_document("Commercial_Lease_Agreement_PS05_Demo.docx", file_bytes)
    assert result["file_type"] == "docx"
    assert "SECTION 1: PARTIES AND PREMISES" in result["raw_text"]
    assert "Apex Property Holdings" in result["raw_text"]
    assert result["page_count"] >= 1

def test_parse_pdf_file():
    pdf_file = SAMPLE_DIR / "Commercial_Lease_Agreement_PS05_Demo.pdf"
    assert pdf_file.exists()
    
    with open(pdf_file, "rb") as f:
        file_bytes = f.read()
        
    result = DocumentParser.parse_document("Commercial_Lease_Agreement_PS05_Demo.pdf", file_bytes)
    assert result["file_type"] == "pdf"
    assert "COMMERCIAL LEASE AGREEMENT" in result["raw_text"]
    assert result["page_count"] >= 1
