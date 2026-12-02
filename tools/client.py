"""Fetch feed data from remote URL or local file."""
import json
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any


def fetch_feed(url_or_path: str | Path) -> dict[str, Any]:
    """Fetch JSON from a URL or load from a local file path."""
    source_str = str(url_or_path)
    parsed = urllib.parse.urlparse(source_str)
    if parsed.scheme in ("http", "https"):
        # Scheme is strictly validated as http/https above.
        req = urllib.request.Request(  # noqa: S310
            source_str,
            headers={"User-Agent": "ashby-location-filter/1.0"},
        )
        with urllib.request.urlopen(req, timeout=30) as resp:  # noqa: S310
            data = resp.read()
            return json.loads(data.decode("utf-8"))
    path = Path(source_str)
    return json.loads(path.read_text(encoding="utf-8"))
