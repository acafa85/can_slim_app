"""Tests for RequestLoggingMiddleware.

Validates:
- Request ID generation (uuid[:8] format)
- X-Request-ID response header is attached
- Logging of method, path, status code, and elapsed time at INFO level
- Requirements: 12.2, 12.4, 12.5
"""
import re
import logging

from fastapi.testclient import TestClient

from backend.main import app


def test_response_has_x_request_id_header():
    """Every response must include an X-Request-ID header."""
    with TestClient(app) as client:
        response = client.get("/health")
    assert response.status_code == 200
    assert "X-Request-ID" in response.headers
    request_id = response.headers["X-Request-ID"]
    assert len(request_id) == 8
    # Must be a valid hex substring (first 8 chars of a uuid4)
    assert re.fullmatch(r"[0-9a-f]{8}", request_id)


def test_request_id_is_unique_per_request():
    """Each request should get a distinct request ID."""
    ids = set()
    with TestClient(app) as client:
        for _ in range(5):
            resp = client.get("/health")
            ids.add(resp.headers["X-Request-ID"])
    assert len(ids) == 5


def test_middleware_logs_request_info(caplog):
    """Middleware should log method, path, status code, and elapsed time at INFO level."""
    with caplog.at_level(logging.INFO, logger="backend.api.middleware"):
        with TestClient(app) as client:
            client.get("/health")

    # Find the log record from our middleware
    middleware_logs = [r for r in caplog.records if r.name == "backend.api.middleware"]
    assert len(middleware_logs) >= 1

    log_msg = middleware_logs[-1].message
    # Should contain: [request_id] GET /health → 200 (Xms)
    assert "GET" in log_msg
    assert "/health" in log_msg
    assert "200" in log_msg
    assert "ms" in log_msg.lower() or "ms)" in log_msg


def test_middleware_works_on_root_endpoint():
    """Middleware should work on the root endpoint too."""
    with TestClient(app) as client:
        response = client.get("/")
    assert response.status_code == 200
    assert "X-Request-ID" in response.headers
    assert len(response.headers["X-Request-ID"]) == 8
