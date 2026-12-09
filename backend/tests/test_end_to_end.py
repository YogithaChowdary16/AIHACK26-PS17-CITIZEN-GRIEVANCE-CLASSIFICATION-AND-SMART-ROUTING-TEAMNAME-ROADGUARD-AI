import os
import sys
from pathlib import Path
import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def get_token(client, email: str, password: str) -> str:
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    return res.json()["access_token"]


def test_health(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_register_and_login(client):
    res = client.post("/api/auth/register", json={
        "email": "testcitizen1@example.com",
        "full_name": "Test Citizen",
        "password": "Password123!",
        "district": "Vijayawada",
        "area": "Benz Circle",
    })
    assert res.status_code in (200, 400)
    token = get_token(client, "citizen@example.com", "Citizen@123")
    assert token


def test_end_to_end_grievance_workflow(client):
    cit_token = get_token(client, "citizen@example.com", "Citizen@123")
    off_token = get_token(client, "officer.municipal@smartgrievance.gov.in", "Officer@123")
    adm_token = get_token(client, "admin@smartgrievance.gov.in", "Admin@123")

    # 1. Submit English Municipal complaint
    r1 = client.post(
        "/api/complaints",
        headers={"Authorization": f"Bearer {cit_token}"},
        data={
            "title": "Large potholes on Benz Circle main road",
            "description": "Deep potholes causing traffic jams and two-wheeler accidents daily.",
            "district": "Vijayawada",
            "area": "Benz Circle",
        },
    )
    assert r1.status_code == 200, r1.text
    d1 = r1.json()
    code1 = d1["complaint_code"]
    assert d1["detected_language"] == "en"
    assert d1["ack_en"] and d1["ack_te"]

    # 2. Submit Telugu emergency complaint (safety override)
    r2 = client.post(
        "/api/complaints",
        headers={"Authorization": f"Bearer {cit_token}"},
        data={
            "title": "Patamata లో తెగిపడిన కరెంట్ తీగ",
            "description": "రోడ్డుపై లైవ్ కరెంట్ తీగ తెగిపడింది. ప్రాణాలకు ప్రమాదం ఉంది, వెంటనే స్పందించండి.",
            "district": "Vijayawada",
            "area": "Patamata",
        },
    )
    assert r2.status_code == 200, r2.text
    d2 = r2.json()
    assert d2["detected_language"] in ("te", "mixed")
    assert d2["priority"] in ("HIGH", "CRITICAL")
    assert d2["urgency_score"] >= 65

    # 3. Track complaint
    tr = client.get(f"/api/complaints/track/{code1}")
    assert tr.status_code == 200
    assert tr.json()["complaint_code"] == code1

    # 4. Officer updates status -> Processing -> Resolved
    u1 = client.patch(
        f"/api/officer/complaints/{code1}/status",
        headers={"Authorization": f"Bearer {off_token}"},
        json={"status": "Processing", "remarks": "Crew dispatched"},
    )
    assert u1.status_code == 200

    u2 = client.patch(
        f"/api/officer/complaints/{code1}/status",
        headers={"Authorization": f"Bearer {off_token}"},
        json={"status": "Resolved", "remarks": "Potholes filled"},
    )
    assert u2.status_code == 200

    # 5. Citizen feedback & reopen
    fb = client.post(
        f"/api/complaints/{code1}/feedback",
        headers={"Authorization": f"Bearer {cit_token}"},
        json={"rating": 5, "comment": "Quickly fixed!"},
    )
    assert fb.status_code == 200

    ro = client.post(
        f"/api/complaints/{code1}/reopen",
        headers={"Authorization": f"Bearer {cit_token}"},
        json={"reason": "Patch washed away after rain"},
    )
    assert ro.status_code == 200

    # 6. Admin stats & RBAC check
    rbac = client.get("/api/admin/stats", headers={"Authorization": f"Bearer {cit_token}"})
    assert rbac.status_code == 403

    stats = client.get("/api/admin/stats", headers={"Authorization": f"Bearer {adm_token}"})
    assert stats.status_code == 200
    assert stats.json()["total_complaints"] >= 2

    csv_res = client.get("/api/admin/export/csv", headers={"Authorization": f"Bearer {adm_token}"})
    assert csv_res.status_code == 200
    assert "complaint_code" in csv_res.text


def test_urgency_and_security_rules(client):
    from app.ml.urgency import compute_urgency
    assert compute_urgency("Water leak", "Water is continuously leaking from a public pipeline.")["priority"] == "HIGH"
    assert compute_urgency("Burst", "Major pipeline burst causing flooding.")["priority"] == "CRITICAL"
    assert compute_urgency("నీళ్లు వృథా", "మా ఏరియాలో నీళ్లు వృథాగా పోతున్నాయి.")["priority"] == "HIGH"
    assert compute_urgency("Road", "Small pothole on the road.")["priority"] in ("MEDIUM", "HIGH")

    off_token = get_token(client, "officer.municipal@smartgrievance.gov.in", "Officer@123")
    # Officer cannot view another department
    r_sec = client.get("/api/officer/complaints?department=Water", headers={"Authorization": f"Bearer {off_token}"})
    assert r_sec.status_code == 403
    # Officer cannot access Admin AI corrections
    r_adm = client.get("/api/admin/ai-corrections", headers={"Authorization": f"Bearer {off_token}"})
    assert r_adm.status_code == 403
