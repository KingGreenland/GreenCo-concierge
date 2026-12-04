"""Create original, deterministic observation artwork and a short review clip.

The first scene is a procedural landscape study, not a photorealistic generator.
It creates an owned PPM image locally and optionally hands it to the existing
FFmpeg renderer. No network assets, external model, or paid service is used.
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any


def _noise(x: int, y: int, seed: int) -> float:
    # Stable integer hash; repeatable across Python versions and machines.
    n = (x * 374761393 + y * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFFFFFF) / 4294967295.0


def _smooth_noise(x: float, y: float, scale: float, seed: int) -> float:
    """Bilinearly interpolated value noise with smooth cell transitions."""
    gx, gy = x / scale, y / scale
    x0, y0 = math.floor(gx), math.floor(gy)
    tx, ty = gx - x0, gy - y0
    tx = tx * tx * (3 - 2 * tx)
    ty = ty * ty * (3 - 2 * ty)
    a = _noise(x0, y0, seed)
    b = _noise(x0 + 1, y0, seed)
    c = _noise(x0, y0 + 1, seed)
    d = _noise(x0 + 1, y0 + 1, seed)
    top = a * (1 - tx) + b * tx
    bottom = c * (1 - tx) + d * tx
    return top * (1 - ty) + bottom * ty


def _fractal_noise(x: float, y: float, seed: int) -> float:
    """Layer broad forms and fine texture without a single harsh noise scale."""
    return (
        0.58 * _smooth_noise(x, y, 150, seed)
        + 0.28 * _smooth_noise(x, y, 48, seed + 11)
        + 0.14 * _smooth_noise(x, y, 13, seed + 23)
    )


def create_observation_picture(
    output_path: str | Path,
    *,
    width: int = 1280,
    height: int = 720,
    seed: int = 17,
) -> dict[str, Any]:
    """Create an original layered sunrise-lake scene as a P6 PPM image."""
    if isinstance(width, bool) or isinstance(height, bool) or not (320 <= width <= 1920 and 180 <= height <= 1080):
        raise ValueError("Picture dimensions must be within 320x180 and 1920x1080.")
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("seed must be an integer.")
    target = Path(output_path).resolve()
    if target.exists():
        raise FileExistsError("Choose a new filename; observation pictures are never overwritten.")
    target.parent.mkdir(parents=True, exist_ok=True)
    horizon = int(height * 0.56)
    sun_x, sun_y = width * 0.73, height * 0.34
    sun_radius = min(width, height) * 0.075

    with target.open("wb") as image:
        image.write(f"P6\n{width} {height}\n255\n".encode("ascii"))
        for y in range(height):
            row = bytearray()
            for x in range(width):
                nx, ny = x / width, y / height
                broad_texture = _fractal_noise(x, y, seed) - 0.5\n                grain = broad_texture * 2.2 + (_noise(x, y, seed + 101) - 0.5) * 0.8
                if y < horizon:
                    # Cool upper sky gradually warms near the horizon.
                    t = y / max(1, horizon)
                    r = 37 + 154 * (t ** 2.2)
                    g = 79 + 91 * (t ** 1.7)
                    b = 125 + 48 * (1 - t)
                    cloud = max(0.0, math.sin(nx * 31 + math.sin(ny * 18)) - 0.78)
                    cloud *= max(0.0, 1 - abs(t - 0.48) * 2.2)
                    r += cloud * 32
                    g += cloud * 28
                    b += cloud * 20
                    distance = math.hypot(x - sun_x, y - sun_y)
                    if distance < sun_radius * 1.9:
                        glow = max(0.0, 1 - distance / (sun_radius * 1.9))
                        r += 45 * glow
                        g += 28 * glow
                        b += 8 * glow
                    if distance < sun_radius:
                        r, g, b = 255, 226, 173
                elif y < int(height * 0.69):
                    # Distant ridge and a softer middle ridge establish depth.
                    ridge_a = horizon + 22 * math.sin(nx * 8.5) + 13 * math.sin(nx * 19 + 1)
                    ridge_b = horizon + 54 + 20 * math.sin(nx * 7 + 2) + 9 * math.sin(nx * 23)
                    if y < ridge_a:
                        r, g, b = 76, 91, 91
                    elif y < ridge_b:
                        r, g, b = 62, 91, 83
                    else:
                        t = (y - horizon) / max(1, height - horizon)
                        r, g, b = 61 - 15 * t, 112 - 22 * t, 126 - 17 * t
                else:
                    # Lake with horizon reflection and restrained wind ripples.
                    t = (y - height * 0.69) / (height * 0.31)
                    reflection = max(0.0, 1 - abs(nx - 0.73) * 13) * max(0.0, 1 - t * 1.3)
                    ripple_band = math.sin(y * 0.19 + x * 0.012 + _smooth_noise(x, y, 90, seed + 67) * 2.1)\n                    ripple = ripple_band * 1.6 + (_smooth_noise(x, y, 24, seed + 71) - 0.5) * 2.0
                    r = 34 + 20 * t + 72 * reflection + ripple
                    g = 82 + 23 * t + 46 * reflection + ripple
                    b = 99 + 20 * t + 20 * reflection + ripple
                    if _fractal_noise(x, y, seed + 9) > 0.78:
                        r += 12
                        g += 12
                        b += 10
                # Foreground shore and grass silhouettes frame the water.
                shore = height * 0.91 + 11 * math.sin(nx * 10) + 7 * math.sin(nx * 27 + 1)
                if y > shore:
                    texture = _noise(x, y, seed + 31)
                    r, g, b = 31 + 17 * texture, 53 + 24 * texture, 42 + 12 * texture
                    if texture > 0.92 and y > height * 0.94:
                        r += 18
                        g += 20
                row.extend((
                    max(0, min(255, int(r + grain))),
                    max(0, min(255, int(g + grain))),
                    max(0, min(255, int(b + grain))),
                ))
            image.write(row)

    return {
        "status": "picture_created",
        "path": str(target),
        "width": width,
        "height": height,
        "format": "ppm-p6",
        "seed": seed,
        "original_asset": True,
        "photorealistic": False,
        "texture_model": "multi_scale_smooth_value_noise",
        "visual_note": "Procedural landscape study with layered low-frequency forms and restrained fine texture; not a photorealistic image model.",
    }


def create_observation_clip(
    picture_path: str | Path,
    output_dir: str | Path,
    *,
    output_name: str = "greenco-observation.mp4",
    duration_seconds: float = 4.0,
    profile: str = "preview",
) -> dict[str, Any]:
    """Render the original picture into a short, locally reviewable MP4."""
    from video_renderer import render_video

    picture = Path(picture_path).resolve(strict=True)
    if not picture.is_file():
        raise FileNotFoundError("Observation picture does not exist.")
    if isinstance(duration_seconds, bool) or not 1.0 <= float(duration_seconds) <= 8.0:
        raise ValueError("Observation clip duration must be between 1 and 8 seconds.")
    return render_video(
        [{
            "image_path": picture.name,
            "duration_seconds": float(duration_seconds),
            "usage_rights_confirmed": True,
            "cinematic_style": {
                "lighting": "dusk_orange",
                "environment": "exterior",
                "action_pace": "slow",
                "camera_move": "slow_push_in",
                "water_motion": "none",
                "preserve_natural_color": True,
                "preserve_shadow_detail": True,
                "preserve_highlight_detail": True,
            },
        }],
        asset_root=picture.parent,
        output_dir=output_dir,
        output_name=output_name,
        profile=profile,
    )
