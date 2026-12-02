import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>GreenCo Concierge | Executive Operations</title>
<style>
:root{color-scheme:dark;--bg:#0b1220;--panel:#121d30;--line:#26364e;--muted:#9aabc2;--green:#67d5a5;--blue:#8bbcff}
*{box-sizing:border-box}body{margin:0;background:radial-gradient(circle at 80% 0,#17314a 0,transparent 35%),var(--bg);color:#edf4fc;font:15px/1.5 Inter,system-ui,Arial,sans-serif}
header{padding:26px clamp(20px,5vw,64px);border-bottom:1px solid var(--line);display:flex;justify-content:space-between;align-items:center;gap:16px;flex-wrap:wrap}
.brand{font-size:13px;letter-spacing:.18em;color:var(--green);font-weight:800}.status{border:1px solid #28644e;color:var(--green);border-radius:99px;padding:6px 12px;font-size:12px}
main{max-width:1200px;margin:auto;padding:42px clamp(20px,5vw,64px) 70px}.eyebrow{color:var(--blue);text-transform:uppercase;letter-spacing:.16em;font-size:11px;font-weight:700}
h1{font-size:clamp(34px,5vw,56px);line-height:1.05;margin:10px 0 12px;letter-spacing:-.04em}.intro{color:var(--muted);max-width:680px;margin:0 0 32px}
.metrics{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:14px;margin:28px 0 40px}.metric,.project,.activity{background:linear-gradient(145deg,#16243a,#101a2b);border:1px solid var(--line);border-radius:16px;padding:20px}.metric small{display:block;color:var(--muted);font-size:12px}.metric strong{display:block;font-size:26px;margin-top:8px}
h2{font-size:19px;margin:0 0 16px}.projects{display:grid;grid-template-columns:repeat(auto-fit,minmax(235px,1fr));gap:14px}.project .num{color:var(--green);font-size:12px;font-weight:800;letter-spacing:.12em}.project h3{margin:10px 0 6px;font-size:18px}.project p{color:var(--muted);font-size:13px;margin:0}.tag{display:inline-block;margin-top:17px;color:#c8d8eb;background:#24344c;border-radius:6px;padding:4px 8px;font-size:11px}
.lower{display:grid;grid-template-columns:1.3fr 1fr;gap:14px;margin-top:28px}.activity p{color:var(--muted);margin:7px 0 0;font-size:13px}.authority{border-left:3px solid var(--green);padding-left:14px;color:#d8e5f3}.foot{margin-top:40px;color:#72849c;font-size:12px}
@media(max-width:700px){.lower{grid-template-columns:1fr}header{align-items:flex-start}}
</style></head>
<body>
<header><div><div class="brand">GREENCO · PLANETARY INITIATIVE</div><div style="font-size:12px;color:#9aabc2;margin-top:4px">Concierge Operations</div></div><div class="status">● SYSTEM ONLINE</div></header>
<main>
<div class="eyebrow">Executive command view</div><h1>Good work starts<br>with clear direction.</h1>
<p class="intro">A central operations workspace for coordinating GreenCo's research, funding, development, and long-range pioneer program. This initial release is a secure-by-design project dashboard foundation.</p>
<div class="metrics">
<div class="metric"><small>Active workspaces</small><strong>04</strong></div><div class="metric"><small>Decision authority</small><strong>Human-led</strong></div><div class="metric"><small>Deployment tier</small><strong>Free</strong></div><div class="metric"><small>Service health</small><strong style="color:var(--green)">Operational</strong></div>
</div>
<h2>Project workspaces</h2>
<div class="projects">
<section class="project"><div class="num">01 / OPERATIONS</div><h3>Concierge</h3><p>Executive coordination, priorities, task routing, operating notes, and progress visibility.</p><span class="tag">Core workspace</span></section>
<section class="project"><div class="num">02 / DISCOVERY</div><h3>Research &amp; Invention</h3><p>Research programs, invention concepts, design iterations, testing plans, and evidence tracking.</p><span class="tag">Research workspace</span></section>
<section class="project"><div class="num">03 / CAPITAL</div><h3>Funding Foundation</h3><p>Funding readiness, resource planning, investor preparation, and controlled financial decisions.</p><span class="tag">Planning workspace</span></section>
<section class="project"><div class="num">04 / EXPLORATION</div><h3>Pioneer Program</h3><p>Long-horizon exploration planning, autonomous investigation concepts, and mission readiness.</p><span class="tag">Mission workspace</span></section>
</div>
<div class="lower">
<section class="activity"><h2>Operating principles</h2><div class="authority">AI may organize information, surface risks, and recommend next steps. Authorized humans retain final decision authority.</div><p>Loss controls and stop conditions should be explicit. Verified gains and strong performance should be recognized. No spending or external commitments are made by this dashboard.</p></section>
<section class="activity"><h2>System activity</h2><p><strong style="color:#edf4fc">Initial release</strong><br>Executive dashboard foundation initialized.</p><p><strong style="color:#edf4fc">Service check</strong><br>Health endpoint available at <code>/health</code>.</p><p><strong style="color:#edf4fc">Next milestone</strong><br>Connect authenticated workflows and persistent activity tracking after review.</p></section>
</div>
<div class="foot">GREENCO CONCIERGE · FOUNDATION RELEASE · Human oversight required for consequential actions.</div>
</main></body></html>"""

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.rstrip("/") == "/health":
            body = json.dumps({"status": "ok", "service": "greenco-concierge"}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
        elif self.path in ("/", "/index.html"):
            body = PAGE.encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
        else:
            body = b'{"error":"not found"}'
            self.send_response(404)
            self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        print("%s - %s" % (self.address_string(), fmt % args))

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "10000"))
    server = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    print("GreenCo Concierge listening on port %s" % port)
    server.serve_forever()
