import re
import uuid
from typing import List, Dict, Any

class ClauseSplitter:
    """Segments lease text into discrete numbered/titled clauses with line & page indices."""

    HEADER_PATTERNS = [
        re.compile(r"^(?:SECTION|CLAUSE|ARTICLE|ITEM)\s+([0-9IVXLCDM\.\-]+)[:\s\.\-]+(.+)$", re.IGNORECASE),
        re.compile(r"^([0-9]{1,2})\.\s+([A-Z][A-Za-z0-9\s,\-'\(\)/]+)$"),
        re.compile(r"^([0-9]{1,2}\.[0-9]{1,2})\s+([A-Z][A-Za-z0-9\s,\-'\(\)/]+)$"),
        re.compile(r"^([A-Z\s]{4,40}):?$"),
    ]

    CATEGORY_KEYWORDS = {
        "Financial": ["rent", "deposit", "security deposit", "payment", "late fee", "charges", "utilities"],
        "Term & Termination": ["term", "duration", "notice", "renewal", "termination", "expiration", "vacate"],
        "Maintenance & Repairs": ["maintenance", "repair", "repairs", "alteration", "condition", "hvac", "plumbing"],
        "Liability & Insurance": ["liability", "insurance", "indemnity", "indemnification", "damage", "casualty"],
        "Use & Restrictions": ["use of premises", "occupancy", "sublet", "assignment", "rules", "pets", "parking"],
        "Default & Remedies": ["default", "breach", "cure", "remedies", "governing law", "dispute", "jurisdiction"]
    }

    @classmethod
    def categorize_clause(cls, title: str, text: str) -> str:
        combined = f"{title} {text}".lower()
        for category, keywords in cls.CATEGORY_KEYWORDS.items():
            if any(kw in combined for kw in keywords):
                return category
        return "General Terms"

    @classmethod
    def split(cls, parsed_doc: Dict[str, Any]) -> List[Dict[str, Any]]:
        raw_text = parsed_doc.get("raw_text", "")
        pages = parsed_doc.get("pages", [])
        
        line_page_map = {}
        all_lines: List[str] = []
        curr_line = 1
        if pages:
            for page in pages:
                p_num = page["page_number"]
                p_lines = page.get("lines") or [l.strip() for l in (page.get("text") or "").splitlines() if l.strip()]
                for l in p_lines:
                    l_clean = l.strip()
                    if l_clean:
                        all_lines.append(l_clean)
                        line_page_map[curr_line] = p_num
                        curr_line += 1
        else:
            all_lines = [l.strip() for l in raw_text.splitlines() if l.strip()]
            for i in range(1, len(all_lines) + 1):
                line_page_map[i] = 1

        if not all_lines:
            return []

        clauses: List[Dict[str, Any]] = []
        current_title = "Preamble & Parties"
        current_lines: List[str] = []
        current_start_line = 1
        clause_index = 1

        for idx, line in enumerate(all_lines, start=1):
            is_header = False
            matched_title = ""

            for pat in cls.HEADER_PATTERNS:
                m = pat.match(line)
                if m:
                    if len(line.split()) < 12 and not line.endswith("."):
                        is_header = True
                        matched_title = line
                        break

            if is_header and current_lines:
                clause_text = "\n".join(current_lines)
                end_line = idx - 1
                start_p = line_page_map.get(current_start_line, 1)
                end_p = line_page_map.get(end_line, start_p)
                
                clauses.append({
                    "id": str(uuid.uuid4()),
                    "clause_index": clause_index,
                    "title": current_title,
                    "category": cls.categorize_clause(current_title, clause_text),
                    "raw_text": clause_text,
                    "start_page": start_p,
                    "end_page": end_p,
                    "start_line": current_start_line,
                    "end_line": end_line
                })
                clause_index += 1
                current_title = matched_title
                current_lines = [line]
                current_start_line = idx
            else:
                current_lines.append(line)

        if current_lines:
            clause_text = "\n".join(current_lines)
            end_line = len(all_lines)
            start_p = line_page_map.get(current_start_line, 1)
            end_p = line_page_map.get(end_line, start_p)
            clauses.append({
                "id": str(uuid.uuid4()),
                "clause_index": clause_index,
                "title": current_title,
                "category": cls.categorize_clause(current_title, clause_text),
                "raw_text": clause_text,
                "start_page": start_p,
                "end_page": end_p,
                "start_line": current_start_line,
                "end_line": end_line
            })

        return clauses
