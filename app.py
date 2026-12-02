import json
import os
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

STARTED_AT = time.time()
VERSION = "0.4.0"
ROOT = Path(__file__).resolve().parent

PRIVACY = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Privacy | GreenCo Concierge</title><body style="font:16px/1.7 system-ui;max-width:760px;margin:60px auto;padding:0 22px;color:#203328"><p><a href="/">← GreenCo Concierge</a></p><h1>Privacy notice</h1><p>This informational website does not currently provide user accounts, payment processing, or server-side inquiry storage.</p><p>The inquiry form prepares a message in your device's email application. You choose the recipient and send it yourself. Information is not submitted to this website by that form. Your email provider may process the message under its own privacy terms.</p><p>Do not submit passwords, payment-card details, sensitive personal information, or confidential materials through this website.</p><p>If future features introduce accounts, analytics, data storage or payment processing, this notice must be updated before those features launch.</p><p><a href="/">Return to home</a></p></body></html>"""

TERMS = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Terms | GreenCo Concierge</title><body style="font:16px/1.7 system-ui;max-width:760px;margin:60px auto;padding:0 22px;color:#203328"><p><a href="/">← GreenCo Concierge</a></p><h1>Website terms</h1><p>This website provides general information about GreenCo Concierge and potential service areas. Descriptions are informational and do not constitute an offer, contract, guarantee, or professional legal, financial, medical or engineering advice.</p><p>Specific services, scope, fees, timing and deliverables must be agreed in writing before paid work begins. Research summaries and AI-assisted outputs may contain errors and should be independently checked before consequential use.</p><p>AI systems may support research and coordination but do not independently authorize spending, contracts or consequential external actions.</p><p>Online payments are not currently enabled. Do not send payment-card information through this website.</p><p>Use of this website must be lawful. Content may be updated as the business and services develop.</p><p><a href="/">Return to home</a></p></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def respond(self, status, content_type, body):
        data = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; img-src 'self' data:; "
            "style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; "
            "base-uri 'self'; form-action 'self' mailto:; frame-ancestors 'none'"
        )
        self.send_header("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        if content_type == "application/json":
            self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = urlparse(self.path).path.rstrip("/") or "/"
        if path in ("/", "/index.html"):
            try:
                page = (ROOT / "index.html").read_text(encoding="utf-8")
                self.respond(200, "text/html", page)
            except OSError:
                self.respond(500, "text/plain", "Website page unavailable")
        elif path == "/privacy":
            self.respond(200, "text/html", PRIVACY)
        elif path == "/terms":
            self.respond(200, "text/html", TERMS)
        elif path in ("/health", "/api/status"):
            body = json.dumps({
                "status": "ok", "service": "greenco-concierge", "version": VERSION,
                "uptime_seconds": int(time.time() - STARTED_AT),
                "capabilities": {
                    "website": True, "responsive_navigation": True,
                    "service_details": True, "inquiry_draft": True,
                    "inquiry_storage": False, "accounts": False,
                    "payments": False, "ai_agent_runtime": False
                }
            })
            self.respond(200, "application/json", body)
        else:
            self.respond(404, "text/plain", "Page not found")

    def log_message(self, fmt, *args):
        print("%s - %s" % (self.address_string(), fmt % args))


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "10000"))
    server = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    print("GreenCo Concierge v%s listening on port %s" % (VERSION, port))
    server.serve_forever()
