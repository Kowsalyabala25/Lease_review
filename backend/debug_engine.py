from database import Base, engine
from sample_data.sample_generator import generate_demo_lease_text
from services.clause_splitter import ClauseSplitter
from services.policy_engine import PolicyEngine

Base.metadata.create_all(bind=engine)
print("DB tables created")

demo_text = generate_demo_lease_text()
parsed = {"raw_text": demo_text, "pages": [{"page_number": 1, "lines": demo_text.splitlines()}]}
clauses = ClauseSplitter.split(parsed)
print(f"Split {len(clauses)} clauses:")
for c in clauses:
    print(" -", c["title"])

rules = [
    {"id": "RULE_SEC_DEPOSIT", "name": "Security Deposit", "min_months": 1.0, "max_months": 3.0, "severity_if_violated": "HIGH", "is_active": True, "standard_position_text": "Deposit between 1 and 3 months."},
    {"id": "RULE_NOTICE_PERIOD", "name": "Notice Period", "min_days": 30, "max_days": 90, "severity_if_violated": "MEDIUM", "is_active": True, "standard_position_text": "Notice between 30 and 90 days."},
    {"id": "RULE_DEPOSIT_RETURN", "name": "Deposit Return Timeline", "max_return_days": 30, "severity_if_violated": "HIGH", "is_active": True, "standard_position_text": "Return within 30 days."},
    {"id": "RULE_MAINTENANCE", "name": "Maintenance Responsibility", "severity_if_violated": "HIGH", "is_active": True, "standard_position_text": "Landlord responsible for structure."}
]
prohibited = [{"id": "PROHIBITED_UNILATERAL_RENT_HIKE", "term": "Unilateral Rent Hike Without Notice", "severity": "CRITICAL", "is_active": True}]

findings, summary, status = PolicyEngine.evaluate_rules(clauses, rules, prohibited, demo_text)
print(f"Status: {status}")
for f in findings:
    print(f"Finding: [{f['finding_type']}] {f['clause_name']} - {f['severity']}")
