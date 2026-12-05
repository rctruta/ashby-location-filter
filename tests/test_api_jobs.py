"""Tests for serverless endpoint api/jobs.py."""
import json
from unittest.mock import MagicMock, patch

from api.jobs import fetch_company_jobs, resolve_endpoint


def _mock_conn(status: int, payload: bytes, reason: str = "OK") -> MagicMock:
    resp = MagicMock()
    resp.status = status
    resp.reason = reason
    resp.read.return_value = payload
    conn = MagicMock()
    conn.getresponse.return_value = resp
    return conn


def test_resolve_endpoint():
    endpoint = resolve_endpoint("linear")
    assert endpoint is not None
    assert endpoint.endswith("/linear")

    assert resolve_endpoint("") is None
    assert resolve_endpoint("!!!") is None


def test_fetch_company_jobs_success():
    mock_payload = {"jobs": [{"id": "j1", "title": "Staff Engineer", "isListed": True}]}
    conn = _mock_conn(200, json.dumps(mock_payload).encode("utf-8"))

    with patch("api.jobs.HTTPSConnection", return_value=conn):
        status, body = fetch_company_jobs("cohere")
        assert status == 200
        assert body["company"] == "cohere"
        assert len(body["jobs"]) == 1
        assert body["total"] == 1


def test_fetch_company_jobs_http_error():
    conn = _mock_conn(404, b"Not Found", reason="Not Found")
    with patch("api.jobs.HTTPSConnection", return_value=conn):
        status, body = fetch_company_jobs("nonexistent")
        assert status == 404
        assert "HTTP 404" in body["error"]


def test_fetch_company_jobs_synthetic():
    status, body = fetch_company_jobs("crafty_testing")
    assert status == 200
    assert body["company"] == "crafty_testing"
    assert body["synthetic"] is True
    assert body["total"] > 0


def test_fetch_company_jobs_rejects_path_traversal():
    status, body = fetch_company_jobs("crafty/../../etc/passwd")
    assert status == 400
    assert "Invalid" in body["error"]
