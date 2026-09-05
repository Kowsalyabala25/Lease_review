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
