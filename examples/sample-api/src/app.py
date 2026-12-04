"""Minimal reference HTTP service for local and ECS verification."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from urllib.parse import urlsplit


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = urlsplit(self.path).path
        status, value = {
            "/": (200, {"service": "aws-devsecops-platform-reference"}),
            "/health": (200, {"status": "ok"}),
        }.get(path, (404, {"error": "not found"}))
        encoded = json.dumps(value).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def log_request(self, code="-", size="-"):
        self.log_message("http status=%s", code)


if __name__ == "__main__":
    with ThreadingHTTPServer(("0.0.0.0", 8080), Handler) as server:
        server.serve_forever()
