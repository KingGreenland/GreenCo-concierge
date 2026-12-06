"""Safe, provider-neutral game project planning for GreenCo Concierge.

This module creates structured plans only. It does not generate executable game
code, download assets, run builds, publish games, or access external accounts.
"""
import html
import json
import re

MAX_BRIEF = 4000
PLATFORMS = {"web", "windows", "macos", "linux", "ios", "android", "console", "cross_platform"}
GENRES = {"action", "adventure", "puzzle", "strategy", "role_playing", "simulation", "racing", "sports", "educational", "casual", "sandbox", "other"}


class GameRequestError(ValueError):
    pass


def _clean(value, maximum):
    if not isinstance(value, str):
        return ""
    if any((ord(ch) < 32 and ch not in "\n\r\t") or ord(ch) == 127 for ch in value):
        raise GameRequestError("Game request contains unsupported control characters.")
    return re.sub(r"\s+", " ", value).strip()[:maximum]


def create_game_plan(payload):
    if not isinstance(payload, dict):
        raise GameRequestError("Provide a game project description.")
    concept = _clean(payload.get("concept"), MAX_BRIEF)
    if len(concept) < 12:
        raise GameRequestError("Describe the game idea in at least 12 characters.")
    genre = _clean(payload.get("genre") or "other", 40).lower().replace("-", "_").replace(" ", "_")
    if genre not in GENRES:
        raise GameRequestError("Choose a supported game genre.")
    platform = _clean(payload.get("platform") or "cross_platform", 40).lower().replace("-", "_").replace(" ", "_")
    if platform not in PLATFORMS:
        raise GameRequestError("Choose a supported target platform.")
    audience = _clean(payload.get("audience") or "general audience", 120)
    style = _clean(payload.get("visual_style") or "to be determined", 160)
    scope = _clean(payload.get("scope") or "prototype", 40).lower()
    if scope not in {"prototype", "vertical_slice", "full_game"}:
        raise GameRequestError("Scope must be prototype, vertical_slice, or full_game.")
    import greenco_knowledge_client
    knowledge_context = greenco_knowledge_client.context_for_module(
        "program_creation", "Design a game: " + concept, payload=payload, limit=3
    )
    return {
        "kind": "game_creation_plan",
        "status": "planning_only",
        "concept": concept,
        "genre": genre,
        "target_platform": platform,
        "audience": audience,
        "visual_style": style,
        "scope": scope,
        "knowledge_context": knowledge_context,
        "workflow": [
            "Convert the concept into a game design document, player goals, core loop and acceptance criteria.",
            "Define mechanics, controls, progression, levels, narrative, accessibility and save-state requirements.",
            "Select an engine and platform adapters based on performance, licensing, export and device constraints.",
            "Create a modular project structure, asset list, art direction, audio brief and localization plan.",
            "Generate source code and original assets in an isolated project workspace after runtime activation and approval.",
            "Run unit, gameplay, compatibility, accessibility, performance and security tests.",
            "Prepare platform-specific builds, store metadata, age-rating inputs and release documentation.",
            "Require human approval and applicable IP, licensing, privacy and platform-policy review before publishing."
        ],
        "deliverables": [
            "Game design document and technical architecture",
            "Mechanics and gameplay-system specifications",
            "Source project, build scripts and automated tests (future code-generation stage)",
            "Asset and audio production briefs",
            "Platform compatibility matrix",
            "Build, QA, accessibility and release checklist"
        ],
        "safety_gates": [
            "Use original or properly licensed assets and dependencies.",
            "Do not copy protected characters, worlds, code, music or trade dress.",
            "Apply age-appropriate design, privacy minimization and platform safety requirements.",
            "Sandbox generated code; scan dependencies and secrets; review network and monetization behavior.",
            "No purchase, paid asset acquisition, publication or deployment without explicit approval."
        ],
        "capabilities": {
            "plan_generation": True,
            "source_code_generation": False,
            "code_execution": False,
            "asset_generation": False,
            "build_and_publish": False
        }
    }


def generate_html5_prototype(payload):
    """Generate a self-contained, safe starter game file for browser platforms.

    This is a deterministic playable starter template, not model-generated
    concept-specific game logic or a native platform build.
    """
    plan = create_game_plan(payload)
    if plan["target_platform"] not in {"web", "cross_platform"}:
        raise GameRequestError("The built-in starter project currently targets web or cross-platform browser delivery.")
    title = html.escape(plan["concept"][:100], quote=True)
    concept_js = (
        json.dumps(plan["concept"][:500], ensure_ascii=True)
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
    )
    source = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>GreenCo Game Prototype</title>
<style>
body{margin:0;background:#101b15;color:#eff7ef;font:16px system-ui;display:grid;place-items:center;min-height:100vh}
main{width:min(900px,96vw);text-align:center}canvas{width:100%;max-width:800px;background:#162b20;border:2px solid #9ccc6c;border-radius:12px;touch-action:none}
p{color:#c3d5c7}.score{font-weight:800;color:#baf477}
</style></head>
<body><main>
<h1>""" + title + """</h1>
<p id="concept"></p><p>Move with WASD or arrow keys. Collect the stars. Touch the screen to move on mobile.</p>
<p class="score">Score: <span id="score">0</span> · <button id="restart" type="button">Restart</button></p>
<canvas id="game" width="800" height="480" aria-label="Collect the stars game area"></canvas>
</main>
<script>
"use strict";
const concept = """ + concept_js + """;
document.getElementById("concept").textContent = concept;
const canvas=document.getElementById("game"),ctx=canvas.getContext("2d");
const player={x:80,y:80,r:15,speed:3.4},keys=new Set();
let stars=[],score=0,frame=0,target={x:350,y:240};
function placeStar(){return {x:24+Math.random()*(canvas.width-48),y:24+Math.random()*(canvas.height-48),r:9};}
function reset(){score=0;player.x=80;player.y=80;stars=Array.from({length:7},placeStar);document.getElementById("score").textContent=score;}
addEventListener("keydown",e=>{if(["ArrowUp","ArrowDown","ArrowLeft","ArrowRight"," "].includes(e.key))e.preventDefault();keys.add(e.key.toLowerCase());});
addEventListener("keyup",e=>keys.delete(e.key.toLowerCase()));
canvas.addEventListener("pointerdown",e=>{const r=canvas.getBoundingClientRect();target.x=(e.clientX-r.left)*canvas.width/r.width;target.y=(e.clientY-r.top)*canvas.height/r.height;});
document.getElementById("restart").addEventListener("click",reset);
function tick(){
 if(keys.has("arrowleft")||keys.has("a"))player.x-=player.speed;
 if(keys.has("arrowright")||keys.has("d"))player.x+=player.speed;
 if(keys.has("arrowup")||keys.has("w"))player.y-=player.speed;
 if(keys.has("arrowdown")||keys.has("s"))player.y+=player.speed;
 player.x=Math.max(player.r,Math.min(canvas.width-player.r,player.x));
 player.y=Math.max(player.r,Math.min(canvas.height-player.r,player.y));
 ctx.clearRect(0,0,canvas.width,canvas.height);
 ctx.fillStyle="#baf477";ctx.font="24px system-ui";ctx.fillText("✦",12,30);
 for(const star of stars){ctx.beginPath();ctx.arc(star.x,star.y,star.r,0,Math.PI*2);ctx.fillStyle="#f3d36b";ctx.fill();}
 for(let i=stars.length-1;i>=0;i--){const s=stars[i];if(Math.hypot(player.x-s.x,player.y-s.y)<player.r+s.r){stars.splice(i,1);score++;document.getElementById("score").textContent=score;stars.push(placeStar());}}
 ctx.beginPath();ctx.arc(player.x,player.y,player.r,0,Math.PI*2);ctx.fillStyle="#9dc9f3";ctx.fill();
 ctx.fillStyle="#eff7ef";ctx.font="14px system-ui";ctx.fillText("GreenCo HTML5 starter prototype",12,canvas.height-12);
 requestAnimationFrame(tick);
}
reset();requestAnimationFrame(tick);
</script></body></html>"""
    return {
        "filename": "greenco-game-prototype.html",
        "language": "HTML5",
        "source": source,
        "template": "2D collect-the-stars starter",
        "knowledge_context": plan["knowledge_context"],
        "note": "Playable starter scaffold only; replace mechanics, art, audio and systems for the requested game."
    }
