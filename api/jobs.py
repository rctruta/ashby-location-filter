"""Serverless API proxy for on-demand Ashby job board querying.

Receives requests with ?company=<slug>, fetches live postings from Ashby's API,
injects CORS headers, and returns the listed job postings payload.
"""
from http.client import HTTPSConnection
from http.server import BaseHTTPRequestHandler
import json
from pathlib import Path
import re
import urllib.parse

MANIFEST_PATH = Path(__file__).resolve().parent.parent / "docs" / "data" / "manifest.json"
ALLOWED_HOSTS = frozenset({"api.ashbyhq.com"})


def resolve_endpoint(company_slug: str) -> str | None:
    """Derive Ashby API URL from manifest without hardcoded URLs."""
    slug = re.sub(r"[^a-zA-Z0-9_-]", "", company_slug.strip().lower())
    if not slug:
        return None
    try:
        manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    for c in manifest.get("companies", []):
        if c.get("id") == slug:
            return c.get("feed_url")
    companies = manifest.get("companies", [])
    if companies:
        sample = str(companies[0].get("feed_url", ""))
        return re.sub(r"/[^/]+$", f"/{slug}", sample)
    return None


def fetch_company_jobs(slug: str) -> tuple[int, dict]:
    """Fetch live jobs for a company slug, supporting local/synthetic test feeds."""
    if slug.startswith("crafty"):
        local_path = Path(__file__).resolve().parent.parent / "docs" / "data" / f"{slug}.json"
        try:
            data = json.loads(local_path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            pass
        else:
            jobs = [j for j in data.get("jobs", []) if j.get("isListed") is not False]
            return 200, {
                "company": slug,
                "jobs": jobs,
                "total": len(jobs),
                "synthetic": True,
            }

    url = resolve_endpoint(slug)
    parsed = urllib.parse.urlparse(url or "")
    host = (parsed.hostname or "").lower()
    if parsed.scheme != "https" or host not in ALLOWED_HOSTS:
        return 400, {"error": "Invalid company slug or disallowed upstream host"}

    req_path = parsed.path or "/"
    if parsed.query:
        req_path = f"{req_path}?{parsed.query}"

    conn = HTTPSConnection(host, port=parsed.port or 443, timeout=10)
    try:
        conn.request("GET", req_path, headers={"User-Agent": "ashby-location-filter/1.0"})
        resp = conn.getresponse()
        raw = resp.read()
        if resp.status >= 400:
            return resp.status, {"error": f"Upstream Ashby API returned HTTP {resp.status}"}
        if resp.status >= 300:
            return 502, {"error": f"Unexpected redirect HTTP {resp.status} from Ashby API"}
        data = json.loads(raw.decode("utf-8"))
        jobs = [j for j in data.get("jobs", []) if j.get("isListed") is not False]
        return 200, {
            "company": slug,
            "jobs": jobs,
            "total": len(jobs),
        }
    except Exception as e:
        return 502, {"error": f"Failed to contact Ashby API: {e}"}
    finally:
        conn.close()


class handler(BaseHTTPRequestHandler):
    """Vercel / standard library serverless HTTP request handler."""

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        params = urllib.parse.parse_qs(parsed.query)
        company = params.get("company", [None])[0]

        if not company:
            self.send_response(400)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(json.dumps({"error": "Missing 'company' query parameter"}).encode("utf-8"))
            return

        status, body = fetch_company_jobs(company)
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(json.dumps(body).encode("utf-8"))


if __name__ == "__main__":
    from http.server import HTTPServer
    server = HTTPServer(("localhost", 3000), handler)
    server.serve_forever()
