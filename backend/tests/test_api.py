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

    pdf_resp = client.get(f"/api/reports/{review_id}/pdf")
    assert pdf_resp.status_code == 200
    assert len(pdf_resp.content) > 1000

    dash_resp = client.get("/api/reviews/dashboard/metrics")
    assert dash_resp.status_code == 200
    dash_data = dash_resp.json()
    assert dash_data["total_reviews"] >= 1
