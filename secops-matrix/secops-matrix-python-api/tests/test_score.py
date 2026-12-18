from fastapi.testclient import TestClient
from app.main import app, score

def test_score_math():
    assert score("low", "low") == 1
    assert score("critical", "critical") == 16

def test_endpoint():
    r = TestClient(app).post("/score", json={"likelihood": "high", "impact": "medium"})
    assert r.status_code == 200 and r.json() == {"score": 6}
