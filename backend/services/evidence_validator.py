import re
import difflib
from typing import Tuple, List, Dict, Any, Optional


class EvidenceValidator:
    """Evidence-First Grounding Validator with exact page verification."""

    @staticmethod
    def normalize_text(text: str) -> str:
        cleaned = re.sub(r"[\s\r\n\t]+", " ", text)
        cleaned = re.sub(r"[^\w\s]", "", cleaned)
        return cleaned.strip().lower()

    @classmethod
    def verify_evidence(cls, quote: str, full_document_text: str) -> Tuple[bool, float, str]:
        if not quote or quote.strip() == "":
            return True, 1.0, "No quotation provided"

        quote_clean = quote.strip()
        doc_clean = full_document_text.strip()

        if quote_clean in doc_clean:
            return True, 1.0, "Exact verbatim match found in agreement text"

        norm_quote = cls.normalize_text(quote_clean)
        norm_doc = cls.normalize_text(doc_clean)

        if norm_quote and norm_quote in norm_doc:
            return True, 0.98, "Match confirmed (whitespace/formatting normalized)"

        quote_len = len(norm_quote)
        if quote_len < 10:
            return False, 0.0, "Quote too short and not found in document"

        step = max(20, quote_len // 2)
        best_ratio = 0.0

        for i in range(0, max(1, len(norm_doc) - quote_len + 1), step):
            window = norm_doc[i : i + quote_len + 30]
            ratio = difflib.SequenceMatcher(None, norm_quote, window).ratio()
            if ratio > best_ratio:
                best_ratio = ratio
            if ratio >= 0.88:
                return True, round(ratio, 2), f"High-confidence fuzzy grounding match ({int(ratio*100)}%)"

        if best_ratio >= 0.80:
            return True, round(best_ratio, 2), f"Partial grounding match ({int(best_ratio*100)}%)"

        return False, round(best_ratio, 2), f"Evidence verification failed: Quoted text does not exist in agreement (score: {int(best_ratio*100)}%)"

    @classmethod
    def locate_quote_page(cls, quote: str, pages: List[Dict[str, Any]]) -> Optional[int]:
        """Find the exact 1-based page number where a verified quote appears."""
        if not quote or not pages:
            return None

        q_clean = quote.strip()
        q_norm = cls.normalize_text(q_clean)

        # Pass 1: exact substring match on individual page text
        for page in pages:
            p_text = page.get("text") or "\n".join(page.get("lines", []))
            if q_clean in p_text:
                return page.get("page_number")

        # Pass 2: normalized match on individual page text
        for page in pages:
            p_text = page.get("text") or "\n".join(page.get("lines", []))
            if q_norm and q_norm in cls.normalize_text(p_text):
                return page.get("page_number")

        # Pass 3: quote spans a page boundary — check consecutive page pairs
        for idx in range(len(pages) - 1):
            combined = (pages[idx].get("text") or "") + " " + (pages[idx + 1].get("text") or "")
            if q_norm and q_norm in cls.normalize_text(combined):
                return pages[idx].get("page_number")

        # Pass 4: fuzzy fallback for OCR minor typos
        best_page = None
        best_score = 0.0
        for page in pages:
            p_norm = cls.normalize_text(page.get("text") or "\n".join(page.get("lines", [])))
            if not p_norm:
                continue
            tokens = [t for t in q_norm.split() if len(t) > 3]
            if not tokens:
                continue
            overlap = sum(1 for t in tokens if t in p_norm) / len(tokens)
            if overlap > best_score and overlap >= 0.75:
                best_score = overlap
                best_page = page.get("page_number")
        return best_page

    @classmethod
    def verify_with_page(
        cls,
        quote: str,
        full_document_text: str,
        pages: Optional[List[Dict[str, Any]]] = None
    ) -> Tuple[bool, float, str, Optional[int]]:
        """Verify quote existence and locate exact page number."""
        is_ver, score, note = cls.verify_evidence(quote, full_document_text)
        page_num = cls.locate_quote_page(quote, pages or []) if (is_ver and quote) else None
        return is_ver, score, note, page_num
