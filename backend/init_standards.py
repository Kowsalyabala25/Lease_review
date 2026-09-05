import json
import os
from pathlib import Path

BASE_DIR = Path(r"C:\Users\Asus\.gemini\antigravity\scratch\lease-review-assistant\backend")

# 1. company_standards.json
company_standards = {
    "version": "1.0",
    "last_updated": "2026-09-05T00:00:00Z",
    "rules": [
        {
            "id": "RULE_SEC_DEPOSIT",
            "category": "Financial",
            "name": "Security Deposit",
            "description": "The security deposit must be within the acceptable range of 1 to 3 months' rent.",
            "min_months": 1.0,
            "max_months": 3.0,
            "max_fixed_amount": None,
            "severity_if_violated": "HIGH",
            "required": True,
            "prohibited_conditions": [
                "Non-refundable deposit",
                "Deposit exceeding 3 months of base rent",
                "Immediate forfeiture without itemized damages"
            ],
            "standard_position_text": "Security deposit must be between 1 and 3 months' base rent and must be refundable subject to reasonable wear and tear."
        },
        {
            "id": "RULE_NOTICE_PERIOD",
            "category": "Term & Termination",
            "name": "Notice Period",
            "description": "Written notice for lease termination or renewal must be between 30 and 90 days.",
            "min_days": 30,
            "max_days": 90,
            "severity_if_violated": "MEDIUM",
            "required": True,
            "prohibited_conditions": [
                "Notice period less than 30 days",
                "Notice period exceeding 90 days",
                "Automatic renewal without prior written notice"
            ],
            "standard_position_text": "Written notice period for termination or non-renewal must be between 30 and 90 days prior to expiration."
        },
        {
            "id": "RULE_DEPOSIT_RETURN",
            "category": "Financial",
            "name": "Deposit Return Timeline",
            "description": "Landlord must return the remaining security deposit within 30 days of lease termination with an itemized statement of deductions.",
            "max_return_days": 30,
            "severity_if_violated": "HIGH",
            "required": True,
            "prohibited_conditions": [
                "Return timeline exceeding 30 days",
                "Return timeline left unspecified or silent",
                "Deduction for normal wear and tear"
            ],
            "standard_position_text": "Deposit must be refunded in full or with an itemized accounting within 30 days of vacating the premises."
        },
        {
            "id": "RULE_MAINTENANCE",
            "category": "Maintenance & Repairs",
            "name": "Maintenance Responsibility",
            "description": "Landlord is strictly responsible for structural, roof, plumbing, heating, electrical, and common area repairs, while tenant is responsible for internal routine upkeep.",
            "severity_if_violated": "HIGH",
            "required": True,
            "prohibited_conditions": [
                "Tenant made responsible for major structural or capital repairs",
                "Tenant held liable for pre-existing building defects",
                "Landlord disclaiming responsibility for essential utilities or habitability"
            ],
            "standard_position_text": "Landlord must maintain structural integrity, HVAC, electrical, and plumbing; tenant responsible for routine interior maintenance."
        },
        {
            "id": "RULE_TERMINATION_CONDITIONS",
            "category": "Term & Termination",
            "name": "Required Termination Conditions",
            "description": "Lease must specify clear breach, cure period (minimum 15 days for non-monetary breach), and early termination rights.",
            "min_cure_days": 15,
            "severity_if_violated": "MEDIUM",
            "required": True,
            "prohibited_conditions": [
                "Immediate termination without opportunity to cure",
                "Unilateral landlord termination without cause",
                "Forfeiture of all prepaid rent on early termination"
            ],
            "standard_position_text": "Both parties require at least 15 days written cure period for non-monetary default and mutually agreed termination rights."
        },
        {
            "id": "RULE_PROPERTY_DAMAGE",
            "category": "Liability & Insurance",
            "name": "Property Damage Responsibility",
            "description": "Liability for property damage must be restricted to negligence or willful misconduct, with mutual waiver of subrogation.",
            "severity_if_violated": "MEDIUM",
            "required": True,
            "prohibited_conditions": [
                "Absolute tenant liability for accidental damages outside tenant's control",
                "Indemnification of landlord for landlord's own gross negligence"
            ],
            "standard_position_text": "Tenant liable only for damages caused by willful act or negligence. Mutual waiver of subrogation required."
        }
    ],
    "prohibited_terms": [
        {
            "id": "PROHIBITED_UNILATERAL_RENT_HIKE",
            "term": "Unilateral Rent Hike Without Notice",
            "description": "Any clause permitting landlord to increase rent during the lease term without explicit mutual written consent or a predefined indexing cap.",
            "severity": "CRITICAL"
        },
        {
            "id": "PROHIBITED_WAIVER_OF_LIABILITY",
            "term": "Broad Landlord Exculpation / Waiver of Liability",
            "description": "Clauses waiving tenant rights to sue for landlord negligence, hazardous conditions, or breach of statutory habitability.",
            "severity": "CRITICAL"
        },
        {
            "id": "PROHIBITED_EXCESSIVE_PENALTY",
            "term": "Excessive Late Fee / Liquidated Damages Penalty",
            "description": "Late payment penalties exceeding 5% of monthly rent or unreasonable compounding fees.",
            "severity": "HIGH"
        },
        {
            "id": "PROHIBITED_UNRESTRICTED_ENTRY",
            "term": "Unannounced Landlord Entry",
            "description": "Right of entry by landlord without at least 24 hours prior written notice (except bona fide emergency).",
            "severity": "MEDIUM"
        }
    ]
}

with open(BASE_DIR / "policies" / "company_standards.json", "w", encoding="utf-8") as f:
    json.dump(company_standards, f, indent=2)

print("Created company_standards.json")
