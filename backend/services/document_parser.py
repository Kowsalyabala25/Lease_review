import re
import io
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional
import docx
import pypdf
from config import settings

logger = logging.getLogger(__name__)


class DocumentValidationError(ValueError):
    """Raised when an uploaded file fails security or format validation."""


class DocumentParser:
    """Validates and parses PDF (with OCR fallback for scanned pages) and DOCX documents."""

    ALLOWED_EXTENSIONS = {".pdf", ".docx", ".doc", ".txt", ".md"}
    OCR_MIN_CHARS_PER_PAGE = 30
    _ocr_engine = None

    @classmethod
    def _get_ocr_engine(cls):
        """Lazy-load RapidOCR engine once to avoid slow startup."""
        if cls._ocr_engine is None:
            from rapidocr_onnxruntime import RapidOCR
            cls._ocr_engine = RapidOCR()
        return cls._ocr_engine

    @staticmethod
    def sanitize_filename(filename: str) -> str:
        """Strip directory paths and unsafe characters to prevent path traversal."""
        base = Path(filename or "uploaded_agreement.pdf").name
        cleaned = re.sub(r"[^A-Za-z0-9._\- ]+", "_", base).strip()
        return cleaned or "uploaded_agreement.pdf"

    @classmethod
    def validate_file(cls, filename: str, file_bytes: bytes) -> str:
        """Validate size, extension, and magic-byte header before parsing."""
        if not file_bytes:
            raise DocumentValidationError("Uploaded file is empty.")
        if len(file_bytes) > settings.MAX_UPLOAD_SIZE_BYTES:
            max_mb = settings.MAX_UPLOAD_SIZE_BYTES // (1024 * 1024)
            raise DocumentValidationError(f"File exceeds maximum allowed size of {max_mb} MB.")

        safe_name = cls.sanitize_filename(filename)
        ext = Path(safe_name).suffix.lower()
        if ext not in cls.ALLOWED_EXTENSIONS:
            raise DocumentValidationError(
                f"Unsupported file format '{ext}'. Allowed formats: PDF, DOCX, TXT."
            )

        if ext == ".pdf" and not file_bytes.lstrip().startswith(b"%PDF-"):
            raise DocumentValidationError("Invalid PDF signature: file does not appear to be a valid PDF.")
        if ext == ".docx" and not file_bytes.startswith(b"PK\x03\x04"):
            raise DocumentValidationError("Invalid DOCX signature: file does not appear to be a valid DOCX archive.")

        return safe_name

    @classmethod
    def _ocr_page_image(cls, pixmap_bytes: bytes) -> str:
        """Run offline OCR on a rendered PDF page image."""
        import numpy as np
        from PIL import Image

        img = Image.open(io.BytesIO(pixmap_bytes)).convert("RGB")
        img_np = np.array(img)
        engine = cls._get_ocr_engine()
        result, _ = engine(img_np)
        if not result:
            return ""
        # RapidOCR returns list of [bbox, text, confidence]
        lines = [item[1].strip() for item in result if len(item) >= 2 and item[1].strip()]
        return "\n".join(lines)

    @classmethod
    def parse_pdf(cls, file_bytes: bytes) -> Dict[str, Any]:
        """
        Extract text per page from native PDFs using PyMuPDF/pypdf, and automatically
        apply OCR on scanned/image-only pages where native text is sparse.
        """
        pages_text: List[Dict[str, Any]] = []
        full_text_lines: List[str] = []
        ocr_pages: List[int] = []

        try:
            import pymupdf as fitz  # PyMuPDF

            doc = fitz.open(stream=file_bytes, filetype="pdf")
            if doc.is_encrypted:
                raise DocumentValidationError("Encrypted or password-protected PDFs are not supported.")

            page_count = len(doc)
            for page_num, page in enumerate(doc, start=1):
                native_text = (page.get_text("text") or "").strip()
                used_ocr = False
                page_text = native_text

                # Trigger OCR when selectable text is absent or below threshold
                if len(native_text) < cls.OCR_MIN_CHARS_PER_PAGE:
                    try:
                        pix = page.get_pixmap(dpi=200)
                        ocr_text = cls._ocr_page_image(pix.tobytes("png")).strip()
                        if len(ocr_text) > len(native_text):
                            page_text = ocr_text
                            used_ocr = True
                            ocr_pages.append(page_num)
                    except Exception as ocr_err:
                        logger.warning(f"OCR fallback failed on page {page_num}: {ocr_err}")

                cleaned_lines = [ln.strip() for ln in page_text.splitlines() if ln.strip()]
                full_text_lines.extend(cleaned_lines)
                pages_text.append({
                    "page_number": page_num,
                    "text": "\n".join(cleaned_lines),
                    "lines": cleaned_lines,
                    "ocr_used": used_ocr,
                })
            doc.close()
        except DocumentValidationError:
            raise
        except Exception as fitz_err:
            logger.warning(f"PyMuPDF parse fallback to pypdf: {fitz_err}")
            try:
                reader = pypdf.PdfReader(io.BytesIO(file_bytes))
            except Exception as pdf_err:
                raise DocumentValidationError(f"Corrupted or unreadable PDF document: {pdf_err}")

            page_count = len(reader.pages)
            for page_num, page in enumerate(reader.pages, start=1):
                page_text = page.extract_text() or ""
                cleaned_lines = [ln.strip() for ln in page_text.splitlines() if ln.strip()]
                full_text_lines.extend(cleaned_lines)
                pages_text.append({
                    "page_number": page_num,
                    "text": "\n".join(cleaned_lines),
                    "lines": cleaned_lines,
                    "ocr_used": False,
                })

        if not full_text_lines:
            raise DocumentValidationError("No readable text could be extracted from this PDF (even after OCR).")

        if len(ocr_pages) == page_count and page_count > 0:
            method = "ocr"
        elif ocr_pages:
            method = "hybrid"
        else:
            method = "native"

        return {
            "file_type": "pdf",
            "page_count": page_count,
            "pages": pages_text,
            "raw_text": "\n".join(full_text_lines),
            "total_lines": len(full_text_lines),
            "extraction_method": method,
            "ocr_pages": ocr_pages,
        }

    @staticmethod
    def parse_docx(file_bytes: bytes) -> Dict[str, Any]:
        """Extract paragraphs and table rows from DOCX with estimated pagination."""
        try:
            doc = docx.Document(io.BytesIO(file_bytes))
        except Exception as err:
            raise DocumentValidationError(f"Corrupted or unreadable DOCX document: {err}")

        lines: List[str] = []
        for para in doc.paragraphs:
            text = para.text.strip()
            if text:
                lines.append(text)

        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                if row_text:
                    lines.append(row_text)

        if not lines:
            raise DocumentValidationError("The uploaded DOCX document contains no readable text.")

        full_text = "\n".join(lines)
        lines_per_page = 40
        page_count = max(1, (len(lines) + lines_per_page - 1) // lines_per_page)

        pages_text = []
        for p in range(page_count):
            start_idx = p * lines_per_page
            end_idx = min(len(lines), (p + 1) * lines_per_page)
            p_lines = lines[start_idx:end_idx]
            pages_text.append({
                "page_number": p + 1,
                "text": "\n".join(p_lines),
                "lines": p_lines,
                "ocr_used": False,
            })

        return {
            "file_type": "docx",
            "page_count": page_count,
            "pages": pages_text,
            "raw_text": full_text,
            "total_lines": len(lines),
            "extraction_method": "native",
            "ocr_pages": [],
        }

    @classmethod
    def parse_document(cls, filename: str, file_bytes: bytes) -> Dict[str, Any]:
        """Validate and parse an uploaded PDF, DOCX, or TXT document."""
        safe_name = cls.validate_file(filename, file_bytes)
        ext = Path(safe_name).suffix.lower()
        if ext == ".pdf":
            return cls.parse_pdf(file_bytes)
        elif ext in [".docx", ".doc"]:
            return cls.parse_docx(file_bytes)
        else:
            text = file_bytes.decode("utf-8", errors="ignore")
            lines = [l.strip() for l in text.splitlines() if l.strip()]
            if not lines:
                raise DocumentValidationError("The uploaded text file contains no readable content.")
            return {
                "file_type": "txt",
                "page_count": 1,
                "pages": [{"page_number": 1, "text": "\n".join(lines), "lines": lines, "ocr_used": False}],
                "raw_text": "\n".join(lines),
                "total_lines": len(lines),
                "extraction_method": "native",
                "ocr_pages": [],
            }
