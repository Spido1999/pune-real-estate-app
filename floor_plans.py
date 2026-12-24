"""
Dynamic floor plans built from real/estimated unit specs.

* ``build_prompt``      -> DALL-E / gpt-image prompt from BHK, carpet area and rooms.
* ``generate_ai_image`` -> OpenAI image generation with a 24h on-disk PNG cache
                           (OpenAI image URLs expire after ~1h, so bytes are stored).
* ``render_schematic``  -> deterministic, to-scale 2D plan drawn with Pillow; used
                           instantly and as the fallback when no API key / API error.
No Streamlit dependency.
"""
from __future__ import annotations

import base64
import hashlib
import io
import logging
import os
import time
from pathlib import Path
from typing import List, Optional, Tuple

import requests
from PIL import Image, ImageDraw, ImageFont

from project_details import FloorSpec

log = logging.getLogger("floor_plans")

IMAGE_TTL = 24 * 3600
DEFAULT_MODELS = ("dall-e-3", "gpt-image-1")


def cache_dir() -> Path:
    return Path(os.environ.get("FLOORPLAN_CACHE_DIR", Path(__file__).parent / "data" / "floorplans"))


def build_prompt(spec: FloorSpec, project_name: str = "", locality: str = "") -> str:
    mid = (spec.carpet_min + spec.carpet_max) // 2
    rooms = ", ".join(spec.rooms)
    where = f" for {project_name}" + (f", {locality}, Pune" if locality else ", Pune") if project_name else ""
    return (
        f"Professional 2D architectural floor plan, top-down orthographic view, of a modern {spec.bhk} BHK "
        f"Indian apartment{where}. Carpet area about {mid} sqft (range {spec.carpet_min}-{spec.carpet_max} sqft). "
        f"Exactly {spec.beds} bedroom{'s' * (spec.beds > 1)} and {spec.baths} bathroom{'s' * (spec.baths > 1)}; "
        f"rooms: {rooms}. Vastu-friendly layout with entrance foyer, living room near the entrance, kitchen with "
        "utility access, attached master bathroom, balconies on the outer wall. Clean black wall lines on white "
        "background, door swings and windows marked, light furniture outlines, each room labelled in English with "
        "dimensions in feet, north arrow and scale bar. No 3D, no perspective, no people, no watermark."
    )


def _cache_path(prompt: str, model: str) -> Path:
    return cache_dir() / (hashlib.sha1(f"{model}|{prompt}".encode()).hexdigest() + ".png")


def cached_ai_image(prompt: str, models: Tuple[str, ...] = DEFAULT_MODELS) -> Optional[bytes]:
    for model in models:
        p = _cache_path(prompt, model)
        if p.exists() and time.time() - p.stat().st_mtime < IMAGE_TTL:
            return p.read_bytes()
    return None


def generate_ai_image(prompt: str, api_key: str, models: Tuple[str, ...] = DEFAULT_MODELS,
                      client=None, timeout: float = 120) -> bytes:
    """Generate (or load from 24h cache) a floor-plan PNG. Tries each model in order.

    Raises RuntimeError with a user-presentable message on failure.
    """
    hit = cached_ai_image(prompt, models)
    if hit:
        return hit
    if client is None:
        if not api_key:
            raise RuntimeError("OpenAI API key not configured.")
        from openai import OpenAI
        client = OpenAI(api_key=api_key, timeout=timeout, max_retries=2)
    errors = []
    for model in models:
        try:
            kwargs = {"model": model, "prompt": prompt, "size": "1024x1024", "n": 1}
            if model == "dall-e-3":
                kwargs.update(quality="hd", style="natural", response_format="b64_json")
            resp = client.images.generate(**kwargs)
            item = resp.data[0]
            if getattr(item, "b64_json", None):
                data = base64.b64decode(item.b64_json)
            elif getattr(item, "url", None):
                r = requests.get(item.url, timeout=60)
                r.raise_for_status()
                data = r.content
            else:
                raise RuntimeError("empty image response")
            Image.open(io.BytesIO(data)).verify()
            path = _cache_path(prompt, model)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            return data
        except Exception as exc:  # noqa: BLE001 - surface any SDK/network error to the UI
            log.warning("image generation with %s failed: %s", model, exc)
            errors.append(f"{model}: {exc}")
            if any(k in str(exc).lower() for k in ("api key", "authentication", "billing", "quota", "safety")):
                break
    raise RuntimeError("AI image generation failed - " + "; ".join(errors))


# --------------------------------------------------------------------------
# Schematic renderer
# --------------------------------------------------------------------------
ROOM_WEIGHTS = {"Master Bedroom": 14, "Bedroom": 11, "Bathroom": 6.5, "Kitchen": 8, "Living": 20,
                "Living / Dining": 26, "Dining": 9, "Balcony": 4.5, "Study": 6.5, "Utility": 3}
ROOM_COLORS = {"Bedroom": "#E8F0FE", "Bathroom": "#E0F7FA", "Kitchen": "#FFF4E0", "Living": "#F1F8E9",
               "Dining": "#FFF9E6", "Balcony": "#EDE7F6", "Study": "#FCE4EC", "Utility": "#F5F5F5",
               "Wardrobe": "#F3EFE6"}
WALL = "#1A1A2E"
GOLD = "#B8941F"


def _weight(room: str) -> float:
    if room in ROOM_WEIGHTS:
        return ROOM_WEIGHTS[room]
    return next((w for k, w in ROOM_WEIGHTS.items() if k in room), 6)


def _color(room: str) -> str:
    return next((c for k, c in ROOM_COLORS.items() if k in room), "#FFFFFF")


def _font(size: int):
    for name in ("arial.ttf", "DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def _split_rows(rooms: List[str]) -> Tuple[List[str], List[str]]:
    beds = [r for r in rooms if "Bedroom" in r]
    baths = [r for r in rooms if "Bathroom" in r]
    private: List[str] = []
    for i, b in enumerate(beds):
        private.append(b)
        if i < len(baths):
            private.append(baths[i])
    private += baths[len(beds):] + [r for r in rooms if r == "Study"]
    public = [r for r in rooms if r not in private and "Bedroom" not in r and "Bathroom" not in r and r != "Study"]
    balconies = [r for r in public if r == "Balcony"]
    core = [r for r in public if r != "Balcony"]
    if balconies:
        core = [balconies[0]] + core + balconies[1:]
    return private, core


def layout_rooms(spec: FloorSpec, width: float, height: float) -> List[Tuple[str, float, float, float, float]]:
    """Return [(room, x, y, w, h)] filling a width x height rectangle, areas proportional to weights."""
    private, public = _split_rows(spec.rooms)
    wp, wq = sum(map(_weight, private)), sum(map(_weight, public))
    rows, y, out = [(private, wp), (public, wq)], 0.0, []
    for row, total in rows:
        if not row:
            continue
        h = height * total / (wp + wq)
        x = 0.0
        for room in row:
            w = width * _weight(room) / total
            if room == "Bathroom" and row is private:
                # bathroom + wardrobe/passage niche keeps baths at realistic proportions
                out.append((room, x, y, w, h * 0.55))
                out.append(("Wardrobe", x, y + h * 0.55, w, h * 0.45))
            else:
                out.append((room, x, y, w, h))
            x += w
        y += h
    return out


def render_schematic(spec: FloorSpec, title: str = "", subtitle: str = "", size=(1024, 800)) -> bytes:
    W, H = size
    img = Image.new("RGB", size, "white")
    d = ImageDraw.Draw(img)
    f_title, f_room, f_dim, f_small = _font(28), _font(17), _font(14), _font(13)

    d.rectangle([0, 0, W, 70], fill=WALL)
    d.text((24, 12), title or f"{spec.label} Floor Plan", fill="#D4AF37", font=f_title)
    d.text((24, 46), subtitle or f"{spec.area_text} carpet · {spec.layout_text}", fill="white", font=f_small)

    mid_area = (spec.carpet_min + spec.carpet_max) / 2
    aspect = 1.45
    ft_w, ft_h = (mid_area * aspect) ** 0.5, (mid_area / aspect) ** 0.5
    margin_x, top, bottom = 60, 110, 90
    scale = min((W - 2 * margin_x) / ft_w, (H - top - bottom) / ft_h)
    pw, ph = ft_w * scale, ft_h * scale
    ox, oy = (W - pw) / 2, top

    for room, x, y, w, h in layout_rooms(spec, pw, ph):
        box = [ox + x, oy + y, ox + x + w, oy + y + h]
        d.rectangle(box, fill=_color(room), outline=WALL, width=3)
        cx, cy = ox + x + w / 2, oy + y + h / 2
        label = room.replace("Master Bedroom", "Master Bed").replace("Living / Dining", "Living/Dining")
        dims = f"{w / scale:.0f}' x {h / scale:.0f}'"
        for text, font, dy, color in ((label, f_room, -10, WALL), (dims, f_dim, 12, "#555555")):
            tw = d.textlength(text, font=font)
            if tw < w - 6:
                d.text((cx - tw / 2, cy + dy - 8), text, fill=color, font=font)
        # door gap on the shared wall between rows, window ticks on outer walls
        if y > 0 and w > 40:
            d.line([cx - 14, oy + y, cx + 14, oy + y], fill=_color(room), width=5)
            d.arc([cx - 14, oy + y - 28, cx + 42, oy + y + 28], 90, 180, fill="#888888", width=1)
        if y == 0 and w > 60:
            d.line([cx - 20, oy - 1, cx + 20, oy - 1], fill="#4A90E2", width=6)
    d.rectangle([ox, oy, ox + pw, oy + ph], outline=WALL, width=7)
    ex = ox + pw * 0.72
    d.line([ex - 18, oy + ph, ex + 18, oy + ph], fill="white", width=8)
    d.text((ex - 22, oy + ph + 6), "ENTRY", fill=GOLD, font=f_small)

    nx, ny = W - 60, 95
    d.polygon([(nx, ny), (nx - 10, ny + 26), (nx + 10, ny + 26)], fill=WALL)
    d.text((nx - 5, ny + 28), "N", fill=WALL, font=f_small)
    bar_ft = 10
    bx, by = ox, H - 50
    d.line([bx, by, bx + bar_ft * scale, by], fill=WALL, width=4)
    d.text((bx, by + 6), f"{bar_ft} ft", fill=WALL, font=f_small)
    note = "Indicative schematic generated from unit specs - not a sanctioned plan"
    d.text((W - d.textlength(note, font=f_small) - 20, H - 30), note, fill="#888888", font=f_small)

    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()
