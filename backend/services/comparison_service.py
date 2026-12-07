import difflib
import re
from typing import List, Dict, Any, Tuple


class LeaseComparisonService:
    """Compares two lease review versions at both Policy Posture and Clause Text levels."""

    @staticmethod
    def canonical_policy_key(clause_name: str) -> str:
        low = clause_name.lower()
        if "security deposit" in low:
            return "Security Deposit"
        if "deposit return" in low:
            return "Deposit Return Timeline"
        if "notice" in low:
            return "Notice Period"
        if "maintenance" in low:
            return "Maintenance Responsibility"
        if "property damage" in low or "indemnification" in low:
            return "Property Damage Responsibility"
        return clause_name

    @staticmethod
    def _normalize_clause_title(title: str) -> str:
        # Strip numbering prefixes like "SECTION 2:" or "2." so renumbered clauses match cleanly
        cleaned = re.sub(r"^(?:SECTION|CLAUSE|ARTICLE|ITEM)\s+[0-9IVXLCDM.\-]+[:\s.\-]*", "", title, flags=re.IGNORECASE)
        cleaned = re.sub(r"^[0-9]+(?:\.[0-9]+)?[:\s.\-]+", "", cleaned)
        return cleaned.strip().upper() or title.strip().upper()

    @staticmethod
    def build_word_diff(v1_text: str, v2_text: str) -> List[Dict[str, str]]:
        """Generate token-level diff segments ('equal', 'del', 'add') between two clause versions."""
        w1 = v1_text.split()
        w2 = v2_text.split()
        matcher = difflib.SequenceMatcher(None, w1, w2)
        segments: List[Dict[str, str]] = []
        for tag, i1, i2, j1, j2 in matcher.get_opcodes():
            if tag == "equal":
                segments.append({"op": "equal", "text": " ".join(w1[i1:i2])})
            elif tag == "delete":
                segments.append({"op": "del", "text": " ".join(w1[i1:i2])})
            elif tag == "insert":
                segments.append({"op": "add", "text": " ".join(w2[j1:j2])})
            elif tag == "replace":
                segments.append({"op": "del", "text": " ".join(w1[i1:i2])})
                segments.append({"op": "add", "text": " ".join(w2[j1:j2])})
        return segments

    @classmethod
    def compare_clauses(cls, v1_clauses: List[Any], v2_clauses: List[Any]) -> Tuple[List[Dict[str, Any]], int, int, int]:
        v1_map = {cls._normalize_clause_title(c.title): c for c in v1_clauses}
        v2_map = {cls._normalize_clause_title(c.title): c for c in v2_clauses}

        ordered_keys = list(v1_map.keys()) + [k for k in v2_map.keys() if k not in v1_map]
        diffs: List[Dict[str, Any]] = []
        added_count = 0
        removed_count = 0
        modified_count = 0

        for key in ordered_keys:
            c1 = v1_map.get(key)
            c2 = v2_map.get(key)
            if c1 and not c2:
                removed_count += 1
                diffs.append({
                    "clause_title": c1.title,
                    "change_type": "REMOVED",
                    "v1_text": c1.raw_text,
                    "v2_text": "",
                    "highlighted_diff": [{"op": "del", "text": c1.raw_text}],
                })
            elif c2 and not c1:
                added_count += 1
                diffs.append({
                    "clause_title": c2.title,
                    "change_type": "ADDED",
                    "v1_text": "",
                    "v2_text": c2.raw_text,
                    "highlighted_diff": [{"op": "add", "text": c2.raw_text}],
                })
            elif c1 and c2:
                if c1.raw_text.strip() == c2.raw_text.strip():
                    diffs.append({
                        "clause_title": c2.title,
                        "change_type": "UNCHANGED",
                        "v1_text": c1.raw_text,
                        "v2_text": c2.raw_text,
                        "highlighted_diff": [{"op": "equal", "text": c2.raw_text}],
                    })
                else:
                    modified_count += 1
                    diffs.append({
                        "clause_title": c2.title,
                        "change_type": "MODIFIED",
                        "v1_text": c1.raw_text,
                        "v2_text": c2.raw_text,
                        "highlighted_diff": cls.build_word_diff(c1.raw_text, c2.raw_text),
                    })

        return diffs, added_count, removed_count, modified_count
