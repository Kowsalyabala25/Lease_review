import json
import logging
from typing import List, Dict, Any
from config import settings
from services.semantic_matcher import SemanticMatcher
from services.evidence_validator import EvidenceValidator

logger = logging.getLogger(__name__)


class LeaseQAService:
    """
    Answers user questions strictly from the uploaded lease clauses and returns
    evidence-verified verbatim quotes with exact page references.
    """

    @classmethod
    def answer_question(
        cls,
        question: str,
        clauses: List[Dict[str, Any]],
        full_text: str,
        pages: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        top_matches = SemanticMatcher.retrieve_relevant_clauses(question, clauses, top_k=3)
        if not top_matches:
            return {
                "question": question,
                "answer": (
                    "No relevant clause addressing this question was found in the uploaded lease agreement. "
                    "Silence in the agreement should be verified manually by a human legal reviewer."
                ),
                "citations": [],
                "confidence": 0.0,
                "grounded": True,
            }

        citations = []
        for clause, score in top_matches:
            raw = clause.get("raw_text", "").strip()
            # Pick first informative sentence (excluding bare section heading if multi-line)
            lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]
            body = " ".join(lines[1:]) if len(lines) > 1 else raw
            quote = body[:260].strip() if body else raw[:260].strip()

            is_ver, ev_score, _, verified_page = EvidenceValidator.verify_with_page(
                quote, full_text, pages
            )
            if is_ver and quote:
                citations.append({
                    "clause_title": clause.get("title", "Clause"),
                    "page_number": verified_page or clause.get("start_page", 1),
                    "exact_quote": quote,
                    "is_verified": True,
                    "relevance_score": round(min(1.0, score * 1.4 + 0.2), 2),
                })

        if not citations:
            return {
                "question": question,
                "answer": "Relevant sections were located, but no verbatim citation passed grounding verification.",
                "citations": [],
                "confidence": 0.2,
                "grounded": True,
            }

        # Optional live LLM synthesis strictly constrained to verified clauses
        synthesized_answer = cls._try_llm_answer(question, citations)
        if not synthesized_answer:
            lead = citations[0]
            synthesized_answer = (
                f"Based on '{lead['clause_title']}' (Page {lead['page_number']}), the lease states: "
                f"\"{lead['exact_quote']}\""
            )
            if len(citations) > 1:
                others = ", ".join(f"{c['clause_title']} (Page {c['page_number']})" for c in citations[1:])
                synthesized_answer += f" Additional related terms appear in: {others}."

        avg_conf = round(sum(c["relevance_score"] for c in citations) / len(citations), 2)
        return {
            "question": question,
            "answer": synthesized_answer,
            "citations": citations,
            "confidence": min(0.98, avg_conf),
            "grounded": True,
        }

    @staticmethod
    def _try_llm_answer(question: str, citations: List[Dict[str, Any]]) -> str:
        context = "\n\n".join(
            f"[{c['clause_title']} - Page {c['page_number']}]: \"{c['exact_quote']}\""
            for c in citations
        )
        prompt = (
            "Answer the user's lease question using ONLY the verified excerpts below. "
            "Cite page numbers explicitly. Never invent terms or give legal approval.\n\n"
            f"EXCERPTS:\n{context}\n\nQUESTION: {question}\n\nConcise plain-language answer:"
        )

        if settings.GEMINI_API_KEY and len(settings.GEMINI_API_KEY.strip()) > 5:
            try:
                import google.generativeai as genai
                genai.configure(api_key=settings.GEMINI_API_KEY)
                model = genai.GenerativeModel(settings.GEMINI_MODEL)
                resp = model.generate_content(prompt)
                if resp.text and resp.text.strip():
                    return resp.text.strip()
            except Exception as err:
                logger.warning(f"Gemini QA fallback: {err}")

        if settings.OPENAI_API_KEY and len(settings.OPENAI_API_KEY.strip()) > 5:
            try:
                from openai import OpenAI
                client = OpenAI(api_key=settings.OPENAI_API_KEY)
                resp = client.chat.completions.create(
                    model=settings.OPENAI_MODEL,
                    messages=[
                        {"role": "system", "content": "Answer strictly from provided lease excerpts with page numbers."},
                        {"role": "user", "content": prompt},
                    ],
                    temperature=0.0,
                )
                txt = resp.choices[0].message.content
                if txt and txt.strip():
                    return txt.strip()
            except Exception as err:
                logger.warning(f"OpenAI QA fallback: {err}")

        return ""
