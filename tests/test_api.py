"""
CampusPulse AI — Aggregate Analytics API test suite.

Uses synthetic fixtures only. No real student-level records are used or
emitted. Tests cover endpoint behavior, authentication, validation, privacy /
Responsible AI guarantees, and security/error handling.
"""

from __future__ import annotations

import logging

import pytest
from fastapi.testclient import TestClient

from api.main import _rate_buckets, app


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------
@pytest.fixture(autouse=True)
def _clear_rate_buckets():
    """Clear the process-local rate-limit buckets before each test."""
    _rate_buckets.clear()
    yield
    _rate_buckets.clear()


@pytest.fixture
def client(monkeypatch):
    """Test client with auth disabled (no keys configured)."""
    monkeypatch.delenv("CAMPUSPULSE_API_KEY", raising=False)
    monkeypatch.delenv("CAMPUSPULSE_API_KEYS", raising=False)
    # High rate limit so unrelated tests do not trip the limiter.
    monkeypatch.setenv("CAMPUSPULSE_RATE_LIMIT_MAX", "100000")
    monkeypatch.setenv("CAMPUSPULSE_RATE_LIMIT_WINDOW", "60")
    return TestClient(app)


@pytest.fixture
def auth_client(monkeypatch):
    """Test client with a configured API key."""
    monkeypatch.setenv("CAMPUSPULSE_API_KEY", "test-secret-key")
    monkeypatch.setenv("CAMPUSPULSE_RATE_LIMIT_MAX", "100000")
    return TestClient(app)


TEST_KEY = "test-secret-key"
AUTH = {"Authorization": f"Bearer {TEST_KEY}"}


def _valid_cohort(**overrides):
    base = {
        "cohort_size": 10,
        "gender_counts": {"Male": 5, "Female": 5},
        "academic_level_counts": {"Undergraduate": 10},
        "country_counts": {"USA": 6, "Canada": 4},
        "platform_counts": {"Instagram": 10},
        "purpose_counts": {"Education": 10},
        "stress_level_counts": {"Low": 2, "Medium": 3, "High": 3, "Very High": 2},
        "total_usage_hours": 40.0,
        "total_study_hours": 30.0,
        "total_sleep_hours": 70.0,
        "total_physical_activity_hours": 10.0,
    }
    base.update(overrides)
    return base


# ---------------------------------------------------------------------------
# Endpoint behavior
# ---------------------------------------------------------------------------
def test_root_metadata(client):
    resp = client.get("/")
    assert resp.status_code == 200
    body = resp.json()
    assert body["service"].startswith("CampusPulse AI")
    assert "responsible_ai_note" in body
    assert "/predict/regression" not in body["endpoints"]


def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert "auth_enabled" in body
    # Health must not leak filesystem paths.
    assert "artifact" not in body
    assert "F:\\" not in resp.text


def test_model_info(client):
    resp = client.get("/model-info")
    assert resp.status_code == 200
    body = resp.json()
    assert body["regression"]["experiment_id"] == "EXP-REG-008"
    assert body["classification"]["experiment_id"] == "EXP-CLS-007"
    assert body["classification"]["classes"] == ["Low", "Medium", "High", "Very High"]
    assert "responsible_ai_note" in body


def test_prohibited_endpoints_removed(client):
    for route in ("/predict/regression", "/predict/classification", "/predict/batch"):
        resp = client.post(route, json={})
        assert resp.status_code == 404, f"{route} must not be routable"


def test_openapi_excludes_prohibited_routes(client):
    schema = client.get("/openapi.json").json()
    paths = schema["paths"]
    for route in ("/predict/regression", "/predict/classification", "/predict/batch"):
        assert route not in paths


def test_aggregate_stats_single_cohort(client):
    resp = client.post("/aggregate/stats", json={"records": [_valid_cohort()]})
    assert resp.status_code == 200
    body = resp.json()
    assert body["cohort_size"] == 10
    assert body["mean_usage_hours"] == 4.0
    assert "responsible_ai_note" in body


def test_aggregate_stats_multiple_cohorts(client):
    payload = {"records": [_valid_cohort(), _valid_cohort(cohort_size=20)]}
    resp = client.post("/aggregate/stats", json=payload)
    assert resp.status_code == 200
    body = resp.json()
    assert body["cohort_count"] == 2
    assert len(body["cohorts"]) == 2


# ---------------------------------------------------------------------------
# Authentication
# ---------------------------------------------------------------------------
def test_auth_missing_credentials(auth_client):
    resp = auth_client.post("/aggregate/stats", json={"records": [_valid_cohort()]})
    assert resp.status_code == 401
    assert "detail" in resp.json()


def test_auth_invalid_credentials(auth_client):
    resp = auth_client.post(
        "/aggregate/stats",
        json={"records": [_valid_cohort()]},
        headers={"Authorization": "Bearer wrong-key"},
    )
    assert resp.status_code == 401


def test_auth_valid_credentials(auth_client):
    resp = auth_client.post(
        "/aggregate/stats",
        json={"records": [_valid_cohort()]},
        headers=AUTH,
    )
    assert resp.status_code == 200


def test_auth_secret_not_in_response(auth_client):
    resp = auth_client.post(
        "/aggregate/stats",
        json={"records": [_valid_cohort()]},
        headers=AUTH,
    )
    assert TEST_KEY not in resp.text


def test_auth_disabled_when_no_keys(client):
    resp = client.post("/aggregate/stats", json={"records": [_valid_cohort()]})
    assert resp.status_code == 200


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------
def test_missing_required_field(client):
    cohort = _valid_cohort()
    del cohort["cohort_size"]
    resp = client.post("/aggregate/stats", json={"records": [cohort]})
    assert resp.status_code == 422


def test_invalid_type(client):
    resp = client.post("/aggregate/stats", json={"records": [{"cohort_size": "abc"}]})
    assert resp.status_code == 422


def test_unexpected_field_rejected(client):
    cohort = _valid_cohort()
    cohort["student_id"] = "S123"
    resp = client.post("/aggregate/stats", json={"records": [cohort]})
    assert resp.status_code == 422


def test_negative_count_rejected(client):
    cohort = _valid_cohort(gender_counts={"Male": -1})
    resp = client.post("/aggregate/stats", json={"records": [cohort]})
    assert resp.status_code == 422


def test_nan_total_rejected(client):
    # NaN cannot be expressed in strict JSON; use a string that Pydantic
    # will reject as a non-float, and separately test inf handling below.
    cohort = _valid_cohort(total_usage_hours="not-a-number")
    resp = client.post("/aggregate/stats", json={"records": [cohort]})
    assert resp.status_code == 422


def test_infinity_total_rejected(client):
    # Send raw "Infinity" text (Python's lenient JSON parser accepts it,
    # while strict JSON does not). Pydantic must reject the non-finite value.
    raw = '{"records": [{"cohort_size": 10, "total_usage_hours": Infinity}]}'
    resp = client.post(
        "/aggregate/stats",
        content=raw.encode(),
        headers={"Content-Type": "application/json"},
    )
    assert resp.status_code == 422


def test_empty_records_rejected(client):
    resp = client.post("/aggregate/stats", json={"records": []})
    assert resp.status_code == 422


def test_oversized_cohort_rejected(client):
    cohort = _valid_cohort(cohort_size=999_999)
    resp = client.post("/aggregate/stats", json={"records": [cohort]})
    assert resp.status_code == 422


def test_cohort_size_zero_rejected(client):
    resp = client.post("/aggregate/stats", json={"records": [_valid_cohort(cohort_size=0)]})
    assert resp.status_code == 422


# ---------------------------------------------------------------------------
# Privacy and Responsible AI
# ---------------------------------------------------------------------------
def test_no_individual_prediction_fields(client):
    resp = client.post("/aggregate/stats", json={"records": [_valid_cohort()]})
    body = resp.json()
    text = resp.text.lower()
    assert "mental_health_score" not in text
    assert "stress_level_index" not in text
    # No per-record list of individual predictions.
    assert "predictions" not in body


def test_small_cohort_suppressed(client):
    cohort = _valid_cohort(cohort_size=3, gender_counts={"Male": 2, "Female": 1})
    resp = client.post("/aggregate/stats", json={"records": [cohort]})
    assert resp.status_code == 200
    body = resp.json()
    assert body["gender"]["suppressed"] is True
    assert body["gender"]["counts"] is None
    assert body["gender"]["percentages"] is None


def test_small_subgroup_suppressed(client):
    # cohort_size >= 5 but one category has count < 5 -> that category is
    # suppressed (omitted), not returned through alternate fields.
    cohort = _valid_cohort(
        cohort_size=10,
        gender_counts={"Male": 8, "Female": 2},
    )
    resp = client.post("/aggregate/stats", json={"records": [cohort]})
    body = resp.json()
    assert body["gender"]["suppressed"] is False
    assert "Male" in body["gender"]["counts"]
    assert "Female" not in body["gender"]["counts"]
    assert "Female" not in body["gender"]["percentages"]


def test_no_student_identifier_exposure(client):
    cohort = _valid_cohort()
    cohort["student_id"] = "S999"
    cohort["name"] = "Jane Doe"
    resp = client.post("/aggregate/stats", json={"records": [cohort]})
    # Identifiers are rejected by extra='forbid'; never echoed back.
    assert resp.status_code == 422
    assert "S999" not in resp.text
    assert "Jane Doe" not in resp.text


def test_no_row_level_data_returned(client):
    resp = client.post("/aggregate/stats", json={"records": [_valid_cohort()]})
    body = resp.json()
    # No list of per-student rows.
    for key in ("rows", "records", "students", "individual"):
        assert key not in body


# ---------------------------------------------------------------------------
# Security and errors
# ---------------------------------------------------------------------------
def test_rate_limit_returns_429(monkeypatch):
    monkeypatch.delenv("CAMPUSPULSE_API_KEY", raising=False)
    monkeypatch.delenv("CAMPUSPULSE_API_KEYS", raising=False)
    monkeypatch.setenv("CAMPUSPULSE_RATE_LIMIT_MAX", "2")
    monkeypatch.setenv("CAMPUSPULSE_RATE_LIMIT_WINDOW", "60")
    c = TestClient(app)
    # First two requests succeed, third is limited.
    codes = [
        c.post("/aggregate/stats", json={"records": [_valid_cohort()]}).status_code
        for _ in range(3)
    ]
    assert codes[0] == 200
    assert codes[1] == 200
    assert codes[2] == 429


def test_body_too_large_returns_413(client):
    big = "x" * (300 * 1024)
    resp = client.post(
        "/aggregate/stats",
        content=big.encode(),
        headers={"Content-Type": "application/json"},
    )
    assert resp.status_code == 413


def test_internal_error_sanitized(client, monkeypatch):
    # Force an internal error inside the handler and confirm the response
    # does not leak the exception string. TestClient re-raises server
    # exceptions by default, so disable that to observe the 500 response.
    def boom(*a, **k):
        raise RuntimeError("SECRET_INTERNAL_DETAIL")

    monkeypatch.setattr("api.main._distribution", boom)
    client.app = app
    with TestClient(app, raise_server_exceptions=False) as c:
        resp = c.post("/aggregate/stats", json={"records": [_valid_cohort()]})
    assert resp.status_code == 500
    assert "SECRET_INTERNAL_DETAIL" not in resp.text


def test_validation_error_sanitized(client):
    resp = client.post("/aggregate/stats", json={"records": [{"cohort_size": -1}]})
    assert resp.status_code == 422
    # No raw Python exception text / stack.
    assert "Traceback" not in resp.text


def test_secret_not_in_logs(auth_client, caplog):
    with caplog.at_level(logging.DEBUG):
        auth_client.post(
            "/aggregate/stats",
            json={"records": [_valid_cohort()]},
            headers=AUTH,
        )
    assert TEST_KEY not in caplog.text