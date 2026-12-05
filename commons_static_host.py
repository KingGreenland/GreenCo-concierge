"""GreenCo Commons static hosting edge.

Serves read-only files from explicitly mapped site directories. It has no
upload, administration, execution, or deployment API. Keep it separate from
the Commons control plane and from concierge runtime services.
"""
import json
import mimetypes
import os
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote_to_bytes, urlsplit

SITE_KEY_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")
HOST_RE = re.compile(
    r"^(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)(?:\."
    r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)*$"
)
MAX_CONFIG_BYTES = 64 * 1024


def normalize_host(value):
    """Return a validated DNS hostname, ignoring an optional numeric port."""
    if not isinstance(value, str) or not value or len(value) > 300:
        raise ValueError("Invalid Host header")
    if any(char in value for char in "/\\@?#") or value.count(":") > 1:
        raise ValueError("Invalid Host header")
    if ":" in value:
        host, port = value.rsplit(":", 1)
        if not port.isdigit() or not 1 <= int(port) <= 65535:
            raise ValueError("Invalid Host header")
    else:
        host = value
    host = host.rstrip(".").lower()
    if not HOST_RE.fullmatch(host):
        raise ValueError("Invalid Host header")
    return host


def load_site_map(config_path):
    """Load exact host-to-site mappings; unknown hosts are never defaulted."""
    path = Path(config_path)
    raw = path.read_bytes()
    if len(raw) > MAX_CONFIG_BYTES:
        raise ValueError("Site map exceeds the configured size limit")
    config = json.loads(raw.decode("utf-8"))
    hosts = config.get("hosts") if isinstance(config, dict) else None
    if not isinstance(hosts, dict) or not hosts:
        raise ValueError("Site map must contain a non-empty hosts object")
    result = {}
    for host, site_key in hosts.items():
        normalized = normalize_host(host)
        if not isinstance(site_key, str) or not SITE_KEY_RE.fullmatch(site_key):
            raise ValueError("Site map contains an invalid site key")
        if normalized in result:
            raise ValueError("Site map contains a duplicate hostname")
        result[normalized] = site_key
    return result


def resolve_static_file(site_root, site_key, request_target):
    """Resolve a URL to a regular file without escaping the mapped site root."""
    if not isinstance(site_key, str) or not SITE_KEY_RE.fullmatch(site_key):
        raise ValueError("Invalid site key")
    try:
        encoded_path = urlsplit(request_target).path
        decoded_path = unquote_to_bytes(encoded_path).decode("utf-8", errors="strict")
    except (UnicodeDecodeError, ValueError):
        raise ValueError("Invalid request path")
    if "\x00" in decoded_path or "\\" in decoded_path:
        raise ValueError("Invalid request path")

    parts = [part for part in decoded_path.split("/") if part]
    if any(part in {".", ".."} or part.startswith(".") for part in parts):
        raise ValueError("Hidden and traversal paths are not served")

    root = Path(site_root).resolve(strict=True)
    site_dir = (root / site_key).resolve(strict=True)
    if not site_dir.is_dir() or not site_dir.is_relative_to(root):
        raise FileNotFoundError("Site not found")

    candidate = site_dir.joinpath(*parts).resolve(strict=True)
    if not candidate.is_relative_to(site_dir):
        raise ValueError("Resolved path escapes the site directory")
    if candidate.is_dir():
        candidate = (candidate / "index.html").resolve(strict=True)
        if not candidate.is_relative_to(site_dir):
            raise ValueError("Resolved index escapes the site directory")
    if not candidate.is_file():
        raise FileNotFoundError("Static file not found")
    return candidate


class StaticHostHandler(BaseHTTPRequestHandler):
    """Read-only static file handler with exact host routing."""

    site_root = Path("commons/sites")
    host_map = {}

    def send_bytes(self, status, content_type, body=b"", *, head_only=False):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; object-src 'none'; base-uri 'self'; "
            "frame-ancestors 'none'; form-action 'self'; upgrade-insecure-requests",
        )
        self.send_header("Cache-Control", "public, max-age=300")
        if status == 405:
            self.send_header("Allow", "GET, HEAD")
        if self.headers.get("X-Forwarded-Proto", "").split(",")[0].strip().lower() == "https":
            self.send_header("Strict-Transport-Security", "max-age=31536000")
        self.end_headers()
        if not head_only and body:
            self.wfile.write(body)

    def do_HEAD(self):
        self._serve(head_only=True)

    def do_GET(self):
        self._serve(head_only=False)

    def _serve(self, head_only):
        path = urlsplit(self.path).path
        if path == "/health":
            self.send_bytes(200, "application/json; charset=utf-8",
                            b'{"status":"ok","service":"commons-static-host"}',
                            head_only=head_only)
            return
        try:
            host = normalize_host(self.headers.get("Host", ""))
            site_key = self.host_map.get(host)
            if not site_key:
                self.send_bytes(421, "text/plain; charset=utf-8",
                                b"Unknown host", head_only=head_only)
                return
            file_path = resolve_static_file(self.site_root, site_key, self.path)
            content_type = mimetypes.guess_type(file_path.name)[0] or "application/octet-stream"
            if content_type.startswith("text/") or content_type in {
                "application/javascript", "application/json", "application/xml"
            }:
                content_type += "; charset=utf-8"
            body = file_path.read_bytes()
            self.send_bytes(200, content_type, body, head_only=head_only)
        except (ValueError, FileNotFoundError, OSError):
            self.send_bytes(404, "text/plain; charset=utf-8",
                            b"Not found", head_only=head_only)

    def do_POST(self):
        self.send_bytes(405, "text/plain; charset=utf-8", b"Method not allowed")

    def do_PUT(self):
        self.do_POST()

    def do_DELETE(self):
        self.do_POST()

    def log_message(self, fmt, *args):
        # Avoid recording query strings, cookies, credentials, or visitor IPs.
        return


class ReusableThreadingHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def main():
    root = Path(os.environ.get("COMMONS_SITE_ROOT", "commons/sites")).resolve()
    config_path = os.environ.get(
        "COMMONS_SITE_MAP_FILE", "commons/hosting/sites.json"
    )
    host_map = load_site_map(config_path)
    for site_key in host_map.values():
        site_dir = (root / site_key).resolve(strict=True)
        if not site_dir.is_dir() or not site_dir.is_relative_to(root):
            raise RuntimeError("Configured site directory is missing or unsafe")
        if not (site_dir / "index.html").is_file():
            raise RuntimeError("Every configured site requires an index.html")
    StaticHostHandler.site_root = root
    StaticHostHandler.host_map = host_map
    port = int(os.environ.get("PORT", "8080"))
    server = ReusableThreadingHTTPServer(("0.0.0.0", port), StaticHostHandler)
    print("GreenCo Commons static host listening on port %s" % port)
    server.serve_forever()


if __name__ == "__main__":
    main()
