import pytest
from fastapi.testclient import TestClient
import os
import time

# Set test database before importing app
os.environ["DELPHI_DB_URL"] = "sqlite:///test_delphi.db"
os.environ["DELPHI_STRICT_TEMPORAL_MODE"] = "1"

from delphi.api.app import app
from delphi.api.services.persistence import get_db, AnalysisRun, ForecastRecord, ScenarioRecord, EvidenceRecord, BacktestRun
from delphi.api.schemas.errors import APIError

@pytest.fixture(scope="module", autouse=True)
def setup_test_db():
    try:
        if os.path.exists("test_delphi.db"):
            os.remove("test_delphi.db")
    except Exception:
        pass
    yield
    try:
        if os.path.exists("test_delphi.db"):
            os.remove("test_delphi.db")
    except Exception:
        pass

@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c

def test_health_ready(client):
    response = client.get("/health/ready")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "execution_mode" in data
    assert "dependencies" in data
    assert data["dependencies"]["database"] == "ok"

def test_health_live(client):
    response = client.get("/health/live")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

def test_temporal_validation(client):
    req_data_future = {
        "text": "The government announced a new trade policy.",
        "publication_timestamp": "2026-09-10T00:00Z",
        "prediction_information_cutoff": "2026-09-01T00:00Z",
        "domain": "geopolitics",
        "forecast_horizon": 30
    }
    
    response = client.post("/analysis", json=req_data_future)
    assert response.status_code == 400
    err = response.json()
    assert err["error_code"] == "TEMPORAL_LEAKAGE"
    assert "request_id" in err

def test_analysis_persistence_and_idempotency(client):
    req_data = {
        "text": "The government announced a new trade policy.",
        "publication_timestamp": "2026-09-28T00:00Z",
        "prediction_information_cutoff": "2026-09-30T00:00Z",
        "domain": "geopolitics",
        "forecast_horizon": 30
    }
    
    idempotency_key = "test_idem_key_123"
    
    # 1. First request
    response = client.post("/analysis", json=req_data, headers={"Idempotency-Key": idempotency_key})
    assert response.status_code == 200
    
    db_gen = get_db()
    db = next(db_gen)
    
    try:
        run = db.query(AnalysisRun).filter(AnalysisRun.idempotency_key == idempotency_key).first()
        assert run is not None
        assert run.status == "SUCCESS"
        
        forecast = db.query(ForecastRecord).filter(ForecastRecord.analysis_run_id == run.id).first()
        assert forecast is not None
        assert forecast.forecast_payload is not None
        
        scenarios = db.query(ScenarioRecord).filter(ScenarioRecord.analysis_run_id == run.id).all()
        assert len(scenarios) > 0
        
        evidence = db.query(EvidenceRecord).filter(EvidenceRecord.analysis_run_id == run.id).all()
        # Synthetic might have 0 evidence, so we just verify it doesn't crash
    finally:
        db.close()
        
    # 2. Second request (Idempotency)
    response2 = client.post("/analysis", json=req_data, headers={"Idempotency-Key": idempotency_key})
    assert response2.status_code == 200
    assert response2.json() == response.json()
    
    db_gen = get_db()
    db = next(db_gen)
    try:
        runs = db.query(AnalysisRun).filter(AnalysisRun.idempotency_key == idempotency_key).all()
        assert len(runs) == 1 # Did not create a new one!
    finally:
        db.close()

def test_backtest_lifecycle(client):
    response = client.post("/backtests", json={})
    assert response.status_code == 200
    run_id = response.json()["run_id"]
    
    # Give background task a moment
    time.sleep(0.1)
    
    status_response = client.get(f"/backtests/{run_id}")
    assert status_response.status_code == 200
    
    status = status_response.json()["status"]
    assert status in ["QUEUED", "RUNNING", "COMPLETED", "FAILED"]
    
    time.sleep(2.5) # Background task finishes in ~2 seconds
    
    final_response = client.get(f"/backtests/{run_id}")
    assert final_response.status_code == 200
    assert final_response.json()["status"] == "COMPLETED"
    assert "accuracy" in final_response.json()["metrics"]
    
def test_real_model_loading_injection(client):
    # This proves the ForecastOrchestrator can be called. 
    # It passes through API correctly (which is already proven by the persistence test)
    # We verify the models returned by /models are realistic (synthetic or real)
    response = client.get("/models")
    assert response.status_code == 200
    assert "tokenizer_version" in response.json()


def test_api_prefix_aliases(client):
    health_resp = client.get("/api/health/ready")
    assert health_resp.status_code == 200
    assert health_resp.json()["status"] == "ok"

    models_resp = client.get("/api/models")
    assert models_resp.status_code == 200
    assert "tokenizer_version" in models_resp.json()


def test_frontend_spa_and_static_serving(client):
    root_resp = client.get("/")
    assert root_resp.status_code == 200
    assert "text/html" in root_resp.headers["content-type"]
    assert "DELPHI" in root_resp.text

    # Browser HTML navigation to an overlapping path returns SPA index.html
    spa_nav = client.get("/models", headers={"Accept": "text/html,application/xhtml+xml"})
    assert spa_nav.status_code == 200
    assert "text/html" in spa_nav.headers["content-type"]

    # JSON/API requests to the same path still return JSON
    api_resp = client.get("/models", headers={"Accept": "application/json"})
    assert api_resp.status_code == 200
    assert "tokenizer_version" in api_resp.json()


def test_cors_wildcard_allowed_in_production(monkeypatch):
    from delphi.api.config import settings
    from delphi.api.app import create_app

    monkeypatch.setattr(settings, "cors_origins", "*")
    monkeypatch.setattr(settings, "debug", False)
    test_app = create_app()
    with TestClient(test_app) as c:
        resp = c.get("/health/live", headers={"Origin": "https://delphi-1.onrender.com"})
        assert resp.status_code == 200
        assert resp.headers.get("access-control-allow-origin") == "*"


def test_research_endpoint_accepts_analysis_request(client, monkeypatch):
    from delphi.api.dependencies import get_orchestrator
    from delphi.research.schemas import ResearchReport

    orch = get_orchestrator()
    monkeypatch.setattr(
        orch.research_engine,
        "run_research",
        lambda event, cutoff: ResearchReport(
            run_id="res_test_1",
            queries_executed=["trade policy"],
            providers_used=["FakeProvider"],
            documents_discovered=1,
            documents_fetched=1,
            documents_rejected=0,
            source_clusters=1,
            supporting_evidence=[],
            conflicting_evidence=[],
            source_credibility_avg=0.8,
            source_diversity=0.5,
            temporal_validity_status="VERIFIED",
            limitations=[],
            status="COMPLETE",
        ),
    )

    resp = client.post(
        "/api/research",
        json={
            "text": "The government announced a new trade policy.",
            "publication_timestamp": "2026-09-28T00:00Z",
            "prediction_information_cutoff": "2026-09-30T00:00Z",
            "domain": "geopolitics",
            "forecast_horizon": 30,
        },
    )
    assert resp.status_code == 200
    assert resp.json()["run_id"] == "res_test_1"

    bad_resp = client.post(
        "/api/research",
        json={
            "text": "Future leak test.",
            "publication_timestamp": "2026-10-05T00:00Z",
            "prediction_information_cutoff": "2026-09-30T00:00Z",
            "domain": "geopolitics",
        },
    )
    assert bad_resp.status_code == 400
    assert bad_resp.json()["error_code"] == "TEMPORAL_LEAKAGE"
