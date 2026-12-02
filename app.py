import json
import os
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

STARTED_AT = time.time()
VERSION = "0.3.0"

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>GreenCo Concierge | Foundation Dashboard</title>
<style>
:root{color-scheme:dark;--bg:#0b1220;--panel:#121d30;--line:#26364e;--muted:#9aabc2;--green:#67d5a5;--blue:#8bbcff}
*{box-sizing:border-box}body{margin:0;background:radial-gradient(circle at 80% 0,#17314a 0,transparent 35%),var(--bg);color:#edf4fc;font:15px/1.5 Inter,system-ui,Arial,sans-serif}
header{padding:26px clamp(20px,5vw,64px);border-bottom:1px solid var(--line);display:flex;justify-content:space-between;align-items:center;gap:16px;flex-wrap:wrap}
.brand{font-size:13px;letter-spacing:.18em;color:var(--green);font-weight:800}.status{border:1px solid var(--line);color:var(--muted);border-radius:99px;padding:6px 12px;font-size:12px}
main{max-width:1200px;margin:auto;padding:42px clamp(20px,5vw,64px) 70px}.eyebrow{color:var(--blue);text-transform:uppercase;letter-spacing:.16em;font-size:11px;font-weight:700}
h1{font-size:clamp(34px,5vw,56px);line-height:1.05;margin:10px 0 12px;letter-spacing:-.04em}.intro{color:var(--muted);max-width:720px;margin:0 0 32px}
.metrics{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:14px;margin:28px 0 40px}.metric,.project,.activity{background:linear-gradient(145deg,#16243a,#101a2b);border:1px solid var(--line);border-radius:16px;padding:20px}.metric small{display:block;color:var(--muted);font-size:12px}.metric strong{display:block;font-size:23px;margin-top:8px}
h2{font-size:19px;margin:0 0 16px}.projects{display:grid;grid-template-columns:repeat(auto-fit,minmax(235px,1fr));gap:14px}.project .num{color:var(--green);font-size:12px;font-weight:800;letter-spacing:.12em}.project h3{margin:10px 0 6px;font-size:18px}.project p{color:var(--muted);font-size:13px;margin:0}.tag{display:inline-block;margin-top:17px;color:#c8d8eb;background:#24344c;border-radius:6px;padding:4px 8px;font-size:11px}
.lower{display:grid;grid-template-columns:1.3fr 1fr;gap:14px;margin-top:28px}.activity p{color:var(--muted);margin:7px 0 0;font-size:13px}.authority{border-left:3px solid var(--green);padding-left:14px;color:#d8e5f3}.foot{margin-top:40px;color:#72849c;font-size:12px}
@media(max-width:700px){.lower{grid-template-columns:1fr}header{align-items:flex-start}}
</style></head>
<body>
<header><div><div class="brand">GREENCO · PLANETARY INITIATIVE</div><div style="font-size:12px;color:#9aabc2;margin-top:4px">Concierge Foundation</div></div><div class="status" id="health">● CHECKING SERVICE…</div></header>
<main>
<div class="eyebrow">Foundation dashboard · Release 0.2.1</div><h1>Build deliberately.<br>Verify every step.</h1>
<p class="intro">The GreenCo Concierge foundation dashboard organizes the initiative's major work areas. These are planning sections, not yet independent operational workspaces. Features will be activated incrementally and tested before being represented as working.</p>
<p><a class="tag" href="/programs">Open GreenCo AI Programs &amp; working demonstrations</a></p>
<div class="metrics">
<div class="metric"><small>Project areas</small><strong>04</strong></div><div class="metric"><small>Decision authority</small><strong>Human-led</strong></div><div class="metric"><small>Hosting tier</small><strong>Render Free</strong></div><div class="metric"><small>Live process check</small><strong id="uptime">Checking…</strong></div>
</div>
<h2>Project areas</h2>
<div class="projects">
<section class="project"><div class="num">01 / OPERATIONS</div><h3>Concierge</h3><p>Planned coordination, priority management, task routing, operating notes, and progress tracking. These workflows are not active yet.</p><span class="tag">Foundation / not yet active</span></section>
<section class="project"><div class="num">02 / DISCOVERY</div><h3>Research &amp; Invention</h3><p>Planned research records, invention concepts, design iterations, test plans, and evidence tracking.</p><span class="tag">Planning area</span></section>
<section class="project"><div class="num">03 / CAPITAL</div><h3>Funding Foundation</h3><p>Planned funding readiness, resource planning, investor preparation, and controlled financial decisions.</p><span class="tag">Planning area</span></section>
<section class="project"><div class="num">04 / EXPLORATION</div><h3>Pioneer Program</h3><p>Planned exploration research, autonomous investigation concepts, and mission-readiness development.</p><span class="tag">Planning area</span></section>
</div>

<h2>Connected GreenCo sites</h2>
<div class="projects">
<section class="project"><div class="num">01 / CENTRAL CONCIERGE</div><h3>GreenCo Concierge</h3><p>This dashboard and service. Foundation release 0.2.1 source; live deployment revision still requires verification.</p><a class="tag" href="https://greenco-concierge.onrender.com" target="_blank" rel="noopener noreferrer">Open Concierge</a></section>
<section class="project"><div class="num">02 / OPEN DISCOVERY</div><h3>Open Discovery Initiative</h3><p>Existing Hugging Face Space for research discovery and human–AI collaboration. External runtime status is not currently verified.</p><a class="tag" href="https://huggingface.co/spaces/KingGreenland/OpenDiscoveryInitiative" target="_blank" rel="noopener noreferrer">Open Space</a></section>
<section class="project"><div class="num">03 / GREENCO GLOBAL</div><h3>GreenCo Global Space</h3><p>Existing Hugging Face workspace identified in project records. Direct Space slug still needs verification; open the account page to locate it.</p><a class="tag" href="/huggingface">Open GreenCo Hugging Face workspace</a></section>
</div>
<div class="lower">
<section class="activity"><h2>Operating principles</h2><div class="authority">AI may organize information, surface risks, and recommend next steps. Authorized humans retain final decision authority.</div><p>Loss controls and stop conditions should be explicit. Verified gains and strong performance should be recognized. No spending or external commitments are made by this dashboard.</p></section>
<section class="activity"><h2>Development status</h2><p><strong style="color:#edf4fc">Working now</strong><br>Dashboard delivery and live process-health endpoint.</p><p><strong style="color:#edf4fc">Not implemented</strong><br>Accounts, database, AI agent, task engine, and persistent records.</p><p><strong style="color:#edf4fc">Next engineering phase</strong><br>Define and implement the first authenticated, persistent workflow.</p></section>
</div>
<div class="foot">GREENCO CONCIERGE · FOUNDATION RELEASE · Do not enter confidential information. Human oversight required for consequential actions.</div>
</main>
<script>
async function refreshHealth(){
  const badge=document.getElementById("health");
  const uptime=document.getElementById("uptime");
  try{
    const response=await fetch("/api/status",{cache:"no-store"});
    if(!response.ok) throw new Error("HTTP "+response.status);
    const data=await response.json();
    badge.textContent="● SERVICE RESPONDING";
    badge.style.color="var(--green)";
    uptime.textContent=Math.floor(data.uptime_seconds/60)+"m "+(data.uptime_seconds%60)+"s";
  }catch(error){
    badge.textContent="● STATUS UNAVAILABLE";
    badge.style.color="#ffb4a8";
    uptime.textContent="Unverified";
  }
}
refreshHealth();
setInterval(refreshHealth,30000);
</script>
</body></html>"""


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = self.path.split("?", 1)[0].rstrip("/") or "/"
        if path == "/huggingface":
            self.send_response(302)
            self.send_header("Location", "https://huggingface.co/KingGreenland")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            return
        if path == "/health":
            body = json.dumps({"status": "ok", "service": "greenco-concierge", "version": VERSION}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
        elif path == "/api/status":
            body = json.dumps({
                "status": "ok",
                "service": "greenco-concierge",
                "version": VERSION,
                "uptime_seconds": int(time.time() - STARTED_AT),
                "capabilities": {
                    "dashboard": True,
                    "live_process_health": True,
                    "authentication": False,
                    "persistent_storage": False,
                    "ai_concierge_agent": False,
                    "task_management": False,
                    "local_program_demos": True,
                    "paid_ai_api": False
                }
            }).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
        elif path == "/programs":
            try:
                with open(os.path.join(os.path.dirname(__file__), "programs.html"), "rb") as program_file:
                    body = program_file.read()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
            except OSError:
                body = b'{"error":"programs unavailable"}'
                self.send_response(503)
                self.send_header("Content-Type", "application/json; charset=utf-8")
        elif path in ("/", "/index.html"):
            body = PAGE.encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
        else:
            body = b'{"error":"not found"}'
            self.send_response(404)
            self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        print("%s - %s" % (self.address_string(), fmt % args))


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "10000"))
    server = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    print("GreenCo Concierge v%s listening on port %s" % (VERSION, port))
    server.serve_forever()
