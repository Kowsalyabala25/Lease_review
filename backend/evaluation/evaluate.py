import json
import time
from pathlib import Path
from typing import Dict, Any, List
from config import settings
from services.clause_splitter import ClauseSplitter
from services.policy_engine import PolicyEngine
from services.comparison_service import LeaseComparisonService

EVAL_DIR = Path(__file__).resolve().parent
DATASET_PATH = EVAL_DIR / "ground_truth_dataset.json"


def _normalize_predicted_key(clause_name: str) -> str:
    if clause_name.lower().startswith("prohibited term:"):
        term = clause_name.split(":", 1)[1].strip()
        return f"Prohibited: {term}"
    return LeaseComparisonService.canonical_policy_key(clause_name)


def run_evaluation(dataset_path: Path = DATASET_PATH) -> Dict[str, Any]:
    """
    Execute real end-to-end pipeline evaluation against manually verified ground-truth leases.
    Computes extraction accuracy, precision, recall, F1-score, risk accuracy, evidence grounding rate, and latency.
    """
    with open(dataset_path, "r", encoding="utf-8") as f:
        dataset = json.load(f)

    with open(settings.POLICIES_FILE, "r", encoding="utf-8") as pf:
        policies_json = json.load(pf)

    rules = [{**r, "is_active": True} for r in policies_json.get("rules", [])]
    prohibited_terms = [{**p, "is_active": True} for p in policies_json.get("prohibited_terms", [])]
    risk_weights = policies_json.get("risk_weights", PolicyEngine.DEFAULT_RISK_WEIGHTS)

    total_expected_clauses = 0
    matched_expected_clauses = 0

    tp = 0
    fp = 0
    fn = 0

    risk_correct = 0
    total_non_missing = 0
    verified_non_missing = 0
    latencies_ms: List[float] = []
    per_sample_results: List[Dict[str, Any]] = []

    for sample in dataset:
        text = sample["text"]
        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
        parsed_doc = {
            "file_type": "txt",
            "page_count": 1,
            "pages": [{"page_number": 1, "text": "\n".join(lines), "lines": lines}],
            "raw_text": text,
            "total_lines": len(lines),
        }

        t0 = time.perf_counter()
        clauses = ClauseSplitter.split(parsed_doc)
        findings, _, overall_status = PolicyEngine.evaluate_rules(
            clauses, rules, prohibited_terms, text, parsed_doc["pages"]
        )
        risk_score, risk_cat, _, _ = PolicyEngine.calculate_explainable_risk_score(findings, risk_weights)
        elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)
        latencies_ms.append(elapsed_ms)

        # 1. Clause extraction accuracy
        extracted_titles_upper = " ".join(c["title"].upper() for c in clauses)
        expected_titles = sample.get("expected_clause_titles", [])
        total_expected_clauses += len(expected_titles)
        sample_clause_hits = sum(1 for t in expected_titles if t.upper() in extracted_titles_upper)
        matched_expected_clauses += sample_clause_hits

        # 2. Precision / Recall / F1 on findings
        expected_set = {
            (item["policy_key"], item["finding_type"])
            for item in sample.get("expected_findings", [])
        }
        predicted_set = {
            (_normalize_predicted_key(f["clause_name"]), f["finding_type"])
            for f in findings
        }

        sample_tp = len(expected_set & predicted_set)
        sample_fp = len(predicted_set - expected_set)
        sample_fn = len(expected_set - predicted_set)
        tp += sample_tp
        fp += sample_fp
        fn += sample_fn

        # 3. Risk classification accuracy
        is_risk_match = risk_cat == sample["expected_risk_category"]
        if is_risk_match:
            risk_correct += 1

        # 4. Evidence grounding rate
        for f in findings:
            if f["finding_type"] != "MISSING":
                total_non_missing += 1
                if f.get("is_evidence_verified", False):
                    verified_non_missing += 1

        per_sample_results.append({
            "id": sample["id"],
            "title": sample["title"],
            "clauses_matched": f"{sample_clause_hits}/{len(expected_titles)}",
            "tp": sample_tp,
            "fp": sample_fp,
            "fn": sample_fn,
            "predicted_risk_score": risk_score,
            "predicted_risk_category": risk_cat,
            "expected_risk_category": sample["expected_risk_category"],
            "risk_match": is_risk_match,
            "overall_status": overall_status,
            "processing_time_ms": elapsed_ms,
        })

    precision = round(tp / max(1, tp + fp), 4)
    recall = round(tp / max(1, tp + fn), 4)
    f1_score = round((2 * precision * recall) / max(1e-9, precision + recall), 4) if (precision + recall) > 0 else 0.0
    extraction_accuracy = round(matched_expected_clauses / max(1, total_expected_clauses), 4)
    risk_accuracy = round(risk_correct / max(1, len(dataset)), 4)
    evidence_rate = round(verified_non_missing / max(1, total_non_missing), 4)
    avg_latency_ms = round(sum(latencies_ms) / max(1, len(latencies_ms)), 2)

    return {
        "dataset_size": len(dataset),
        "clause_extraction_accuracy": extraction_accuracy,
        "clause_matching_precision": precision,
        "clause_matching_recall": recall,
        "clause_matching_f1": f1_score,
        "risk_classification_accuracy": risk_accuracy,
        "evidence_verification_rate": evidence_rate,
        "avg_processing_time_ms": avg_latency_ms,
        "confusion_counts": {"true_positives": tp, "false_positives": fp, "false_negatives": fn},
        "samples": per_sample_results,
    }


if __name__ == "__main__":
    results = run_evaluation()
    print(json.dumps(results, indent=2))
