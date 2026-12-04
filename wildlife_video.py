"""Procedural wildlife-action video generator for GreenCo.

Creates a continuous animated stream scene with a moose walking upstream,
slipping on wet rocks, regaining balance, and attempting the bank. Pillow
renders each frame; FFmpeg encodes the frame stream to H.264. This is a
deterministic procedural animation, not a claim of photorealistic AI video.
"""
from __future__ import annotations

import math
import shutil
import subprocess
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFilter

VERSION = "greenco.wildlife-video.v1"
WIDTH, HEIGHT, FPS = 1280, 720, 24
MAX_DURATION = 12.0


class WildlifeVideoError(ValueError):
    """Invalid scene configuration or unavailable rendering dependency."""


def _clamp(value: float, low: float = 0.0, high: float = 255.0) -> int:
    return int(max(low, min(high, value)))


def _ease(value: float) -> float:
    value = max(0.0, min(1.0, value))
    return value * value * (3.0 - 2.0 * value)


def _line(draw: ImageDraw.ImageDraw, points: list[tuple[float, float]], fill: tuple[int, int, int], width: int) -> None:
    draw.line(points, fill=fill, width=width, joint="curve")


def _background(frame: Image.Image, t: float) -> None:
    draw = ImageDraw.Draw(frame)
    # Soft sunrise sky: gentle gradients, restrained color and no hard HDR edges.
    for y in range(0, 390, 3):
        p = y / 390
        color = (_clamp(110 + 82*p), _clamp(145 + 45*p), _clamp(174 + 12*p))
        draw.rectangle((0, y, WIDTH, y+3), fill=color)
    # Distant mountain forms, softened to sit behind the action.
    draw.polygon([(0,330),(125,235),(225,292),(355,190),(520,300),(660,220),(810,305),(970,210),(1130,300),(1280,235),(1280,430),(0,430)], fill=(104,119,119))
    draw.polygon([(245,292),(355,190),(450,274),(390,251),(355,262),(326,245)], fill=(211,215,208))
    draw.polygon([(845,306),(970,210),(1080,287),(1010,263),(970,275),(938,250)], fill=(202,207,201))
    # Tree line is intentionally simplified and softly textured at this distance.
    for x in range(-20, WIDTH+50, 44):
        base = 405 + 7*math.sin(x*.018)
        h = 75 + 15*math.sin(x*.031+1)
        color = (47,78,68) if x % 3 else (54,83,71)
        draw.polygon([(x-22,base),(x,base-h),(x+24,base)], fill=color)
        draw.polygon([(x-17,base-h*.55),(x,base-h*1.25),(x+18,base-h*.55)], fill=(59,91,76))
    # Far bank and near bank frame the flowing channel.
    draw.polygon([(0,390),(180,380),(340,402),(500,385),(680,399),(850,376),(1030,395),(1280,375),(1280,470),(0,470)], fill=(76,105,76))
    draw.polygon([(0,600),(190,570),(365,600),(560,580),(770,610),(990,578),(1280,600),(1280,720),(0,720)], fill=(63,83,62))
    # Atmospheric haze along the far waterline.
    haze = Image.new("RGBA", frame.size, (0,0,0,0))
    hd = ImageDraw.Draw(haze)
    hd.rectangle((0,390,WIDTH,448), fill=(231,222,194,42))
    haze = haze.filter(ImageFilter.GaussianBlur(18))
    frame.alpha_composite(haze)


def _water(draw: ImageDraw.ImageDraw, t: float) -> None:
    # Broad current bands and moving specular streaks: water advances downstream.
    draw.polygon([(0,420),(1280,405),(1280,640),(0,630)], fill=(55,112,125))
    for i in range(32):
        y = 430 + i*6
        phase = (t*82 + i*37) % (WIDTH+260)
        x = WIDTH - phase
        length = 38 + (i % 5)*18
        shade = (105,157,161) if i % 4 else (166,190,178)
        draw.line((x,y,x+length,y+math.sin(t*2+i)*2), fill=shade, width=1+(i%3==0))
    # White broken water around the upstream rocks.
    for i in range(15):
        x = (i*93 + int(t*95)) % 1450 - 80
        y = 545 + int(13*math.sin(i*1.7+t*2))
        draw.arc((x,y,x+42,y+13), 190, 345, fill=(203,216,205), width=2)


def _rocks(draw: ImageDraw.ImageDraw) -> None:
    # Smooth, low-frequency boulder shapes; restrained detail as requested.
    rocks = [
        (80,560,235,650),(270,545,405,627),(475,565,620,650),
        (690,550,830,630),(900,565,1055,650),(1090,535,1240,620),
        (360,410,470,470),(650,400,770,470),(1010,405,1120,465)
    ]
    for i, (x0,y0,x1,y1) in enumerate(rocks):
        base = (91+i%3*5, 99+i%2*7, 91+i%4*3)
        draw.ellipse((x0,y0,x1,y1), fill=base, outline=(119,127,113), width=2)
        draw.arc((x0+10,y0+7,x1-12,y1-10), 195, 310, fill=(145,151,132), width=2)


def _moose(draw: ImageDraw.ImageDraw, x: float, ground: float, t: float, phase: str) -> None:
    # Motion is pose-driven and continuous: gait -> stumble -> recovery -> climb.
    walk = min(1.0, max(0.0, t/3.5))
    slip = _ease((t-3.2)/1.15)
    recover = _ease((t-4.35)/1.25)
    climb = _ease((t-5.6)/2.0)
    body_angle = -8*slip*(1-recover) + 5*climb
    bob = 4*math.sin(t*5.8)*(1-slip) + 7*slip*(1-recover)
    cx, cy = x, ground - 82 + bob
    # Body and shoulder silhouette in warm dark brown, softly shaded.
    body_box = (cx-88,cy-48,cx+66,cy+32)
    draw.ellipse(body_box, fill=(91,58,37), outline=(68,48,35), width=3)
    draw.ellipse((cx+26,cy-53,cx+93,cy+22), fill=(101,65,39))
    # Neck rises toward a long muzzle; head lowers slightly during the slip.
    head_drop = 17*slip*(1-recover) - 9*climb
    draw.polygon([(cx+48,cy-35),(cx+76,cy-102+head_drop),(cx+111,cy-118+head_drop),(cx+123,cy-91+head_drop),(cx+92,cy-67),(cx+86,cy+2)], fill=(102,66,39))
    draw.ellipse((cx+98,cy-116+head_drop,cx+145,cy-88+head_drop), fill=(91,57,36))
    draw.ellipse((cx+129,cy-105+head_drop,cx+134,cy-100+head_drop), fill=(24,22,18))
    # Broad palmate antlers with curved tines.
    antler_base=(cx+88,cy-108+head_drop)
    _line(draw,[antler_base,(cx+68,cy-139+head_drop),(cx+48,cy-155+head_drop),(cx+31,cy-151+head_drop)],(87,65,43),5)
    _line(draw,[(cx+57,cy-147+head_drop),(cx+56,cy-166+head_drop),(cx+45,cy-176+head_drop)],(87,65,43),4)
    _line(draw,[(cx+48,cy-155+head_drop),(cx+30,cy-168+head_drop),(cx+19,cy-164+head_drop)],(87,65,43),4)
    _line(draw,[antler_base,(cx+111,cy-143+head_drop),(cx+133,cy-156+head_drop),(cx+151,cy-149+head_drop)],(87,65,43),5)
    _line(draw,[(cx+122,cy-149+head_drop),(cx+128,cy-169+head_drop),(cx+141,cy-177+head_drop)],(87,65,43),4)
    _line(draw,[(cx+133,cy-156+head_drop),(cx+154,cy-168+head_drop),(cx+166,cy-164+head_drop)],(87,65,43),4)
    # Four articulated legs with phase-offset strides; front legs splay in slip.
    for index, offset in enumerate((-57,-18,37,65)):
        front = index >= 2
        stride = math.sin(t*6.0 + index*1.7) * 15 * (1-slip)
        knee_x = cx + offset + stride*.35
        hip_y = cy + (12 if front else 15)
        foot_x = cx + offset + stride
        foot_y = ground + (15 if front else 8)
        if 3.15 < t < 4.65 and front:
            spread = (1 if index == 2 else -1) * 32 * math.sin(math.pi*min(1,(t-3.15)/1.5))
            knee_x += spread
            foot_x += spread*1.7
            foot_y += 23*math.sin(math.pi*min(1,(t-3.15)/1.5))
        if t >= 5.4 and front:
            foot_x -= 27*climb
            foot_y -= 25*climb
        if t >= 6.0 and not front:
            foot_x -= 12*climb
            foot_y -= 7*climb
        leg_color=(68,47,34)
        _line(draw,[(cx+offset,hip_y),(knee_x,ground-18),(foot_x,foot_y)],leg_color,11)
        draw.ellipse((foot_x-8,foot_y-4,foot_x+9,foot_y+4), fill=(39,34,29))


def render_moose_stream_video(
    output_path: str | Path,
    *,
    duration_seconds: float = 8.0,
    profile: str = "preview",
    ffmpeg_path: str | None = None,
) -> dict[str, Any]:
    """Render the complete upstream-moose action to an H.264 MP4."""
    if isinstance(duration_seconds, bool) or not 4.0 <= float(duration_seconds) <= MAX_DURATION:
        raise WildlifeVideoError("Duration must be between 4 and 12 seconds.")
    if profile not in {"preview", "standard"}:
        raise WildlifeVideoError("Choose preview or standard profile.")
    ffmpeg = ffmpeg_path or shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("FFmpeg is required for video export.")
    target = Path(output_path).resolve()
    if target.exists():
        raise FileExistsError("Choose a new output filename; existing videos are never overwritten.")
    target.parent.mkdir(parents=True, exist_ok=True)
    width, height = (1280,720) if profile == "preview" else (1920,1080)
    frames = max(1, int(float(duration_seconds)*FPS))
    command = [
        ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{WIDTH}x{HEIGHT}",
        "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264",
        "-preset", "veryfast" if profile == "preview" else "medium",
        "-crf", "20" if profile == "preview" else "18",
        "-vf", f"scale={width}:{height}", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(target),
    ]
    process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    try:
        for frame_no in range(frames):
            t = frame_no/FPS
            frame = Image.new("RGBA", (WIDTH,HEIGHT), (0,0,0,255))
            _background(frame,t)
            draw = ImageDraw.Draw(frame)
            _water(draw,t)
            _rocks(draw)
            # The moose advances from right to left, toward the upper bank.
            x = 950 - 54*min(t/3.5,1.0) - 18*_ease((t-5.6)/2.0)
            ground = 558 - 17*_ease((t-5.6)/2.0)
            _moose(draw,x,ground,t,"action")
            # Subtle water spray follows the hooves at the stumble, not random noise.
            if 3.2 <= t <= 4.8:
                strength = math.sin(math.pi*(t-3.2)/1.6)
                for i in range(9):
                    sx=x+45+i*7
                    sy=ground-4-int(strength*(i%4)*5)
                    draw.ellipse((sx,sy,sx+3,sy+3),fill=(205,218,211))
            # Gentle atmospheric softness; preserve the focal subject's edges.
            frame = frame.convert("RGB")
            if process.stdin is None:
                raise RuntimeError("FFmpeg input stream was not created.")
            process.stdin.write(frame.tobytes())
        process.stdin.close()
        stderr = process.stderr.read() if process.stderr else b""
        code = process.wait(timeout=180)
        if code != 0 or not target.is_file() or target.stat().st_size < 1000:
            target.unlink(missing_ok=True)
            raise RuntimeError("FFmpeg failed to encode the wildlife animation: " + stderr.decode("utf-8","replace")[-800:])
    except Exception:
        if process.poll() is None:
            process.kill()
            process.wait()
        target.unlink(missing_ok=True)
        raise
    return {
        "version": VERSION,
        "status": "rendered",
        "output_file": str(target),
        "duration_seconds": frames/FPS,
        "fps": FPS,
        "resolution": f"{width}x{height}",
        "codec": "h264",
        "animation": ["moose_upstream_walk","wet_rock_slip","balance_recovery","bank_climb_attempt"],
        "water_motion": "animated_current_and_surface_ripples",
        "visual_style": "natural_color_soft_background_restrained_surface_detail",
        "render_type": "procedural_2d_character_animation",
        "photorealistic": False,
        "published": False,
    }


def main() -> int:
    """Command-line entry point for a local GreenCo wildlife video render."""
    import argparse
    import json

    parser = argparse.ArgumentParser(description="Render GreenCo's animated moose-and-stream demonstration.")
    parser.add_argument("--output", required=True, help="New MP4 output path; existing files are protected.")
    parser.add_argument("--duration", type=float, default=8.0, help="Clip duration in seconds (4-12).")
    parser.add_argument("--profile", choices=("preview", "standard"), default="preview")
    args = parser.parse_args()
    result = render_moose_stream_video(args.output, duration_seconds=args.duration, profile=args.profile)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
