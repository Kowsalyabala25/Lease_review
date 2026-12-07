import pytest
from services.clause_splitter import ClauseSplitter
from services.policy_engine import PolicyEngine
from sample_data.sample_generator import generate_demo_lease_text, generate_clean_lease_text

rules = [
    {
        "id": "RULE_SEC_DEPOSIT",
        "name": "Security Deposit",
        "min_months": 1.0,
        "max_months": 3.0,
        "severity_if_violated": "HIGH",
        "is_active": True,
        "standard_position_text": "Deposit between 1 and 3 months."
    },
    {
        "id": "RULE_NOTICE_PERIOD",
        "name": "Notice Period",
        "min_days": 30,
        "max_days": 90,
        "severity_if_violated": "MEDIUM",
        "is_active": True,
        "standard_position_text": "Notice between 30 and 90 days."
    },
    {
        "id": "RULE_DEPOSIT_RETURN",
        "name": "Deposit Return Timeline",
        "max_return_days": 30,
        "severity_if_violated": "HIGH",
        "is_active": True,
        "standard_position_text": "Return within 30 days."
    },
    {
        "id": "RULE_MAINTENANCE",
        "name": "Maintenance Responsibility",
        "severity_if_violated": "HIGH",
        "is_active": True,
        "standard_position_text": "Landlord responsible for structure."
    }
]

prohibited = [
    {
        "id": "PROHIBITED_UNILATERAL_RENT_HIKE",
        "term": "Unilateral Rent Hike Without Notice",
        "severity": "CRITICAL",
        "is_active": True
    }
]

def test_demo_lease_violations_detected():
    demo_text = generate_demo_lease_text()
    parsed_doc = {
        "raw_text": demo_text,
        "pages": [{"page_number": 1, "lines": demo_text.splitlines()}]
    }
    clauses = ClauseSplitter.split(parsed_doc)
    findings, summary, status = PolicyEngine.evaluate_rules(clauses, rules, prohibited, demo_text)
    
    assert status in ["REVIEW REQUIRED", "HIGH PRIORITY REVIEW"]
    assert status != "APPROVED"
    
    finding_names = [f["clause_name"] for f in findings]
    finding_types = [f["finding_type"] for f in findings]
    
    assert "MATCH" in finding_types
    assert any("Security Deposit" in name for name in finding_names)
    assert any("Notice Period" in name for name in finding_names)
    assert "MISSING" in finding_types
    assert any(f["finding_type"] == "MISSING" and "Deposit Return" in f["clause_name"] for f in findings)
    assert any("Prohibited" in name for name in finding_names)
    assert len(summary) >= 3

def test_clean_lease_evaluation():
    clean_text = generate_clean_lease_text()
    parsed_doc = {
        "raw_text": clean_text,
        "pages": [{"page_number": 1, "lines": clean_text.splitlines()}]
    }
    clauses = ClauseSplitter.split(parsed_doc)
    findings, summary, status = PolicyEngine.evaluate_rules(clauses, rules, prohibited, clean_text)
    
    assert status == "CLEAN"
    assert status != "APPROVED"
    assert all(f["finding_type"] == "MATCH" for f in findings)
    score, risk_cat, cat_scores = PolicyEngine.calculate_risk_score(findings)
    assert score == 0
    assert risk_cat == "LOW"

def test_risk_score_calculation_and_unverified_exclusion():
    findings = [
        {"finding_type": "DEVIATION", "severity": "CRITICAL", "category": "Prohibited Term", "clause_name": "Prohibited Term: X", "is_evidence_verified": True},
        {"finding_type": "MISSING", "severity": "HIGH", "category": "Financial", "clause_name": "Deposit Return Timeline", "is_evidence_verified": True},
        {"finding_type": "DEVIATION", "severity": "HIGH", "category": "Financial", "clause_name": "Fake Unverified", "is_evidence_verified": False},
        {"finding_type": "MATCH", "severity": "LOW", "category": "Maintenance & Repairs", "clause_name": "Maintenance", "is_evidence_verified": True},
    ]
    score, risk_cat, cat_scores = PolicyEngine.calculate_risk_score(findings)
    assert score == 59  # 35 (CRITICAL) + 24 (MISSING HIGH * 1.2x); unverified & MATCH ignored
    assert risk_cat == "ELEVATED"
    assert cat_scores["Prohibited Terms"] == 35
    assert cat_scores["Financial"] == 24

def test_custom_prohibited_term_and_comparison_matrix():
    custom_text = """SECTION 1: DISPUTE RESOLUTION
Tenant agrees to mandatory binding arbitration for all disputes under this agreement.
SECTION 2: SECURITY DEPOSIT
Tenant shall deposit two (2) months' base rent, and Landlord shall return the security deposit within thirty (30) days."""
    parsed_doc = {"raw_text": custom_text, "pages": [{"page_number": 1, "lines": custom_text.splitlines()}]}
    clauses = ClauseSplitter.split(parsed_doc)
    custom_prohibited = [
        {"id": "PROHIBITED_ARB", "term": "Binding Arbitration", "description": "Mandatory arbitration is prohibited.", "severity": "HIGH", "is_active": True}
    ]
    findings, _, status = PolicyEngine.evaluate_rules(clauses, rules, custom_prohibited, custom_text)
    assert status in ["REVIEW REQUIRED", "HIGH PRIORITY REVIEW"]
    assert any("Binding Arbitration" in f["clause_name"] and f["finding_type"] == "DEVIATION" for f in findings)

    matrix = PolicyEngine.generate_comparison_matrix(findings, rules, custom_prohibited)
    assert any(item["policy_name"] == "Prohibited: Binding Arbitration" and item["status"] == "PROHIBITED" for item in matrix)

def test_semantic_matching_partial_compliance_and_ambiguity():
    from services.semantic_matcher import SemanticMatcher

    sem_text = """ARTICLE II: EARNEST SURETY RETAINER
Tenant shall provide a non-refundable earnest surety deposit equal to two (2) months' base rent. Landlord shall return the deposit within thirty (30) days.
ARTICLE III: UPKEEP
Landlord shall maintain roof and structural systems within a reasonable time as landlord deems appropriate."""
    parsed_doc = {"raw_text": sem_text, "pages": [{"page_number": 1, "lines": sem_text.splitlines()}]}
    clauses = ClauseSplitter.split(parsed_doc)

    findings, _, _ = PolicyEngine.evaluate_rules(clauses, rules, [], sem_text, parsed_doc["pages"])
    dep = next(f for f in findings if "Security Deposit" in f["clause_name"])
    assert dep["compliance_level"] == "PARTIAL"
    assert dep["finding_type"] == "DEVIATION"

    maint = next(f for f in findings if "Maintenance" in f["clause_name"])
    assert maint["is_ambiguous"] is True
    assert any(p["phrase"] == "reasonable time" for p in maint["ambiguous_phrases"])
    assert maint["needs_human_review"] is True

    score, cat, _, explanation = PolicyEngine.calculate_explainable_risk_score(
        findings, {"MEDIUM": 10, "PARTIAL_MULTIPLIER": 0.5, "AMBIGUOUS_PENALTY": 6}
    )
    assert score == 11  # 5 (partial MEDIUM) + 6 (ambiguous MATCH)
    assert cat == "LOW"
    assert len(explanation) == 2

    ambig = SemanticMatcher.detect_ambiguous_wording("Landlord may act in its sole discretion.")
    assert len(ambig) == 1
