import uuid
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def _register_company_user(prefix: str, company_id: str, role: str = "LEGAL_REVIEWER"):
    email = f"{prefix}_{uuid.uuid4().hex[:6]}@example.com"
    resp = client.post(
        "/api/auth/register",
        json={
            "email": email,
            "full_name": f"{prefix} Reviewer",
            "password": "StrongPassword123!",
            "company_id": company_id,
            "role": role,
        },
    )
    assert resp.status_code == 200
    return resp.json()


def test_jwt_auth_and_company_data_isolation():
    comp_a = _register_company_user("alpha", f"company_alpha_{uuid.uuid4().hex[:4]}")
    comp_b = _register_company_user("beta", f"company_beta_{uuid.uuid4().hex[:4]}")
    viewer_a = _register_company_user("viewer", comp_a["user"]["company_id"], role="VIEWER")

    headers_a = {"Authorization": f"Bearer {comp_a['access_token']}"}
    headers_b = {"Authorization": f"Bearer {comp_b['access_token']}"}
    headers_viewer_a = {"Authorization": f"Bearer {viewer_a['access_token']}"}

    # Company A creates a lease review
    create_resp = client.post("/api/reviews/load-sample?sample_type=demo", headers=headers_a)
    assert create_resp.status_code == 200
    review_id = create_resp.json()["id"]
    assert create_resp.json()["company_id"] == comp_a["user"]["company_id"]

    # Company B cannot see or download Company A's review
    assert client.get(f"/api/reviews/{review_id}", headers=headers_b).status_code == 404
    assert client.get(f"/api/reports/{review_id}/pdf", headers=headers_b).status_code == 404
    assert client.delete(f"/api/reviews/{review_id}", headers=headers_b).status_code == 404
    assert review_id not in [r["id"] for r in client.get("/api/reviews", headers=headers_b).json()]

    # VIEWER role in Company A can read, but cannot delete or adjudicate
    assert client.get(f"/api/reviews/{review_id}", headers=headers_viewer_a).status_code == 200
    assert client.delete(f"/api/reviews/{review_id}", headers=headers_viewer_a).status_code == 403

    # Tampered token rejected with 401
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer invalid.jwt.token"}).status_code == 401


def test_grounded_qa_and_document_preview_and_clause_diff():
    v1_txt = (
        "SECTION 1: PARTIES\nLease between Alpha and Beta.\n"
        "SECTION 2: SECURITY DEPOSIT\nTenant shall deposit five (5) months' base rent.\n"
        "SECTION 3: MAINTENANCE\nLandlord maintains roof and structure."
    ).encode("utf-8")
    v2_txt = (
        "SECTION 1: PARTIES\nLease between Alpha and Beta.\n"
        "SECTION 2: SECURITY DEPOSIT\nTenant shall deposit two (2) months' base rent and Landlord shall return the deposit within thirty (30) days.\n"
        "SECTION 4: GOVERNING LAW\nThis lease is governed by Delaware law."
    ).encode("utf-8")

    r1 = client.post("/api/reviews/upload", files={"file": ("lease_v1.txt", v1_txt, "text/plain")})
    r2 = client.post("/api/reviews/upload", files={"file": ("lease_v2.txt", v2_txt, "text/plain")})
    assert r1.status_code == 200
    assert r2.status_code == 200
    id1, id2 = r1.json()["id"], r2.json()["id"]

    # Clause-level diff (ADDED, REMOVED, MODIFIED)
    cmp_resp = client.post(f"/api/reviews/compare?v1_id={id1}&v2_id={id2}")
    assert cmp_resp.status_code == 200
    cmp_data = cmp_resp.json()
    assert cmp_data["added_clauses_count"] >= 1
    assert cmp_data["removed_clauses_count"] >= 1
    assert cmp_data["modified_clauses_count"] >= 1

    # Grounded Q&A with citations
    qa_resp = client.post(f"/api/reviews/{id2}/ask", json={"question": "What is the security deposit and return timeline?"})
    assert qa_resp.status_code == 200
    qa_data = qa_resp.json()
    assert qa_data["grounded"] is True
    assert len(qa_data["citations"]) >= 1
    assert qa_data["citations"][0]["is_verified"] is True
    assert qa_data["citations"][0]["page_number"] == 1

    # Unmentioned topic Q&A should explicitly report silence
    qa_silent = client.post(f"/api/reviews/{id2}/ask", json={"question": "What is the helicopter landing pad fee?"})
    assert qa_silent.status_code == 200
    assert "No relevant clause" in qa_silent.json()["answer"]

    # Inline document preview endpoint
    doc_resp = client.get(f"/api/reviews/{id1}/document")
    assert doc_resp.status_code == 200


def test_research_evaluation_module_metrics():
    resp = client.get("/api/evaluation/metrics")
    assert resp.status_code == 200
    data = resp.json()
    assert data["dataset_size"] >= 5
    assert data["clause_extraction_accuracy"] >= 0.9
    assert data["clause_matching_f1"] >= 0.9
    assert data["evidence_verification_rate"] == 1.0
    assert data["avg_processing_time_ms"] > 0
