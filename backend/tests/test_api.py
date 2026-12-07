import pytest
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_health_endpoint():
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["track_id"] == "PS05"
    assert "HUMAN DECISION REQUIRED" in data["disclaimer"]

def test_get_policies():
    response = client.get("/api/policies")
    assert response.status_code == 200
    data = response.json()
    assert len(data["rules"]) >= 4
    assert len(data["prohibited_terms"]) >= 1

def test_load_sample_and_metrics():
    resp = client.post("/api/reviews/load-sample?sample_type=demo")
    assert resp.status_code == 200
    review_data = resp.json()
    review_id = review_data["id"]
    
    assert review_data["overall_status"] in ["REVIEW REQUIRED", "HIGH PRIORITY REVIEW"]
    assert review_data["deviation_count"] >= 1
    assert review_data["missing_count"] >= 1
    assert len(review_data["findings"]) >= 3
    assert len(review_data["signer_summary"]) >= 3

    c_resp = client.get(f"/api/reviews/{review_id}/clauses")
    assert c_resp.status_code == 200
    assert len(c_resp.json()) >= 3

    adj_resp = client.post(
        f"/api/reviews/{review_id}/adjudicate",
        json={
            "human_status": "REVIEWED_FLAGGED_FOR_LEGAL",
            "human_notes": "Identified high deposit and missing deposit return clause. Escalated to legal.",
            "reviewed_by": "Alex Morgan (Legal Ops Lead)"
        }
    )
    assert adj_resp.status_code == 200
    assert adj_resp.json()["human_status"] == "REVIEWED_FLAGGED_FOR_LEGAL"

    json_resp = client.get(f"/api/reports/{review_id}/json")
    assert json_resp.status_code == 200
    json_payload = json_resp.json()
    assert "risk_score" in json_payload
    assert "comparison_matrix" in json_payload
    assert "audit_trail" in json_payload
    assert json_payload["overall_status"] != "APPROVED"

    pdf_resp = client.get(f"/api/reports/{review_id}/pdf")
    assert pdf_resp.status_code == 200
    assert pdf_resp.content[:4] == b"%PDF"
    assert len(pdf_resp.content) > 1000

    dash_resp = client.get("/api/reviews/dashboard/metrics")
    assert dash_resp.status_code == 200
    dash_data = dash_resp.json()
    assert dash_data["total_reviews"] >= 1

def test_clean_demo_and_version_comparison_and_adjudication():
    v1_resp = client.post("/api/reviews/load-sample?sample_type=demo")
    v2_resp = client.post("/api/reviews/load-sample?sample_type=clean")
    assert v1_resp.status_code == 200
    assert v2_resp.status_code == 200

    v1 = v1_resp.json()
    v2 = v2_resp.json()

    assert v2["overall_status"] == "CLEAN"
    assert v2["overall_status"] != "APPROVED"
    assert v2["risk_score"] == 0
    assert v2["deviation_count"] == 0
    assert v2["missing_count"] == 0

    # Test finding adjudication + audit trail
    target_finding = next(f for f in v1["findings"] if f["finding_type"] == "DEVIATION")
    adj_f = client.post(
        f"/api/reviews/{v1['id']}/findings/{target_finding['id']}/adjudicate",
        json={
            "action": "RESOLVE_DEVIATION",
            "rationale": "Tenant accepted deposit cap amendment.",
            "reviewer_name": "Jordan Lee"
        }
    )
    assert adj_f.status_code == 200
    assert adj_f.json()["human_action"] == "RESOLVE_DEVIATION"
    assert adj_f.json()["resolved_by"] == "Jordan Lee"

    trail_resp = client.get(f"/api/reviews/{v1['id']}/audit-trail")
    assert trail_resp.status_code == 200
    actions = [log["action"] for log in trail_resp.json()]
    assert "INITIAL_ANALYSIS" in actions
    assert "FINDING_ADJUDICATION" in actions

    # Test V1 vs V2 comparison
    cmp_resp = client.post(f"/api/reviews/compare?v1_id={v1['id']}&v2_id={v2['id']}")
    assert cmp_resp.status_code == 200
    cmp_data = cmp_resp.json()
    assert cmp_data["v1_risk_score"] > cmp_data["v2_risk_score"]
    assert cmp_data["risk_score_delta"] < 0
    assert cmp_data["resolved_deviations_count"] >= 3

def test_prohibited_terms_crud():
    create_resp = client.post(
        "/api/policies/prohibited-terms",
        json={
            "term": "Confession of Judgment",
            "description": "Never permit confession of judgment clauses.",
            "severity": "CRITICAL"
        }
    )
    assert create_resp.status_code == 200
    term_id = create_resp.json()["id"]

    upd_resp = client.put(f"/api/policies/prohibited-terms/{term_id}", json={"is_active": False})
    assert upd_resp.status_code == 200
    assert upd_resp.json()["is_active"] is False

    del_resp = client.delete(f"/api/policies/prohibited-terms/{term_id}")
    assert del_resp.status_code == 200

def test_delete_review():
    resp = client.post("/api/reviews/load-sample?sample_type=clean")
    assert resp.status_code == 200
    rid = resp.json()["id"]

    del_resp = client.delete(f"/api/reviews/{rid}")
    assert del_resp.status_code == 200

    get_resp = client.get(f"/api/reviews/{rid}")
    assert get_resp.status_code == 404
