import os
from pathlib import Path

BASE_DIR = Path(r"C:\Users\Asus\.gemini\antigravity\scratch\lease-review-assistant\backend")

# Let's write document_parser.py
with open(BASE_DIR / "services" / "document_parser.py", "w", encoding="utf-8") as f:
    f.write('''import re
import io
from pathlib import Path
from typing import List, Dict, Any
import docx
import pypdf

class DocumentParser:
    """Parses PDF and DOCX documents with page and line tracking."""

    @staticmethod
    def parse_pdf(file_bytes: bytes) -> Dict[str, Any]:
        reader = pypdf.PdfReader(io.BytesIO(file_bytes))
        pages_text: List[Dict[str, Any]] = []
        full_text_lines: List[str] = []

        for page_num, page in enumerate(reader.pages, start=1):
            page_text = page.extract_text() or ""
            raw_lines = page_text.splitlines()
            cleaned_lines = []
            
            for line in raw_lines:
                line_str = line.strip()
                if line_str:
                    cleaned_lines.append(line_str)
                    full_text_lines.append(line_str)
            
            pages_text.append({
                "page_number": page_num,
                "text": "\\n".join(cleaned_lines),
                "lines": cleaned_lines
            })

        full_text = "\\n".join(full_text_lines)
        return {
            "file_type": "pdf",
            "page_count": len(reader.pages),
            "pages": pages_text,
            "raw_text": full_text,
            "total_lines": len(full_text_lines)
        }

    @staticmethod
    def parse_docx(file_bytes: bytes) -> Dict[str, Any]:
        doc = docx.Document(io.BytesIO(file_bytes))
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

        full_text = "\\n".join(lines)
        lines_per_page = 40
        page_count = max(1, (len(lines) + lines_per_page - 1) // lines_per_page)
        
        pages_text = []
        for p in range(page_count):
            start_idx = p * lines_per_page
            end_idx = min(len(lines), (p + 1) * lines_per_page)
            p_lines = lines[start_idx:end_idx]
            pages_text.append({
                "page_number": p + 1,
                "text": "\\n".join(p_lines),
                "lines": p_lines
            })

        return {
            "file_type": "docx",
            "page_count": page_count,
            "pages": pages_text,
            "raw_text": full_text,
            "total_lines": len(lines)
        }

    @classmethod
    def parse_document(cls, filename: str, file_bytes: bytes) -> Dict[str, Any]:
        ext = Path(filename).suffix.lower()
        if ext == ".pdf":
            return cls.parse_pdf(file_bytes)
        elif ext in [".docx", ".doc"]:
            return cls.parse_docx(file_bytes)
        elif ext in [".txt", ".md"]:
            text = file_bytes.decode("utf-8", errors="ignore")
            lines = [l.strip() for l in text.splitlines() if l.strip()]
            return {
                "file_type": "txt",
                "page_count": 1,
                "pages": [{"page_number": 1, "text": "\\n".join(lines), "lines": lines}],
                "raw_text": "\\n".join(lines),
                "total_lines": len(lines)
            }
        else:
            raise ValueError(f"Unsupported file format '{ext}'. Please upload a PDF or DOCX file.")
''')

print("document_parser written")
