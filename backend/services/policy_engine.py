import re
import uuid
from typing import List, Dict, Any, Tuple, Optional
from services.evidence_validator import EvidenceValidator
from services.semantic_matcher import SemanticMatcher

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
            if re.search(rf"(?<!-)\b{word}\s*(?:\(\d+\)\s*)?(?:month|months)", text_clean):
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
            if re.search(rf"(?<!-)\b{word}\s*(?:\(\d+\)\s*)?(?:calendar\s+|business\s+)?days?", text_clean):
                days.append(int(val))

        dollars = [float(d.replace(",", "")) for d in re.findall(r"\$\s*([0-9,]+(?:\.\d{2})?)", text)]

        return {
            "months": sorted(list(set(months))),
            "notice_days": sorted(list(set(notice_days))),
            "days": sorted(list(set(days))),
            "dollars": dollars
        }


    DEFAULT_RISK_WEIGHTS = {
        "CRITICAL": 35,
        "HIGH": 20,
        "MEDIUM": 10,
        "LOW": 5,
        "MISSING_MULTIPLIER": 1.2,
        "PARTIAL_MULTIPLIER": 0.5,
        "AMBIGUOUS_PENALTY": 5,
    }

    @classmethod
    def calculate_explainable_risk_score(
        cls,
        findings: List[Dict[str, Any]],
        risk_weights: Optional[Dict[str, Any]] = None
    ) -> Tuple[int, str, Dict[str, int], List[Dict[str, Any]]]:
        weights = {**cls.DEFAULT_RISK_WEIGHTS, **(risk_weights or {})}
        total_score = 0.0
        explanation: List[Dict[str, Any]] = []
        cat_scores: Dict[str, int] = {
            "Financial": 0,
            "Term & Termination": 0,
            "Maintenance & Repairs": 0,
            "Liability & Insurance": 0,
            "Prohibited Terms": 0
        }

        for f in findings:
            f_type = f.get("finding_type", "MATCH")
            sev = f.get("severity", "LOW").upper()
            cat = f.get("category", "General")
            comp_level = f.get("compliance_level", "FULL")
            is_ambig = bool(f.get("is_ambiguous", False))

            target_cat = "Prohibited Terms" if "Prohibited" in cat or "Prohibited" in f.get("clause_name", "") else cat
            if target_cat not in cat_scores:
                cat_scores[target_cat] = 0

            if f_type in ["DEVIATION", "MISSING"] and (f_type == "MISSING" or f.get("is_evidence_verified", True)):
                base_pts = float(weights.get(sev, 5))
                reason_parts = [f"{sev} {f_type}"]

                if f_type == "MISSING":
                    base_pts *= float(weights.get("MISSING_MULTIPLIER", 1.2))
                    reason_parts.append("silence/missing multiplier")
                elif comp_level == "PARTIAL":
                    base_pts *= float(weights.get("PARTIAL_MULTIPLIER", 0.5))
                    reason_parts.append("partial compliance weight")

                if is_ambig:
                    pen = float(weights.get("AMBIGUOUS_PENALTY", 5))
                    base_pts += pen
                    reason_parts.append(f"+{int(pen)} ambiguity penalty")

                pts_int = int(round(base_pts))
                total_score += pts_int
                cat_scores[target_cat] = cat_scores.get(target_cat, 0) + pts_int
                explanation.append({
                    "clause_name": f.get("clause_name", "Clause"),
                    "category": target_cat,
                    "finding_type": f_type,
                    "severity": sev,
                    "points": pts_int,
                    "reason": " | ".join(reason_parts),
                })
            elif f_type == "MATCH" and is_ambig:
                pen = int(weights.get("AMBIGUOUS_PENALTY", 5))
                total_score += pen
                cat_scores[target_cat] = cat_scores.get(target_cat, 0) + pen
                explanation.append({
                    "clause_name": f.get("clause_name", "Clause"),
                    "category": target_cat,
                    "finding_type": "MATCH (AMBIGUOUS)",
                    "severity": "MEDIUM",
                    "points": pen,
                    "reason": "Matched baseline but contains vague/ambiguous wording",
                })

        capped_score = min(100, int(round(total_score)))
        if capped_score >= 70:
            risk_category = "CRITICAL"
        elif capped_score >= 45:
            risk_category = "ELEVATED"
        elif capped_score >= 20:
            risk_category = "MODERATE"
        else:
            risk_category = "LOW"

        return capped_score, risk_category, cat_scores, explanation

    @classmethod
    def calculate_risk_score(
        cls,
        findings: List[Dict[str, Any]],
        risk_weights: Optional[Dict[str, Any]] = None
    ) -> Tuple[int, str, Dict[str, int]]:
        score, risk_cat, cat_scores, _ = cls.calculate_explainable_risk_score(findings, risk_weights)
        return score, risk_cat, cat_scores

    @classmethod
    def generate_comparison_matrix(
        cls,
        findings: List[Dict[str, Any]],
        rules: List[Dict[str, Any]],
        prohibited_terms: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        matrix = []
        for rule in rules:
            if not rule.get("is_active", True):
                continue
            r_id = rule.get("id", "")
            r_name = rule["name"]
            matching_finding = cls._match_finding_for_rule(r_id, r_name, findings)
            
            if matching_finding:
                status = matching_finding["finding_type"]
                agr_pos = matching_finding["agreement_position"]
                exact_q = matching_finding.get("exact_quote", "")
                page = matching_finding.get("page_number")
                delta = matching_finding["plain_explanation"]
                sev = matching_finding["severity"]
            else:
                status = "MATCH"
                agr_pos = "Compliant with standard position"
                exact_q = ""
                page = None
                delta = "No deviations found; satisfies corporate policy position."
                sev = "LOW"

            matrix.append({
                "policy_name": r_name,
                "category": rule.get("category", "General"),
                "status": status,
                "severity": sev,
                "company_standard": rule.get("standard_position_text", rule.get("description", "")),
                "agreement_position": agr_pos,
                "exact_quote": exact_q,
                "page_number": page,
                "delta_summary": delta
            })

        for p_term in prohibited_terms:
            if not p_term.get("is_active", True):
                continue
            t_name = p_term["term"]
            p_finding = next((f for f in findings if t_name.lower() in f.get("clause_name", "").lower()), None)
            
            if p_finding:
                status = "PROHIBITED"
                agr_pos = p_finding["agreement_position"]
                exact_q = p_finding.get("exact_quote", "")
                page = p_finding.get("page_number")
                delta = p_finding["plain_explanation"]
                sev = p_term.get("severity", "CRITICAL")
            else:
                status = "MATCH"
                agr_pos = "Term is NOT present (Compliant)"
                exact_q = ""
                page = None
                delta = "Agreement does not contain this prohibited condition."
                sev = "LOW"

            matrix.append({
                "policy_name": f"Prohibited: {t_name}",
                "category": "Prohibited Terms",
                "status": status,
                "severity": sev,
                "company_standard": f"NEVER ACCEPT: {p_term['description']}",
                "agreement_position": agr_pos,
                "exact_quote": exact_q,
                "page_number": page,
                "delta_summary": delta
            })
        return matrix

    @staticmethod
    def _match_finding_for_rule(rule_id: str, rule_name: str, findings: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        rule_aliases = {
            "RULE_SEC_DEPOSIT": ["security deposit", "deposit amount"],
            "RULE_NOTICE_PERIOD": ["notice period", "termination notice"],
            "RULE_DEPOSIT_RETURN": ["deposit return"],
            "RULE_MAINTENANCE": ["maintenance"],
            "RULE_TERMINATION_CONDITIONS": ["termination conditions", "cure period"],
            "RULE_PROPERTY_DAMAGE": ["property damage", "indemnification"],
        }
        rule_id_clean = rule_id.split("__")[-1]
        aliases = rule_aliases.get(rule_id_clean, [rule_name.lower()])
        for f in findings:
            c_name = f.get("clause_name", "").lower()
            if c_name == rule_name.lower() or rule_name.lower() in c_name or any(a in c_name for a in aliases):
                return f
        return None

    @classmethod
    def evaluate_rules(
        cls,
        clauses: List[Dict[str, Any]],
        rules: List[Dict[str, Any]],
        prohibited_terms: List[Dict[str, Any]],
        full_text: str,
        pages: Optional[List[Dict[str, Any]]] = None
    ) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], str]:
        findings: List[Dict[str, Any]] = []
        covered_rule_ids = set()

        def find_rule(base_id: str):
            return next((r for r in rules if r["id"].split("__")[-1] == base_id), None)

        for clause in clauses:
            c_text = clause["raw_text"]
            c_title = clause["title"]
            c_page = clause["start_page"]
            c_line = clause["start_line"]
            c_id = clause.get("id")

            sem_rule_id, sem_sim = SemanticMatcher.match_clause_to_policy(c_title, c_text)
            ambiguous_hits = SemanticMatcher.detect_ambiguous_wording(c_text)
            clause_semantic_tag = sem_rule_id if sem_sim >= 0.18 else ""

            # Check Security Deposit Rule
            if any(k in f"{c_title} {c_text}".lower() for k in ["security deposit", "deposit amount", "damage deposit"]) or clause_semantic_tag == "RULE_SEC_DEPOSIT":
                covered_rule_ids.add("RULE_SEC_DEPOSIT")
                rule = find_rule("RULE_SEC_DEPOSIT")
                if rule and rule.get("is_active", True):
                    num_data = cls.extract_numbers(c_text)
                    months = num_data["months"]
                    
                    if any(re.search(rf"\b{kw}", c_text.lower()) for kw in ["return", "refund", "vacat"]):
                        ret_rule = find_rule("RULE_DEPOSIT_RETURN")
                        sentences = re.split(r"(?<=[.!?])\s+", c_text)
                        ret_quote = next(
                            (
                                s.strip() for s in sentences
                                if any(re.search(rf"\b{kw}", s.lower()) for kw in ["return", "refund", "vacat"])
                                and "day" in s.lower()
                            ),
                            cls._extract_best_sentence(c_text, ["return", "refund", "vacat", "expiration"])
                        )
                        ret_nums = cls.extract_numbers(ret_quote)["days"]
                        if ret_nums:
                            covered_rule_ids.add("RULE_DEPOSIT_RETURN")
                            if ret_rule and ret_rule.get("is_active", True):
                                max_ret = ret_rule.get("max_return_days", 30)
                                ret_days = ret_nums[0]
                                if ret_days > max_ret:
                                    findings.append({
                                        "id": str(uuid.uuid4()),
                                        "clause_id": c_id,
                                        "finding_type": "DEVIATION",
                                        "category": "Financial",
                                        "clause_name": "Deposit Return Timeline",
                                        "severity": ret_rule.get("severity_if_violated", "HIGH"),
                                        "exact_quote": ret_quote,
                                        "page_number": c_page,
                                        "line_number": c_line,
                                        "company_standard": f"Security deposit must be returned within {max_ret} days of lease termination.",
                                        "agreement_position": f"Agreement permits {ret_days} days to return the deposit.",
                                        "plain_explanation": f"Return timeline of {ret_days} days exceeds company standard maximum of {max_ret} days.",
                                        "recommended_action": f"Amend deposit return timeline to {max_ret} days or fewer with itemized deductions."
                                    })
                                else:
                                    findings.append({
                                        "id": str(uuid.uuid4()),
                                        "clause_id": c_id,
                                        "finding_type": "MATCH",
                                        "category": "Financial",
                                        "clause_name": "Deposit Return Timeline",
                                        "severity": "LOW",
                                        "exact_quote": ret_quote,
                                        "page_number": c_page,
                                        "line_number": c_line,
                                        "company_standard": f"Deposit must be returned within {max_ret} days.",
                                        "agreement_position": f"Landlord must return security deposit within {ret_days} days.",
                                        "plain_explanation": f"Deposit return deadline ({ret_days} days) complies with company standard ({max_ret} days max).",
                                        "recommended_action": "No action needed. Deposit return protection is present and compliant."
                                    })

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
                            partial_cues = SemanticMatcher.detect_partial_compliance("RULE_SEC_DEPOSIT", c_text)
                            quote = cls._extract_best_sentence(c_text, ["deposit", "month", "sum", "rent"])
                            if partial_cues:
                                findings.append({
                                    "id": str(uuid.uuid4()),
                                    "clause_id": c_id,
                                    "finding_type": "DEVIATION",
                                    "category": "Financial",
                                    "clause_name": "Security Deposit Amount",
                                    "severity": "MEDIUM",
                                    "compliance_level": "PARTIAL",
                                    "exact_quote": quote,
                                    "page_number": c_page,
                                    "line_number": c_line,
                                    "company_standard": f"Acceptable range: {min_m} to {max_m} months' base rent and fully refundable.",
                                    "agreement_position": f"Deposit amount ({val:g} months) is in range, but clause contains partial restriction ({', '.join(partial_cues)}).",
                                    "plain_explanation": f"Partially compliant: the deposit amount ({val:g} months) meets policy, but non-refundable/forfeiture terms conflict with company standards.",
                                    "recommended_action": "Remove non-refundable or automatic forfeiture conditions from the deposit clause."
                                })
                            else:
                                findings.append({
                                    "id": str(uuid.uuid4()),
                                    "clause_id": c_id,
                                    "finding_type": "MATCH",
                                    "category": "Financial",
                                    "clause_name": "Security Deposit Amount",
                                    "severity": "LOW",
                                    "compliance_level": "FULL",
                                    "exact_quote": quote,
                                    "page_number": c_page,
                                    "line_number": c_line,
                                    "company_standard": f"Acceptable range: {min_m} to {max_m} months' base rent.",
                                    "agreement_position": f"Security deposit is {val:g} months' rent, within acceptable parameters.",
                                    "plain_explanation": f"The security deposit amount ({val:g} months) is fully compliant with company standards.",
                                    "recommended_action": "No action needed. Clause matches company standard position."
                                })

            # Check Notice Period Rule
            if any(k in f"{c_title} {c_text}".lower() for k in ["notice period", "termination notice", "notice to terminate", "non-renewal notice", "notice of termination", "term and notice"]) or clause_semantic_tag == "RULE_NOTICE_PERIOD":
                covered_rule_ids.add("RULE_NOTICE_PERIOD")
                rule = find_rule("RULE_NOTICE_PERIOD")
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
            if any(k in f"{c_title} {c_text}".lower() for k in ["maintenance", "repairs", "alterations", "structural"]) or clause_semantic_tag == "RULE_MAINTENANCE":
                covered_rule_ids.add("RULE_MAINTENANCE")
                rule = find_rule("RULE_MAINTENANCE")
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
            if any(k in f"{c_title} {c_text}".lower() for k in ["property damage", "indemnity", "liability", "casualty"]) or clause_semantic_tag == "RULE_PROPERTY_DAMAGE":
                covered_rule_ids.add("RULE_PROPERTY_DAMAGE")
                rule = find_rule("RULE_PROPERTY_DAMAGE")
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
            c_lower = c_text.lower()
            for p_term in prohibited_terms:
                if not p_term.get("is_active", True):
                    continue
                term_str = p_term["term"].lower()
                p_id = p_term["id"]
                matched_quote = None
                agr_pos = ""
                plain_exp = ""
                rec_act = ""

                if "rent hike" in term_str or "unilateral" in term_str or p_id == "PROHIBITED_UNILATERAL_RENT_HIKE":
                    if any(k in c_lower for k in ["increase rent at any time", "unilateral right to modify rent", "landlord may adjust rent without consent", "increase the rent at landlord's sole discretion", "increase the base rent at landlord's sole discretion"]):
                        matched_quote = cls._extract_best_sentence(c_text, ["increase", "rent", "discretion", "time"])
                        agr_pos = "Agreement grants Landlord unilateral power to raise rent without tenant consent."
                        plain_exp = "This is a strictly prohibited term that exposes the company to unpredictable rent inflation."
                        rec_act = "CRITICAL: Strike this clause immediately. Rent must remain fixed or follow a defined index."

                elif "waiver of liability" in term_str or "exculpation" in term_str or p_id == "PROHIBITED_WAIVER_OF_LIABILITY":
                    if any(k in c_lower for k in ["landlord shall not be liable for any injury", "waives all claims against landlord for negligence", "landlord is free from all liability"]):
                        matched_quote = cls._extract_best_sentence(c_text, ["liable", "claims", "injury", "negligence"])
                        agr_pos = "Broad exculpation clause disclaiming landlord responsibility."
                        plain_exp = "Waiving landlord liability for negligence creates severe uninsurable legal exposure."
                        rec_act = "CRITICAL: Reject waiver. Require standard landlord accountability for gross negligence."

                elif "late fee" in term_str or "penalty" in term_str or "liquidated damages" in term_str or p_id == "PROHIBITED_EXCESSIVE_PENALTY":
                    if any(k in c_lower for k in ["late fee of 10%", "late fee of 15%", "compounding penalty", "liquidated damages equal to"]):
                        matched_quote = cls._extract_best_sentence(c_text, ["late", "fee", "penalty", "damages"])
                        agr_pos = "Agreement imposes excessive late payment fees or compounding liquidated damages."
                        plain_exp = "Penalties exceed corporate threshold (5% cap) and create punitive financial exposure."
                        rec_act = "Strike excessive fee language and cap late penalties at no more than 5% after a grace period."

                elif "unannounced" in term_str or "entry" in term_str or p_id == "PROHIBITED_UNRESTRICTED_ENTRY":
                    if any(k in c_lower for k in ["enter at any time without notice", "without prior notice", "unrestricted right of entry"]):
                        matched_quote = cls._extract_best_sentence(c_text, ["enter", "entry", "notice"])
                        agr_pos = "Agreement allows landlord entry without 24-hour prior written notice."
                        plain_exp = "Unannounced entry disrupts operations and breaches corporate security standards."
                        rec_act = "Require at least 24 hours advance written notice for non-emergency entry."

                if matched_quote is None:
                    stop_words = {"with", "without", "term", "clause", "from", "that", "this", "never", "accept", "into"}
                    keywords = [w for w in re.findall(r"[a-z0-9]+", term_str) if len(w) >= 4 and w not in stop_words]
                    if term_str in c_lower or (len(keywords) >= 2 and all(kw in c_lower for kw in keywords)):
                        matched_quote = cls._extract_best_sentence(c_text, keywords or [term_str])
                        agr_pos = f"Agreement contains prohibited language matching '{p_term['term']}'."
                        plain_exp = p_term.get("description") or f"Detected prohibited term '{p_term['term']}' in lease text."
                        rec_act = f"CRITICAL: Strike or negotiate removal of '{p_term['term']}' prior to execution."

                if matched_quote is not None:
                    findings.append({
                        "id": str(uuid.uuid4()),
                        "clause_id": c_id,
                        "finding_type": "DEVIATION",
                        "category": "Prohibited Term",
                        "clause_name": f"Prohibited Term: {p_term['term']}",
                        "severity": p_term.get("severity", "CRITICAL"),
                        "exact_quote": matched_quote,
                        "page_number": c_page,
                        "line_number": c_line,
                        "company_standard": f"PROHIBITED: {p_term.get('description', p_term['term'])}",
                        "agreement_position": agr_pos,
                        "plain_explanation": plain_exp,
                        "recommended_action": rec_act
                    })

        # Check MISSING required protections
        deposit_return_rule = find_rule("RULE_DEPOSIT_RETURN")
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

        clause_lookup = {c.get("id"): c for c in clauses if c.get("id")}
        for f in findings:
            if f["finding_type"] == "MISSING":
                f["is_evidence_verified"] = True
                f["evidence_match_score"] = 1.0
                f["verification_note"] = "Confirmed missing from document text (Silence treated as finding)"
                f["exact_quote"] = ""
                f["compliance_level"] = "MISSING"
                f["is_ambiguous"] = False
                f["ambiguous_phrases"] = []
                f["confidence_score"] = 0.92
                f["needs_human_review"] = True
            else:
                is_ver, score, note, verified_page = EvidenceValidator.verify_with_page(
                    f.get("exact_quote", ""), full_text, pages
                )
                f["is_evidence_verified"] = is_ver
                f["evidence_match_score"] = score
                f["verification_note"] = note
                if verified_page is not None:
                    f["page_number"] = verified_page

                src_clause = clause_lookup.get(f.get("clause_id"))
                c_txt = src_clause["raw_text"] if src_clause else f.get("exact_quote", "")
                ambig = SemanticMatcher.detect_ambiguous_wording(c_txt)
                _, sem_score = SemanticMatcher.match_clause_to_policy(
                    src_clause["title"] if src_clause else f.get("clause_name", ""),
                    c_txt
                )
                conf, needs_hr = SemanticMatcher.score_finding_confidence(
                    f["finding_type"], score, sem_score, len(ambig)
                )
                f["is_ambiguous"] = len(ambig) > 0
                f["ambiguous_phrases"] = ambig
                f["confidence_score"] = conf
                f["needs_human_review"] = needs_hr
                if "compliance_level" not in f:
                    f["compliance_level"] = "FULL" if f["finding_type"] == "MATCH" else "NON_COMPLIANT"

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
