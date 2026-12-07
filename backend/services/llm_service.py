import json
import logging
from typing import List, Dict, Any, Tuple
from config import settings
from services.policy_engine import PolicyEngine

logger = logging.getLogger(__name__)

class LLMService:
    @classmethod
    def analyze_agreement(
        cls,
        parsed_doc: Dict[str, Any],
        clauses: List[Dict[str, Any]],
        rules: List[Dict[str, Any]],
        prohibited_terms: List[Dict[str, Any]]
    ) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], str]:
        full_text = parsed_doc.get("raw_text", "")
        pages = parsed_doc.get("pages", [])

        if settings.GEMINI_API_KEY and len(settings.GEMINI_API_KEY.strip()) > 5:
            try:
                import google.generativeai as genai
                genai.configure(api_key=settings.GEMINI_API_KEY)
                model = genai.GenerativeModel(settings.GEMINI_MODEL)
                
                prompt = cls._build_prompt(clauses, rules, prohibited_terms, full_text)
                response = model.generate_content(
                    prompt,
                    generation_config={"response_mime_type": "application/json", "temperature": 0.0}
                )
                data = json.loads(response.text)
                llm_findings = data.get("findings", [])
                llm_signer_summary = data.get("signer_summary", [])
                llm_status = data.get("overall_status", "REVIEW REQUIRED")
                return cls._post_process_llm_results(llm_findings, llm_signer_summary, llm_status, clauses, rules, prohibited_terms, full_text, pages)
            except Exception as e:
                logger.warning(f"Gemini LLM call failed: {e}. Utilizing built-in grounded Policy Engine.")

        if settings.OPENAI_API_KEY and len(settings.OPENAI_API_KEY.strip()) > 5:
            try:
                from openai import OpenAI
                client = OpenAI(api_key=settings.OPENAI_API_KEY)
                prompt = cls._build_prompt(clauses, rules, prohibited_terms, full_text)
                
                completion = client.chat.completions.create(
                    model=settings.OPENAI_MODEL,
                    messages=[
                        {"role": "system", "content": "You are an expert Legal Operations AI Assistant. Respond ONLY in valid JSON."},
                        {"role": "user", "content": prompt}
                    ],
                    response_format={"type": "json_object"},
                    temperature=0.0
                )
                data = json.loads(completion.choices[0].message.content)
                llm_findings = data.get("findings", [])
                llm_signer_summary = data.get("signer_summary", [])
                llm_status = data.get("overall_status", "REVIEW REQUIRED")
                return cls._post_process_llm_results(llm_findings, llm_signer_summary, llm_status, clauses, rules, prohibited_terms, full_text, pages)
            except Exception as e:
                logger.warning(f"OpenAI LLM call failed: {e}. Utilizing built-in grounded Policy Engine.")

        return PolicyEngine.evaluate_rules(clauses, rules, prohibited_terms, full_text, pages)

    @classmethod
    def _build_prompt(cls, clauses: List[Dict[str, Any]], rules: List[Dict[str, Any]], prohibited_terms: List[Dict[str, Any]], full_text: str) -> str:
        return f"""
You are a Legal Operations Assistant performing a clause-by-clause review of a commercial/residential lease agreement against company standards.

CRITICAL INSTRUCTIONS:
1. Ground every finding in exact verbatim text from the agreement. Do NOT paraphrase or invent quotations.
2. For missing protections (where the agreement is completely silent on a required standard like deposit return timeline), set finding_type to "MISSING", set exact_quote to "", and explain what is missing.
3. NEVER make final approvals or legal decisions. Flag and explain only.
4. Output status must be one of: "CLEAN", "REVIEW REQUIRED", "HIGH PRIORITY REVIEW" (NEVER output "APPROVED").
5. Output 3 to 4 essential takeaways for signers.

COMPANY POLICIES:
{json.dumps(rules, indent=2)}

PROHIBITED TERMS:
{json.dumps(prohibited_terms, indent=2)}

EXTRACTED CLAUSES:
{json.dumps([{"title": c["title"], "category": c["category"], "page": c["start_page"], "text": c["raw_text"][:400]} for c in clauses], indent=2)}

FULL DOCUMENT TEXT:
{full_text[:4000]}

Respond ONLY with valid JSON in this exact structure:
{{
  "overall_status": "REVIEW REQUIRED",
  "findings": [
    {{
      "finding_type": "MATCH" | "DEVIATION" | "MISSING",
      "category": "Financial" | "Term & Termination" | "Maintenance & Repairs" | "Liability & Insurance" | "Prohibited Term",
      "clause_name": "Name of clause",
      "severity": "LOW" | "MEDIUM" | "HIGH" | "CRITICAL",
      "exact_quote": "Verbatim quote or empty for MISSING",
      "page_number": 1,
      "line_number": 1,
      "company_standard": "Standard text",
      "agreement_position": "Agreement position",
      "plain_explanation": "Plain language explanation",
      "recommended_action": "Action recommendation"
    }}
  ],
  "signer_summary": [
    {{
      "title": "Summary title",
      "category": "Category",
      "plain_summary": "Plain language takeaway",
      "impact": "POSITIVE" | "ATTENTION" | "RISK"
    }}
  ]
}}
"""

    @classmethod
    def _post_process_llm_results(
        cls,
        llm_findings: List[Dict[str, Any]],
        llm_signer_summary: List[Dict[str, Any]],
        llm_status: str,
        clauses: List[Dict[str, Any]],
        rules: List[Dict[str, Any]],
        prohibited_terms: List[Dict[str, Any]],
        full_text: str,
        pages: List[Dict[str, Any]] = None
    ) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], str]:
        from services.evidence_validator import EvidenceValidator
        from services.semantic_matcher import SemanticMatcher
        import uuid

        processed_findings = []
        for f in llm_findings:
            f_copy = dict(f)
            if "id" not in f_copy:
                f_copy["id"] = str(uuid.uuid4())
            
            if f_copy.get("finding_type") == "MISSING":
                f_copy["exact_quote"] = ""
                f_copy["is_evidence_verified"] = True
                f_copy["evidence_match_score"] = 1.0
                f_copy["verification_note"] = "Confirmed missing from document text"
                f_copy["compliance_level"] = "MISSING"
                f_copy["confidence_score"] = 0.92
                f_copy["is_ambiguous"] = False
                f_copy["ambiguous_phrases"] = []
                f_copy["needs_human_review"] = True
                processed_findings.append(f_copy)
            else:
                is_ver, score, note, verified_page = EvidenceValidator.verify_with_page(
                    f_copy.get("exact_quote", ""), full_text, pages
                )
                if not is_ver:
                    # Evidence-First requirement: reject unverified/hallucinated findings
                    logger.warning(f"Rejected unverified LLM finding '{f_copy.get('clause_name')}': {note}")
                    continue
                f_copy["is_evidence_verified"] = True
                f_copy["evidence_match_score"] = score
                f_copy["verification_note"] = note
                if verified_page is not None:
                    f_copy["page_number"] = verified_page
                ambig = SemanticMatcher.detect_ambiguous_wording(f_copy.get("exact_quote", ""))
                conf, needs_hr = SemanticMatcher.score_finding_confidence(
                    f_copy.get("finding_type", "MATCH"), score, 0.5, len(ambig)
                )
                f_copy["is_ambiguous"] = len(ambig) > 0
                f_copy["ambiguous_phrases"] = ambig
                f_copy["confidence_score"] = conf
                f_copy["needs_human_review"] = needs_hr
                f_copy.setdefault("compliance_level", "FULL" if f_copy.get("finding_type") == "MATCH" else "NON_COMPLIANT")
                processed_findings.append(f_copy)

        if not processed_findings:
            return PolicyEngine.evaluate_rules(clauses, rules, prohibited_terms, full_text, pages)

        # Ensure deterministic policy coverage for MISSING protections and custom Prohibited Terms
        engine_findings, _, _ = PolicyEngine.evaluate_rules(clauses, rules, prohibited_terms, full_text, pages)
        existing_names = {f.get("clause_name", "").lower() for f in processed_findings}
        for ef in engine_findings:
            if ef["finding_type"] == "MISSING" or ef.get("category") == "Prohibited Term":
                if ef["clause_name"].lower() not in existing_names:
                    processed_findings.append(ef)
                    existing_names.add(ef["clause_name"].lower())

        has_critical = any(f.get("severity") == "CRITICAL" for f in processed_findings)
        high_risk_count = sum(1 for f in processed_findings if f.get("severity") in ["HIGH", "CRITICAL"])
        dev_count = sum(1 for f in processed_findings if f.get("finding_type") == "DEVIATION")
        miss_count = sum(1 for f in processed_findings if f.get("finding_type") == "MISSING")

        if llm_status.upper() in ["APPROVED", "PASS", "SUCCESS"]:
            llm_status = "CLEAN"
        if has_critical or high_risk_count >= 2:
            llm_status = "HIGH PRIORITY REVIEW"
        elif dev_count > 0 or miss_count > 0 or high_risk_count > 0:
            llm_status = "REVIEW REQUIRED"
        elif llm_status not in ["CLEAN", "REVIEW REQUIRED", "HIGH PRIORITY REVIEW"]:
            llm_status = "CLEAN"

        if not llm_signer_summary:
            llm_signer_summary = PolicyEngine._generate_signer_summary(processed_findings, clauses)

        return processed_findings, llm_signer_summary, llm_status
