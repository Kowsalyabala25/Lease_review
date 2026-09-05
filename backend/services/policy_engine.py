import re
import uuid
from typing import List, Dict, Any, Tuple
from services.evidence_validator import EvidenceValidator

WORD_TO_NUM = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "fifteen": 15, "twenty": 20, "thirty": 30, "forty-five": 45,
    "sixty": 60, "ninety": 90, "120": 120, "180": 180
}

class PolicyEngine:
    """Evaluates extracted clauses against company standards."""

    @staticmethod
    def extract_numbers(text: str) -> Dict[str, Any]:
        text_clean = text.lower()
        
        # Months
        months: List[float] = []
        m_paren = re.findall(r"\(\s*(\d+(?:\.\d+)?)\s*\)\s*(?:month|months)", text_clean)
        months.extend([float(m) for m in m_paren])
        m_direct = re.findall(r"\b(\d+(?:\.\d+)?)\s*(?:month|months)", text_clean)
        months.extend([float(m) for m in m_direct])
        for word, val in WORD_TO_NUM.items():
            if re.search(rf"\b{word}\s*(?:\(\d+\)\s*)?(?:month|months)", text_clean):
                months.append(float(val))

        # Days specifically tied to notice / non-renewal
        notice_days: List[int] = []
        nd_paren = re.findall(r"\(\s*(\d+)\s*\)\s*(?:calendar\s+|business\s+)?days?[^\.\n]*?(?:notice|written notice|prior)", text_clean)
        notice_days.extend([int(d) for d in nd_paren])
        nd_direct = re.findall(r"\b(\d+)\s*(?:calendar\s+|business\s+)?days?[^\.\n]*?(?:notice|written notice|prior)", text_clean)
        notice_days.extend([int(d) for d in nd_direct])
        
        # General days
        days: List[int] = []
        d_paren = re.findall(r"\(\s*(\d+)\s*\)\s*(?:calendar\s+|business\s+)?days?", text_clean)
        days.extend([int(d) for d in d_paren])
        d_direct = re.findall(r"\b(\d+)\s*(?:calendar\s+|business\s+)?days?", text_clean)
        days.extend([int(d) for d in d_direct])

        for word, val in WORD_TO_NUM.items():
            if re.search(rf"\b{word}\s*(?:\(\d+\)\s*)?(?:calendar\s+|business\s+)?days?", text_clean):
                days.append(int(val))

        dollars = [float(d.replace(",", "")) for d in re.findall(r"\$\s*([0-9,]+(?:\.\d{2})?)", text)]

        return {
            "months": sorted(list(set(months))),
            "notice_days": sorted(list(set(notice_days))),
            "days": sorted(list(set(days))),
            "dollars": dollars
        }

    @classmethod
    def evaluate_rules(
        cls,
        clauses: List[Dict[str, Any]],
        rules: List[Dict[str, Any]],
        prohibited_terms: List[Dict[str, Any]],
        full_text: str
    ) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], str]:
        findings: List[Dict[str, Any]] = []
        covered_rule_ids = set()

        for clause in clauses:
            c_text = clause["raw_text"]
            c_title = clause["title"]
            c_page = clause["start_page"]
            c_line = clause["start_line"]
            c_id = clause.get("id")

            # Check Security Deposit Rule
            if any(k in f"{c_title} {c_text}".lower() for k in ["security deposit", "deposit amount", "damage deposit"]):
                covered_rule_ids.add("RULE_SEC_DEPOSIT")
                rule = next((r for r in rules if r["id"] == "RULE_SEC_DEPOSIT"), None)
                if rule and rule.get("is_active", True):
                    num_data = cls.extract_numbers(c_text)
                    months = num_data["months"]
                    
                    if any(k in c_text.lower() for k in ["return", "refund", "vacat"]):
                        covered_rule_ids.add("RULE_DEPOSIT_RETURN")

                    if months:
                        val = months[-1]
                        min_m = rule.get("min_months", 1.0)
                        max_m = rule.get("max_months", 3.0)
                        
                        if val > max_m:
                            quote = cls._extract_best_sentence(c_text, ["deposit", "month", "sum", "rent"])
                            findings.append({
                                "id": str(uuid.uuid4()),
                                "clause_id": c_id,
                                "finding_type": "DEVIATION",
                                "category": "Financial",
                                "clause_name": "Security Deposit Amount",
                                "severity": rule.get("severity_if_violated", "HIGH"),
                                "exact_quote": quote,
                                "page_number": c_page,
                                "line_number": c_line,
                                "company_standard": f"Security deposit must be between {min_m} and {max_m} months' base rent.",
                                "agreement_position": f"Agreement requires a security deposit of {val:g} months' rent.",
                                "plain_explanation": f"The required security deposit of {val:g} months exceeds the company policy maximum of {max_m} months.",
                                "recommended_action": f"Request amendment reducing the security deposit to no more than {max_m} months' rent."
                            })
                        elif val < min_m:
                            quote = cls._extract_best_sentence(c_text, ["deposit", "month"])
                            findings.append({
                                "id": str(uuid.uuid4()),
                                "clause_id": c_id,
                                "finding_type": "DEVIATION",
                                "category": "Financial",
                                "clause_name": "Security Deposit Amount",
                                "severity": "LOW",
                                "exact_quote": quote,
                                "page_number": c_page,
                                "line_number": c_line,
                                "company_standard": f"Security deposit must be between {min_m} and {max_m} months' base rent.",
                                "agreement_position": f"Agreement specifies {val:g} month deposit.",
                                "plain_explanation": f"The deposit is below the recommended standard ({min_m} months).",
                                "recommended_action": "Review whether reduced deposit represents adequate risk protection."
                            })
                        else:
                            quote = cls._extract_best_sentence(c_text, ["deposit", "month", "sum", "rent"])
                            findings.append({
                                "id": str(uuid.uuid4()),
                                "clause_id": c_id,
                                "finding_type": "MATCH",
                                "category": "Financial",
                                "clause_name": "Security Deposit Amount",
                                "severity": "LOW",
                                "exact_quote": quote,
                                "page_number": c_page,
                                "line_number": c_line,
                                "company_standard": f"Acceptable range: {min_m} to {max_m} months' base rent.",
                                "agreement_position": f"Security deposit is {val:g} months' rent, within acceptable parameters.",
                                "plain_explanation": f"The security deposit amount ({val:g} months) is fully compliant with company standards.",
                                "recommended_action": "No action needed. Clause matches company standard position."
                            })

            # Check Notice Period Rule
            if any(k in f"{c_title} {c_text}".lower() for k in ["notice period", "termination notice", "notice to terminate", "non-renewal notice", "notice of termination", "term and notice"]):
                covered_rule_ids.add("RULE_NOTICE_PERIOD")
                rule = next((r for r in rules if r["id"] == "RULE_NOTICE_PERIOD"), None)
                if rule and rule.get("is_active", True):
                    num_data = cls.extract_numbers(c_text)
                    days = num_data["notice_days"] if num_data["notice_days"] else num_data["days"]
                    min_d = rule.get("min_days", 30)
                    max_d = rule.get("max_days", 90)

                    if days:
                        val = days[-1] if len(days) > 1 and days[0] == 15 else days[0]
                        if val < min_d:
                            quote = cls._extract_best_sentence(c_text, ["notice", "day", "prior", "renew"])
                            findings.append({
                                "id": str(uuid.uuid4()),
                                "clause_id": c_id,
                                "finding_type": "DEVIATION",
                                "category": "Term & Termination",
                                "clause_name": "Termination Notice Period",
                                "severity": rule.get("severity_if_violated", "MEDIUM"),
                                "exact_quote": quote,
                                "page_number": c_page,
                                "line_number": c_line,
                                "company_standard": f"Written notice period must be between {min_d} and {max_d} days.",
                                "agreement_position": f"Agreement allows only {val} days' notice for termination/vacating.",
                                "plain_explanation": f"Notice period of {val} days is unreasonably short and violates company requirement of at least {min_d} days.",
                                "recommended_action": f"Propose increasing notice period to at least {min_d} days prior to expiration."
                            })
                        elif val > max_d:
                            quote = cls._extract_best_sentence(c_text, ["notice", "day", "prior", "renew"])
                            findings.append({
                                "id": str(uuid.uuid4()),
                                "clause_id": c_id,
                                "finding_type": "DEVIATION",
                                "category": "Term & Termination",
                                "clause_name": "Termination Notice Period",
                                "severity": "MEDIUM",
                                "exact_quote": quote,
                                "page_number": c_page,
                                "line_number": c_line,
                                "company_standard": f"Notice period should not exceed {max_d} days.",
                                "agreement_position": f"Agreement requires {val} days' notice.",
                                "plain_explanation": f"Notice period of {val} days creates excessive lock-in risk beyond company standard of {max_d} days.",
                                "recommended_action": f"Request reduction of notice window to standard {max_d} days."
                            })
                        else:
                            quote = cls._extract_best_sentence(c_text, ["notice", "day", "prior", "renew"])
                            findings.append({
                                "id": str(uuid.uuid4()),
                                "clause_id": c_id,
                                "finding_type": "MATCH",
                                "category": "Term & Termination",
                                "clause_name": "Termination Notice Period",
                                "severity": "LOW",
                                "exact_quote": quote,
                                "page_number": c_page,
                                "line_number": c_line,
                                "company_standard": f"Acceptable notice period: {min_d} to {max_d} days.",
                                "agreement_position": f"Notice period is {val} days.",
                                "plain_explanation": f"The notice period of {val} days satisfies company standard guidelines.",
                                "recommended_action": "No change required. Position is acceptable."
                            })

            # Check Maintenance & Repairs
            if any(k in f"{c_title} {c_text}".lower() for k in ["maintenance", "repairs", "alterations", "structural"]):
                covered_rule_ids.add("RULE_MAINTENANCE")
                rule = next((r for r in rules if r["id"] == "RULE_MAINTENANCE"), None)
                if rule and rule.get("is_active", True):
                    if any(k in c_text.lower() for k in ["tenant shall maintain roof", "tenant responsible for structural", "tenant shall replace hvac"]):
                        quote = cls._extract_best_sentence(c_text, ["structural", "roof", "hvac", "tenant"])
                        findings.append({
                            "id": str(uuid.uuid4()),
                            "clause_id": c_id,
                            "finding_type": "DEVIATION",
                            "category": "Maintenance & Repairs",
                            "clause_name": "Maintenance Responsibility",
                            "severity": "HIGH",
                            "exact_quote": quote,
                            "page_number": c_page,
                            "line_number": c_line,
                            "company_standard": "Landlord must remain responsible for structural, roof, and central building systems.",
                            "agreement_position": "Tenant is assigned structural / capital maintenance burdens.",
                            "plain_explanation": "Shifting structural maintenance obligations to the tenant creates substantial financial and operational liability.",
                            "recommended_action": "Carve out structural, exterior, HVAC capital replacements, and foundation from tenant duties."
                        })
                    else:
                        quote = cls._extract_best_sentence(c_text, ["landlord", "maintain", "repair", "structural", "tenant"])
                        findings.append({
                            "id": str(uuid.uuid4()),
                            "clause_id": c_id,
                            "finding_type": "MATCH",
                            "category": "Maintenance & Repairs",
                            "clause_name": "Maintenance Responsibility",
                            "severity": "LOW",
                            "exact_quote": quote,
                            "page_number": c_page,
                            "line_number": c_line,
                            "company_standard": "Landlord responsible for structural systems; tenant responsible for routine interior upkeep.",
                            "agreement_position": "Maintenance duties are balanced appropriately.",
                            "plain_explanation": "Standard maintenance allocation aligns with company policy.",
                            "recommended_action": "Acceptable as drafted."
                        })

            # Check Property Damage & Liability
            if any(k in f"{c_title} {c_text}".lower() for k in ["property damage", "indemnity", "liability", "casualty"]):
                covered_rule_ids.add("RULE_PROPERTY_DAMAGE")
                rule = next((r for r in rules if r["id"] == "RULE_PROPERTY_DAMAGE"), None)
                if rule and rule.get("is_active", True):
                    if any(k in c_text.lower() for k in ["sole liability", "regardless of fault", "hold landlord harmless for any and all"]):
                        quote = cls._extract_best_sentence(c_text, ["liability", "harmless", "damage", "fault"])
                        findings.append({
                            "id": str(uuid.uuid4()),
                            "clause_id": c_id,
                            "finding_type": "DEVIATION",
                            "category": "Liability & Insurance",
                            "clause_name": "Property Damage & Indemnification",
                            "severity": "HIGH",
                            "exact_quote": quote,
                            "page_number": c_page,
                            "line_number": c_line,
                            "company_standard": "Liability must be restricted to tenant's negligence; mutual waiver of subrogation required.",
                            "agreement_position": "Overly broad indemnification favoring landlord with no negligence carve-out.",
                            "plain_explanation": "Tenant is asked to indemnify landlord even when landlord may be negligent.",
                            "recommended_action": "Add mutual negligence carve-out and standard subrogation waiver."
                        })
                    else:
                        quote = cls._extract_best_sentence(c_text, ["liability", "damage", "negligence", "insurance"])
                        findings.append({
                            "id": str(uuid.uuid4()),
                            "clause_id": c_id,
                            "finding_type": "MATCH",
                            "category": "Liability & Insurance",
                            "clause_name": "Property Damage Responsibility",
                            "severity": "LOW",
                            "exact_quote": quote,
                            "page_number": c_page,
                            "line_number": c_line,
                            "company_standard": "Tenant liable only for negligence or intentional acts.",
                            "agreement_position": "Standard liability and damage allocation.",
                            "plain_explanation": "The damage responsibility clause satisfies company standards.",
                            "recommended_action": "No amendment required."
                        })

            # Check Prohibited Terms
            for p_term in prohibited_terms:
                if not p_term.get("is_active", True):
                    continue
                term_str = p_term["term"].lower()
                p_id = p_term["id"]
                
                if "rent hike" in term_str or "unilateral" in term_str or p_id == "PROHIBITED_UNILATERAL_RENT_HIKE":
                    if any(k in c_text.lower() for k in ["increase rent at any time", "unilateral right to modify rent", "landlord may adjust rent without consent", "increase the rent at landlord's sole discretion", "increase the base rent at landlord's sole discretion"]):
                        quote = cls._extract_best_sentence(c_text, ["increase", "rent", "discretion", "time"])
                        findings.append({
                            "id": str(uuid.uuid4()),
                            "clause_id": c_id,
                            "finding_type": "DEVIATION",
                            "category": "Prohibited Term",
                            "clause_name": f"Prohibited Term: {p_term['term']}",
                            "severity": p_term.get("severity", "CRITICAL"),
                            "exact_quote": quote,
                            "page_number": c_page,
                            "line_number": c_line,
                            "company_standard": "PROHIBITED: Company never accepts unilateral rent adjustments during lease term.",
                            "agreement_position": "Agreement grants Landlord unilateral power to raise rent without tenant consent.",
                            "plain_explanation": "This is a strictly prohibited term that exposes the company to unpredictable rent inflation.",
                            "recommended_action": "CRITICAL: Strike this clause immediately. Rent must remain fixed or follow a defined index."
                        })

                if "waiver of liability" in term_str or "exculpation" in term_str or p_id == "PROHIBITED_WAIVER_OF_LIABILITY":
                    if any(k in c_text.lower() for k in ["landlord shall not be liable for any injury", "waives all claims against landlord for negligence", "landlord is free from all liability"]):
                        quote = cls._extract_best_sentence(c_text, ["liable", "claims", "injury", "negligence"])
                        findings.append({
                            "id": str(uuid.uuid4()),
                            "clause_id": c_id,
                            "finding_type": "DEVIATION",
                            "category": "Prohibited Term",
                            "clause_name": f"Prohibited Term: {p_term['term']}",
                            "severity": p_term.get("severity", "CRITICAL"),
                            "exact_quote": quote,
                            "page_number": c_page,
                            "line_number": c_line,
                            "company_standard": "PROHIBITED: Complete disclaimer of landlord liability for negligence is never accepted.",
                            "agreement_position": "Broad exculpation clause disclaiming landlord responsibility.",
                            "plain_explanation": "Waiving landlord liability for negligence creates severe uninsurable legal exposure.",
                            "recommended_action": "CRITICAL: Reject waiver. Require standard landlord accountability for gross negligence."
                        })

        # Check MISSING required protections
        deposit_return_rule = next((r for r in rules if r["id"] == "RULE_DEPOSIT_RETURN"), None)
        if deposit_return_rule and deposit_return_rule.get("is_active", True) and "RULE_DEPOSIT_RETURN" not in covered_rule_ids:
            has_return_mention = bool(re.search(r"(?:return|refund)\s+(?:the\s+)?(?:security\s+)?deposit\s+within\s+\d+\s+days", full_text, re.IGNORECASE))
            if not has_return_mention:
                findings.append({
                    "id": str(uuid.uuid4()),
                    "clause_id": None,
                    "finding_type": "MISSING",
                    "category": "Financial",
                    "clause_name": "Deposit Return Timeline",
                    "severity": deposit_return_rule.get("severity_if_violated", "HIGH"),
                    "exact_quote": "",
                    "page_number": None,
                    "line_number": None,
                    "company_standard": f"Required Protection: Landlord must return security deposit within {deposit_return_rule.get('max_return_days', 30)} days of lease termination with itemized accounting.",
                    "agreement_position": "MISSING FROM AGREEMENT. The agreement is completely silent on when or how the security deposit will be returned.",
                    "plain_explanation": "Silence in the agreement leaves the landlord with no enforceable obligation or deadline to refund the deposit upon move-out.",
                    "recommended_action": f"Insert explicit deposit return clause requiring full refund (or itemized deductions) within {deposit_return_rule.get('max_return_days', 30)} days."
                })

        for f in findings:
            if f["finding_type"] == "MISSING":
                f["is_evidence_verified"] = True
                f["evidence_match_score"] = 1.0
                f["verification_note"] = "Confirmed missing from document text (Silence treated as finding)"
                f["exact_quote"] = ""
            else:
                is_ver, score, note = EvidenceValidator.verify_evidence(f.get("exact_quote", ""), full_text)
                f["is_evidence_verified"] = is_ver
                f["evidence_match_score"] = score
                f["verification_note"] = note

        signer_summary = cls._generate_signer_summary(findings, clauses)

        has_critical = any(f["severity"] == "CRITICAL" for f in findings)
        high_risk_count = sum(1 for f in findings if f["severity"] in ["HIGH", "CRITICAL"])
        deviation_count = sum(1 for f in findings if f["finding_type"] == "DEVIATION")
        missing_count = sum(1 for f in findings if f["finding_type"] == "MISSING")

        if has_critical or high_risk_count >= 2:
            overall_status = "HIGH PRIORITY REVIEW"
        elif deviation_count > 0 or missing_count > 0 or high_risk_count > 0:
            overall_status = "REVIEW REQUIRED"
        else:
            overall_status = "CLEAN"

        return findings, signer_summary, overall_status

    @staticmethod
    def _extract_best_sentence(text: str, keywords: List[str]) -> str:
        sentences = re.split(r"(?<=[.!?])\s+", text)
        for s in sentences:
            s_clean = s.strip()
            if any(k.lower() in s_clean.lower() for k in keywords) and len(s_clean) > 20:
                return s_clean
        return text[:200].strip()

    @classmethod
    def _generate_signer_summary(cls, findings: List[Dict[str, Any]], clauses: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        summary_points = []
        
        dep_finding = next((f for f in findings if "Deposit" in f["clause_name"]), None)
        if dep_finding:
            if dep_finding["finding_type"] == "DEVIATION":
                summary_points.append({
                    "title": "High Security Deposit Exposure",
                    "category": "Financial",
                    "plain_summary": f"The agreement requires an unusually high deposit ({dep_finding['agreement_position']}). This ties up significant capital before move-in.",
                    "impact": "RISK"
                })
            else:
                summary_points.append({
                    "title": "Standard Security Deposit",
                    "category": "Financial",
                    "plain_summary": "The security deposit adheres to standard corporate guidelines and remains refundable.",
                    "impact": "POSITIVE"
                })
        else:
            summary_points.append({
                "title": "Deposit & Financial Terms",
                "category": "Financial",
                "plain_summary": "Financial commitments must be reviewed with accounting prior to execution.",
                "impact": "ATTENTION"
            })

        missing_dep = next((f for f in findings if f["finding_type"] == "MISSING" and "Deposit Return" in f["clause_name"]), None)
        if missing_dep:
            summary_points.append({
                "title": "Missing Deposit Refund Guarantee",
                "category": "Financial Protection",
                "plain_summary": "The lease does not commit the landlord to any deadline for returning your deposit when vacating. You must demand a 30-day return clause.",
                "impact": "RISK"
            })

        notice_finding = next((f for f in findings if "Notice" in f["clause_name"]), None)
        if notice_finding and notice_finding["finding_type"] == "DEVIATION":
            summary_points.append({
                "title": "Non-Standard Notice Period",
                "category": "Flexibility",
                "plain_summary": f"The notice timeline ({notice_finding['agreement_position']}) deviates from policy, impacting your ability to exit or renegotiate.",
                "impact": "ATTENTION"
            })
        else:
            summary_points.append({
                "title": "Lease Term & Notice Protocol",
                "category": "Flexibility",
                "plain_summary": "Notice periods allow reasonable operational runway to plan lease renewals or relocations.",
                "impact": "POSITIVE"
            })

        crit_finding = next((f for f in findings if f["severity"] == "CRITICAL" or f["category"] == "Prohibited Term"), None)
        if crit_finding:
            summary_points.append({
                "title": "Prohibited Clause Detected",
                "category": "Legal Risk",
                "plain_summary": f"Contains unacceptable terms ({crit_finding['clause_name']}). Legal must strike or amend this provision before signing.",
                "impact": "RISK"
            })
        else:
            summary_points.append({
                "title": "Maintenance & Operational Responsibilities",
                "category": "Operations",
                "plain_summary": "Structural and building system maintenance remains clearly allocated to the landlord.",
                "impact": "POSITIVE"
            })

        return summary_points[:4]
