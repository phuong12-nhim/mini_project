"""Smoke tests for the two local Compose stacks only. No credentials sent."""
import argparse
import re
from http.client import HTTPConnection, HTTPSConnection
import ssl

parser = argparse.ArgumentParser()
parser.add_argument("--dev", action="store_true")
args = parser.parse_args()
port = 443 if args.dev else 18443
base = "https://localhost" + ("" if args.dev else f":{port}")


def request(path, expected, method="GET", headers=None, plain=False):
    if plain:
        conn = HTTPConnection("127.0.0.1", 18080, timeout=15)
    else:
        # Only loopback with self-signed development certificates.
        conn = HTTPSConnection("127.0.0.1", port, timeout=15,
                               context=ssl._create_unverified_context())
    try:
        conn.request(method, path, headers={"Host": "localhost" if args.dev else ("localhost:18080" if plain else "localhost:18443"), **(headers or {})})
        res = conn.getresponse()
        body = res.read()
        print(method, path, res.status)
        if res.status != expected:
            raise RuntimeError(f"Expected {expected}, got {res.status}")
        return res.headers, body
    finally:
        conn.close()


if not args.dev:
    response, _ = request("/api/ping", 308, plain=True)
    if response["Location"] != base + "/api/ping":
        raise RuntimeError(response["Location"])
headers, page = request("/", 200)
if not args.dev:
    if b"<form" not in page or "no-cache" not in headers.get("Cache-Control", ""):
        raise RuntimeError("Expected the static login form with HTML revalidation")
    asset = re.search(rb'src="(/_next/static/[^"]+\.js)"', page)
    if not asset:
        raise RuntimeError("No Next.js script found in the HTML")
    headers, script = request(asset[1].decode(), 200)
    if not script or "immutable" not in headers.get("Cache-Control", ""):
        raise RuntimeError("Static script missing or not cached")
    request("/_next/static/missing.js", 404)
_, body = request("/api/ping?probe=logcheck", 200)
if b"pong" not in body:
    raise RuntimeError("Unexpected API response")
_, body = request("/api/docs", 200)
if b"/api/openapi.json" not in body:
    raise RuntimeError("Incorrect Swagger root path")
request("/api/openapi.json", 200)
request("/api/ops-missing", 404)
for origin, allowed in [("http://localhost:3000", True), ("https://blocked.invalid", False)]:
    print("Origin", origin)
    headers = {"Origin": origin, "Access-Control-Request-Method": "POST",
               "Access-Control-Request-Headers": "authorization,content-type"}
    pre, _ = request("/api/login", 200 if allowed else 400, "OPTIONS", headers)
    actual, _ = request("/api/ping", 200, headers={"Origin": origin})
    for response in (pre, actual):
        if response.get_all("Access-Control-Allow-Origin", []) != ([origin] if allowed else []):
            raise RuntimeError(f"Unexpected CORS headers for {origin}")
print("Proxy and CORS OK")
