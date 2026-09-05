import pytest
from services.clause_splitter import ClauseSplitter
from sample_data.sample_generator import generate_demo_lease_text

def test_clause_splitter():
    raw_text = generate_demo_lease_text()
    parsed_doc = {
        "raw_text": raw_text,
        "page_count": 2,
        "pages": [
            {"page_number": 1, "lines": raw_text.splitlines()[:15]},
            {"page_number": 2, "lines": raw_text.splitlines()[15:]}
        ]
    }
    
    clauses = ClauseSplitter.split(parsed_doc)
    assert len(clauses) >= 5
    
    titles = [c["title"] for c in clauses]
    assert any("TERM AND NOTICE PERIOD" in t for t in titles)
    assert any("SECURITY DEPOSIT" in t for t in titles)
    assert any("MAINTENANCE AND REPAIRS" in t for t in titles)
