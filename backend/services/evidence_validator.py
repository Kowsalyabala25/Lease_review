import re
import difflib
from typing import Tuple

class EvidenceValidator:
    """Evidence-First Grounding Validator."""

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
        
        if norm_quote in norm_doc:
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
