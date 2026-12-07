import io
import pytest
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import pymupdf as fitz
from services.document_parser import DocumentParser, DocumentValidationError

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
    assert result["extraction_method"] == "native"
    assert "COMMERCIAL LEASE AGREEMENT" in result["raw_text"]
    assert result["page_count"] >= 1

def test_scanned_pdf_ocr_extraction():
    # Render a pure image-only PDF with zero selectable text to verify RapidOCR fallback
    img = Image.new("RGB", (1100, 350), color="white")
    draw = ImageDraw.Draw(img)
    font = ImageFont.load_default(size=28) if hasattr(ImageFont, "load_default") else None
    try:
        font = ImageFont.truetype("arial.ttf", 28)
    except Exception:
        pass
    draw.text((40, 60), "SECTION 1: SECURITY DEPOSIT", fill="black", font=font)
    draw.text((40, 120), "Tenant shall pay 2 months base rent.", fill="black", font=font)

    img_buf = io.BytesIO()
    img.save(img_buf, format="PNG")
    pdf_doc = fitz.open()
    page = pdf_doc.new_page(width=1100, height=350)
    page.insert_image(page.rect, stream=img_buf.getvalue())
    pdf_bytes = pdf_doc.tobytes()
    pdf_doc.close()

    result = DocumentParser.parse_pdf(pdf_bytes)
    assert result["extraction_method"] == "ocr"
    assert result["ocr_pages"] == [1]
    normalized_ocr = result["raw_text"].upper().replace(" ", "")
    assert "SECURITYDEPOSIT" in normalized_ocr
    assert "2MONTHS" in normalized_ocr

def test_document_security_validation():
    with pytest.raises(DocumentValidationError, match="empty"):
        DocumentParser.validate_file("empty.pdf", b"")

    with pytest.raises(DocumentValidationError, match="Invalid PDF signature"):
        DocumentParser.validate_file("fake.pdf", b"NOT_A_REAL_PDF_FILE")

    with pytest.raises(DocumentValidationError, match="Unsupported file format"):
        DocumentParser.validate_file("script.exe", b"MZ123")

    assert DocumentParser.sanitize_filename("../../secret/../../lease?.pdf") == "lease_.pdf"
