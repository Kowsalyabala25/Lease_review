import re
from typing import List, Dict, Any, Tuple
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


class SemanticMatcher:
    """
    Lightweight, explainable NLP helper using TF-IDF cosine similarity and legal
    pattern cues for semantic clause matching, partial compliance, and ambiguity detection.
    """

    # Canonical policy prototypes for semantic retrieval when headings/terms vary
    POLICY_PROTOTYPES = {
        "RULE_SEC_DEPOSIT": "security deposit earnest money damage surety retainer months base rent refundable deposit",
        "RULE_NOTICE_PERIOD": "written notice period prior termination non-renewal expiration vacate cessation notice days",
        "RULE_DEPOSIT_RETURN": "return refund security deposit itemized accounting deductions days after termination vacating",
        "RULE_MAINTENANCE": "landlord tenant maintenance repairs structural roof foundation hvac plumbing electrical upkeep",
        "RULE_TERMINATION_CONDITIONS": "default breach cure period early termination opportunity to cure written notice termination rights",
        "RULE_PROPERTY_DAMAGE": "property damage indemnification liability negligence willful misconduct mutual waiver of subrogation",
    }

    AMBIGUOUS_PHRASES = [
        ("reasonable time", "Does not define a concrete number of calendar/business days."),
        ("as soon as practicable", "Open-ended timeline with no enforceable deadline."),
        ("sole discretion", "Grants unilateral decision power without objective criteria."),
        ("from time to time", "Permits unpredictable recurring changes without clear limits."),
        ("as landlord deems appropriate", "Subjective standard heavily favoring landlord."),
        ("satisfactory to landlord", "Lacks objective completion or condition standards."),
        ("promptly", "Vague timeframe; legal ops prefers an explicit day count."),
        ("etc.", "Open-ended list creates unquantified obligations."),
        ("best efforts", "Unclear performance threshold compared to commercially reasonable efforts."),
    ]

    PARTIAL_COMPLIANCE_CUES = {
        "RULE_SEC_DEPOSIT": [
            "non-refundable",
            "administrative fee deducted",
            "forfeited automatically",
            "without itemized",
        ],
        "RULE_MAINTENANCE": [
            "tenant responsible for all repairs",
            "as-is condition",
            "hvac maintenance at tenant expense",
        ],
        "RULE_DEPOSIT_RETURN": [
            "subject to administrative processing",
            "as soon as practicable",
        ],
        "RULE_TERMINATION_CONDITIONS": [
            "immediate termination",
            "without notice of default",
        ],
    }

    @classmethod
    def match_clause_to_policy(cls, clause_title: str, clause_text: str) -> Tuple[str, float]:
        """
        Return (best_rule_id, cosine_similarity_score) using TF-IDF n-gram matching
        between the clause text and canonical policy prototypes.
        """
        query = f"{clause_title} {clause_text}".strip().lower()
        if not query:
            return "", 0.0

        rule_ids = list(cls.POLICY_PROTOTYPES.keys())
        corpus = [cls.POLICY_PROTOTYPES[rid] for rid in rule_ids] + [query]

        try:
            vectorizer = TfidfVectorizer(ngram_range=(1, 2), stop_words="english")
            tfidf = vectorizer.fit_transform(corpus)
            sims = cosine_similarity(tfidf[-1:], tfidf[:-1]).flatten()
            best_idx = int(sims.argmax())
            return rule_ids[best_idx], round(float(sims[best_idx]), 3)
        except ValueError:
            return "", 0.0

    @classmethod
    def detect_ambiguous_wording(cls, text: str) -> List[Dict[str, str]]:
        """Detect vague or subjective legal wording that warrants human review."""
        text_lower = text.lower()
        detected: List[Dict[str, str]] = []
        for phrase, reason in cls.AMBIGUOUS_PHRASES:
            if re.search(rf"\b{re.escape(phrase)}\b", text_lower) or (phrase.endswith(".") and phrase in text_lower):
                detected.append({"phrase": phrase, "reason": reason})
        return detected

    @classmethod
    def detect_partial_compliance(cls, rule_id: str, text: str) -> List[str]:
        """Detect sub-clauses that partially undermine an otherwise compliant clause."""
        text_lower = text.lower()
        cues = cls.PARTIAL_COMPLIANCE_CUES.get(rule_id, [])
        return [cue for cue in cues if cue in text_lower]

    @classmethod
    def score_finding_confidence(
        cls,
        finding_type: str,
        evidence_score: float,
        semantic_sim: float,
        ambiguous_count: int,
        has_numeric_match: bool = True,
    ) -> Tuple[float, bool]:
        """
        Compute calibrated confidence score (0.0-1.0) and whether confidence-based
        human review should be explicitly flagged.
        """
        if finding_type == "MISSING":
            # High confidence when silence was checked across full text
            return 0.92, True

        base = 0.55 * evidence_score + 0.30 * min(1.0, semantic_sim * 2.2 + 0.25) + (0.15 if has_numeric_match else 0.0)
        penalty = min(0.28, ambiguous_count * 0.10)
        confidence = round(max(0.1, min(0.99, base - penalty)), 2)
        needs_human = confidence < 0.78 or ambiguous_count > 0 or finding_type != "MATCH"
        return confidence, needs_human

    @classmethod
    def retrieve_relevant_clauses(
        cls,
        question: str,
        clauses: List[Dict[str, Any]],
        top_k: int = 3
    ) -> List[Tuple[Dict[str, Any], float]]:
        """Rank clauses by TF-IDF + keyword overlap for grounded Lease Q&A."""
        if not question.strip() or not clauses:
            return []

        docs = [f"{c.get('title', '')} {c.get('raw_text', '')}" for c in clauses]
        try:
            vectorizer = TfidfVectorizer(ngram_range=(1, 2), stop_words="english")
            tfidf = vectorizer.fit_transform(docs + [question])
            sims = cosine_similarity(tfidf[-1:], tfidf[:-1]).flatten()
        except ValueError:
            sims = [0.0] * len(clauses)

        stop_words = {
            "what", "when", "where", "which", "who", "whom", "whose", "why", "how",
            "the", "and", "for", "this", "that", "with", "from", "are", "does",
            "can", "will", "there", "about", "any", "into", "must", "shall", "should"
        }
        q_tokens = {
            w for w in re.findall(r"[a-z0-9]+", question.lower())
            if len(w) >= 3 and w not in stop_words
        }
        if not q_tokens:
            return []
        scored: List[Tuple[Dict[str, Any], float]] = []
        for idx, clause in enumerate(clauses):
            c_lower = docs[idx].lower()
            overlap = sum(1 for t in q_tokens if t in c_lower) / len(q_tokens)
            combined = round(0.65 * float(sims[idx]) + 0.35 * overlap, 3)
            if combined >= 0.12 and (overlap > 0 or float(sims[idx]) >= 0.12):
                scored.append((clause, combined))

        scored.sort(key=lambda x: x[1], reverse=True)
        return scored[:top_k]
