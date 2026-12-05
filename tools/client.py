"""Fetch feed data from remote HTTPS URL or local file."""
from http.client import HTTPSConnection
import json
import urllib.parse
from pathlib import Path
from typing import Any

ALLOWED_FEED_HOSTS = frozenset({"api.ashbyhq.com"})


def fetch_feed(url_or_path: str | Path) -> dict[str, Any]:
    """Fetch JSON from an allowlisted HTTPS URL (no redirects) or load from a local file path."""
    source_str = str(url_or_path)
    parsed = urllib.parse.urlparse(source_str)
    if parsed.scheme in ("http", "https"):
        host = (parsed.hostname or "").lower()
        if parsed.scheme != "https" or host not in ALLOWED_FEED_HOSTS:
            raise ValueError(f"Refusing non-HTTPS or disallowed feed host: {host or source_str}")
        req_path = parsed.path or "/"
        if parsed.query:
            req_path = f"{req_path}?{parsed.query}"
        conn = HTTPSConnection(host, port=parsed.port or 443, timeout=30)
        try:
            conn.request("GET", req_path, headers={"User-Agent": "ashby-location-filter/1.0"})
            resp = conn.getresponse()
            raw = resp.read()
            if resp.status >= 300:
                raise RuntimeError(f"Unexpected HTTP {resp.status} fetching feed")
            return json.loads(raw.decode("utf-8"))
        finally:
            conn.close()
    path = Path(source_str)
    return json.loads(path.read_text(encoding="utf-8"))
