"""Higher-detail, performance-oriented procedural wildlife renderer.

This is a stylized naturalistic 2.5D illustration renderer, not photorealistic
video synthesis. Static scenery is cached once; animated layers are composed
per frame to reduce repeated drawing work.
"""
from __future__ import annotations

import math
import shutil
import subprocess
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFilter

VERSION = "greenco.wildlife-video.v2"
WIDTH, HEIGHT, FPS = 960, 540, 24
MAX_DURATION = 12.0


class RendererError(ValueError):
    pass


def _clamp(v: float) -> int:
    return max(0, min(255, int(v)))


def _ease(v: float) -> float:
    v = max(0.0, min(1.0, v))
    return v * v * (3 - 2 * v)


def _gradient(size: tuple[int, int], top: tuple[int, int, int], bottom: tuple[int, int, int]) -> Image.Image:
    w, h = size
    image = Image.new("RGB", size)
    draw = ImageDraw.Draw(image)
    for y in range(h):
        p = y / max(1, h - 1)
        color = tuple(_clamp(a + (b - a) * p) for a, b in zip(top, bottom))
        draw.line((0, y, w, y), fill=color)
    return image


def _make_background() -> Image.Image:
    bg = _gradient((WIDTH, HEIGHT), (91, 129, 151), (202, 190, 153)).convert("RGBA")
    d = ImageDraw.Draw(bg, "RGBA")
    # Distant ridgelines and layered conifer forest.
    d.polygon([(0,230),(110,145),(205,220),(320,125),(450,226),(580,150),(730,230),(860,150),(960,220),(960,340),(0,340)], fill=(104,119,112,255))
    d.polygon([(0,260),(140,190),(260,260),(390,180),(540,260),(700,185),(840,260),(960,200),(960,360),(0,360)], fill=(75,99,83,255))
    for x in range(-15, WIDTH + 30, 24):
        h = 42 + ((x * 17) % 39)
        base = 335 + int(5 * math.sin(x * .02))
        shade = 38 + (x * 7 % 20)
        d.polygon([(x-17,base),(x,base-h),(x+17,base)], fill=(shade,75,57,255))
        d.polygon([(x-14,base-h*.48),(x,base-h*1.23),(x+14,base-h*.48)], fill=(shade+8,88,64,255))
    # River banks and stones.
    d.polygon([(0,320),(160,308),(310,325),(480,310),(650,326),(820,305),(960,318),(960,540),(0,540)], fill=(73,91,65,255))
    d.polygon([(0,368),(160,354),(320,370),(490,352),(660,372),(820,350),(960,362),(960,455),(0,455)], fill=(53,105,116,255))
    d.polygon([(0,448),(170,425),(340,452),(520,430),(700,455),(850,430),(960,446),(960,540),(0,540)], fill=(58,76,57,255))
    # Soft atmospheric haze and distant light.
    haze = Image.new("RGBA", bg.size, (0,0,0,0))
    hd = ImageDraw.Draw(haze)
    hd.ellipse((650,40,900,230), fill=(255,226,174,34))
    hd.rectangle((0,290,WIDTH,370), fill=(225,220,190,30))
    bg = Image.alpha_composite(bg, haze.filter(ImageFilter.GaussianBlur(22)))
    return bg


def _draw_water(layer: Image.Image, t: float) -> None:
    d = ImageDraw.Draw(layer, "RGBA")
    for i in range(44):
        y = 365 + i * 1.65
        x = (i * 71 - t * (80 + i % 5 * 11)) % (WIDTH + 100) - 50
        length = 18 + (i % 7) * 10
        alpha = 65 + (i * 13 % 90)
        d.line((x,y,x+length,y-1.2*math.sin(t*2+i)), fill=(190,218,210,alpha), width=1+(i%4==0))
    # Foam and wakes travel around fixed rocks.
    for i in range(18):
        x = (i*59 + int(t*67)) % (WIDTH+40)-20
        y = 425 + int(8*math.sin(i*1.3+t*2.2))
        d.arc((x,y,x+28,y+9), 185, 345, fill=(232,239,220,145), width=2)


def _draw_moose(layer: Image.Image, t: float) -> None:
    d = ImageDraw.Draw(layer, "RGBA")
    walk = math.sin(t*5.7)
    slip = _ease((t-3.1)/1.0) * (1-_ease((t-4.3)/1.0))
    climb = _ease((t-5.5)/2.1)
    x = 680 - 35*min(t/3.4,1) - 14*climb
    ground = 424 - 18*climb
    bob = 2.8*walk*(1-slip) + 6*slip
    cy = ground - 76 + bob
    # Cast shadow and four articulated legs with joints/hooves.
    d.ellipse((x-86,ground-2,x+100,ground+14), fill=(24,37,29,80))
    for i, off in enumerate((-48,-20,32,58)):
        phase = math.sin(t*5.7+i*1.65) * 12 * (1-slip)
        hip = (x+off, cy+12)
        knee = (x+off+phase*.4, ground-28+slip*10)
        foot = (x+off+phase, ground+4+slip*13*math.sin(t*2))
        if i >= 2 and slip > .05:
            foot = (foot[0]+(1 if i==2 else -1)*slip*23, foot[1]+slip*9)
        if climb and i >= 2:
            foot = (foot[0]-19*climb, foot[1]-22*climb)
        d.line((hip,knee,foot), fill=(59,39,28,255), width=10, joint="curve")
        d.ellipse((foot[0]-7,foot[1]-3,foot[0]+8,foot[1]+4), fill=(32,29,25,255))
        d.ellipse((knee[0]-4,knee[1]-4,knee[0]+4,knee[1]+4), fill=(81,52,34,255))
    # Torso: overlapping shaded ellipses create a less geometric silhouette.
    d.ellipse((x-78,cy-43,x+71,cy+34), fill=(88,54,34,255))
    d.ellipse((x-64,cy-38,x+61,cy+27), fill=(112,70,42,255))
    d.ellipse((x-45,cy-30,x+42,cy+21), fill=(125,80,48,110))
    # Neck and head profile.
    head_y = cy-88 + slip*12 - climb*7
    d.polygon([(x+34,cy-27),(x+54,head_y+31),(x+93,head_y+9),(x+116,head_y+22),(x+100,head_y+48),(x+65,cy+2)], fill=(103,65,39,255))
    d.ellipse((x+77,head_y+2,x+126,head_y+35), fill=(96,59,36,255))
    d.ellipse((x+112,head_y+16,x+117,head_y+21), fill=(12,13,12,255))
    d.ellipse((x+123,head_y+24,x+130,head_y+28), fill=(42,29,23,255))
    # Ear, muzzle highlight and broad palmate antlers.
    d.ellipse((x+53,head_y+11,x+78,head_y+24), fill=(75,44,30,255))
    d.ellipse((x+100,head_y+26,x+125,head_y+34), fill=(139,93,62,150))
    antler=(x+82,head_y+5)
    d.line([antler,(x+69,head_y-18),(x+49,head_y-30),(x+29,head_y-26)], fill=(83,64,43,255), width=6)
    d.line([(x+54,head_y-28),(x+51,head_y-48),(x+40,head_y-57)], fill=(83,64,43,255), width=4)
    d.line([(x+46,head_y-29),(x+28,head_y-43),(x+14,head_y-40)], fill=(83,64,43,255), width=4)
    d.line([antler,(x+103,head_y-18),(x+125,head_y-30),(x+143,head_y-23)], fill=(83,64,43,255), width=6)
    d.line([(x+119,head_y-27),(x+126,head_y-46),(x+140,head_y-52)], fill=(83,64,43,255), width=4)
    d.line([(x+128,head_y-29),(x+148,head_y-40),(x+160,head_y-34)], fill=(83,64,43,255), width=4)
    # Fine coat strokes, restrained and deterministic to avoid flicker.
    for i in range(95):
        px = x-67 + (i*29 % 132)
        py = cy-31 + (i*17 % 49)
        d.line((px,py,px+3,py-1), fill=(173,121,78,45), width=1)


def render_wildlife_video_v2(
    output_path: str | Path, *, duration_seconds: float = 8.0,
    profile: str = "preview", ffmpeg_path: str | None = None,
) -> dict[str, Any]:
    if isinstance(duration_seconds, bool) or not 4 <= float(duration_seconds) <= MAX_DURATION:
        raise RendererError("Duration must be between 4 and 12 seconds.")
    if profile not in {"preview", "standard"}:
        raise RendererError("Choose preview or standard profile.")
    ffmpeg = ffmpeg_path or shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("FFmpeg is required.")
    target = Path(output_path).resolve()
    if target.exists():
        raise FileExistsError("Output already exists; choose a new path.")
    target.parent.mkdir(parents=True, exist_ok=True)
    out_w, out_h = (960,540) if profile == "preview" else (1920,1080)
    background = _make_background()
    frames = int(float(duration_seconds)*FPS)
    command = [ffmpeg,"-hide_banner","-loglevel","error","-y","-f","rawvideo",
        "-pix_fmt","rgb24","-s",f"{WIDTH}x{HEIGHT}","-r",str(FPS),"-i","-",
        "-an","-c:v","libx264","-preset","ultrafast" if profile=="preview" else "veryfast",
        "-crf","21","-vf",f"scale={out_w}:{out_h}","-pix_fmt","yuv420p",
        "-movflags","+faststart",str(target)]
    proc = subprocess.Popen(command,stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
    try:
        for frame_no in range(frames):
            t=frame_no/FPS
            frame=background.copy()
            water=Image.new("RGBA",(WIDTH,HEIGHT),(0,0,0,0))
            _draw_water(water,t)
            frame=Image.alpha_composite(frame,water)
            subject=Image.new("RGBA",(WIDTH,HEIGHT),(0,0,0,0))
            _draw_moose(subject,t)
            frame=Image.alpha_composite(frame,subject).convert("RGB")
            if proc.stdin is None:
                raise RuntimeError("FFmpeg input unavailable")
            proc.stdin.write(frame.tobytes())
        proc.stdin.close()
        stderr=proc.stderr.read() if proc.stderr else b""
        code=proc.wait(timeout=180)
        if code or not target.is_file() or target.stat().st_size<1000:
            raise RuntimeError("Video encoding failed: "+stderr.decode("utf-8","replace")[-600:])
    except Exception:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        target.unlink(missing_ok=True)
        raise
    return {"version":VERSION,"status":"rendered","output_file":str(target),
        "duration_seconds":frames/FPS,"fps":FPS,"resolution":f"{out_w}x{out_h}",
        "codec":"h264","render_type":"cached_background_procedural_2_5d_illustration",
        "photorealistic":False,"published":False,
        "optimization":"static background cached; animated water and subject layered per frame"}
