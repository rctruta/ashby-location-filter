"""Tests for tools/add_company.py."""
import json
from unittest.mock import MagicMock, patch

from tools.add_company import (
    add_company,
    extract_slug,
    remove_company,
    validate_ashby_endpoint,
)


def _mock_conn(status: int, payload: bytes, reason: str = "OK") -> MagicMock:
    resp = MagicMock()
    resp.status = status
    resp.reason = reason
    resp.read.return_value = payload
    conn = MagicMock()
    conn.getresponse.return_value = resp
    return conn


def test_extract_slug():
    assert extract_slug("notion") == "notion"
    assert extract_slug("Notion") == "notion"
    assert extract_slug("https://jobs.ashbyhq.com/notion") == "notion"
    assert extract_slug("https://jobs.ashbyhq.com/notion/") == "notion"
    assert extract_slug("https://api.ashbyhq.com/posting-api/job-board/notion") == "notion"


def test_ashby_endpoint_success():
    payload = {"jobs": [{"id": "1", "title": "Software Engineer", "isListed": True}]}
    conn = _mock_conn(200, json.dumps(payload).encode("utf-8"))

    with patch("tools.add_company.HTTPSConnection", return_value=conn):
        is_valid, msg, data = validate_ashby_endpoint("https://api.ashbyhq.com/posting-api/job-board/demo")
        assert is_valid is True
        assert "Valid Ashby" in msg
        assert data == payload


def test_ashby_endpoint_invalid_payload():
    conn = _mock_conn(200, json.dumps({"error": "not found"}).encode("utf-8"))

    with patch("tools.add_company.HTTPSConnection", return_value=conn):
        is_valid, msg, data = validate_ashby_endpoint("https://api.ashbyhq.com/posting-api/job-board/demo")
        assert is_valid is False
        assert data is None


def test_ashby_endpoint_http_error():
    conn = _mock_conn(404, b"Not Found", reason="Not Found")
    with patch("tools.add_company.HTTPSConnection", return_value=conn):
        is_valid, msg, data = validate_ashby_endpoint("https://api.ashbyhq.com/posting-api/job-board/demo")
        assert is_valid is False
        assert "HTTP 404" in msg
        assert data is None


def test_add_company_already_existing():
    # 'cohere' is already in tools/publish_snapshot.yaml
    assert add_company("cohere") is False


def test_add_company_dry_run():
    payload = {"jobs": [{"id": "xyz", "title": "Test Lead", "isListed": True}]}
    with patch("tools.add_company.validate_ashby_endpoint", return_value=(True, "OK", payload)):
        success = add_company("testcompany", display_name="Test Company", dry_run=True)
        assert success is True


def test_remove_company_dry_run_and_missing():
    # Existing company in dry-run mode returns True without mutating files
    assert remove_company("cohere", dry_run=True) is True
    # Non-existent company returns False
    assert remove_company("nonexistent_company_xyz", dry_run=True) is False
