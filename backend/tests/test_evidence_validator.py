import pytest
from services.evidence_validator import EvidenceValidator

def test_evidence_grounding_valid():
    doc_text = "Tenant shall pay a security deposit of five (5) months' base rent upon execution."
    quote = "five (5) months' base rent"
    
    is_valid, score, note = EvidenceValidator.verify_evidence(quote, doc_text)
    assert is_valid is True
    assert score >= 0.95

def test_evidence_grounding_hallucination_rejected():
    doc_text = "Tenant shall pay rent on the 1st of every month."
    fake_quote = "Tenant shall be charged a 50% compounding penalty for any delay."
    
    is_valid, score, note = EvidenceValidator.verify_evidence(fake_quote, doc_text)
    assert is_valid is False
    assert score < 0.80
    assert "Evidence verification failed" in note

def test_multipage_evidence_page_location():
    pages = [
        {"page_number": 1, "text": "SECTION 1: PREMISES\nThe premises are located at 100 Innovation Blvd."},
        {"page_number": 2, "text": "SECTION 2: SECURITY DEPOSIT\nTenant shall deposit five (5) months' base rent."},
    ]
    full_text = "\n".join(p["text"] for p in pages)
    quote = "Tenant shall deposit five (5) months' base rent."
    is_valid, score, _, page_num = EvidenceValidator.verify_with_page(quote, full_text, pages)
    assert is_valid is True
    assert score == 1.0
    assert page_num == 2
