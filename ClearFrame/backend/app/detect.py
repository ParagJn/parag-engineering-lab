"""Watermark detection: sampled frames -> Claude Sonnet 5.5 (via IBM ICA) -> padded, normalised boxes."""

from __future__ import annotations

import asyncio
import base64
import io
import json
from pathlib import Path

from PIL import Image

from .config import Settings
from .ibm_ica_client import IBMICAClient, IBMICAError

LLM_MAX_SIDE = 1568

SYSTEM = "You are a meticulous video analyst. You find watermarks in video frames and locate them precisely."

INSTRUCTIONS = """These {n} frames were sampled at even intervals from one video. All images are {w}x{h} pixels.

Find every WATERMARK: overlays added on top of the footage such as channel or brand logos, app logos, usernames or handles (including ones that move around the frame), semi-transparent text, stock-footage marks, corner badges, and tiled or diagonal marks.
Do NOT report anything that belongs to the scene itself (signs, clothing text, product labels, on-screen subtitles that are part of the content, a recorded app's own interface).

For each watermark return a box in PIXEL coordinates of these {w}x{h} images: x and y are the top-left corner, w and h the size. The box must fully cover the watermark. If it appears at different positions in different frames, return one box that covers all its positions and set "moves" to true. Report each tiled instance separately (at most 8 entries).

Reply with JSON only, no prose, in exactly this shape:
{{"watermarks": [{{"label": "short name", "kind": "logo|text|username|badge|other", "description": "what it looks like and where", "confidence": 0.0-1.0, "moves": false, "box": {{"x": 0, "y": 0, "w": 0, "h": 0}}}}], "summary": "one sentence"}}
If there is no watermark, return {{"watermarks": [], "summary": "..."}}."""


class DetectError(RuntimeError):
    pass


def _encode_for_llm(path: Path) -> tuple[str, int, int]:
    image = Image.open(path).convert("RGB")
    image.thumbnail((LLM_MAX_SIDE, LLM_MAX_SIDE))
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG", quality=88)
    return base64.b64encode(buffer.getvalue()).decode("ascii"), image.width, image.height


def _parse_json(text: str) -> dict:
    text = text.strip()
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end <= start:
        raise DetectError("The model did not return a usable answer. Try again.")
    try:
        return json.loads(text[start : end + 1])
    except json.JSONDecodeError as err:
        raise DetectError("The model's answer could not be parsed. Try again.") from err


def _normalise(raw: dict, img_w: int, img_h: int, padding: float) -> list[dict]:
    items = raw.get("watermarks") or []
    boxes = [i.get("box") or {} for i in items if isinstance(i, dict)]
    # If the model answered with 0-1 fractions instead of pixels, accept that too.
    fractional = bool(boxes) and all(
        isinstance(b.get(k), (int, float)) and 0 <= b[k] <= 1.0 for b in boxes for k in ("x", "y", "w", "h")
    )
    out = []
    for item in items:
        if not isinstance(item, dict):
            continue
        b = item.get("box") or {}
        try:
            x, y, w, h = (float(b[k]) for k in ("x", "y", "w", "h"))
        except (KeyError, TypeError, ValueError):
            continue
        if not fractional:
            x, y, w, h = x / img_w, y / img_h, w / img_w, h / img_h
        if w <= 0 or h <= 0:
            continue
        # Grow the box a little: the model's boxes are tight and the watermark has soft edges.
        pad_x, pad_y = w * padding, h * padding
        x0, y0 = max(0.0, x - pad_x), max(0.0, y - pad_y)
        x1, y1 = min(1.0, x + w + pad_x), min(1.0, y + h + pad_y)
        if x1 - x0 <= 0 or y1 - y0 <= 0:
            continue
        out.append({
            "id": f"w{len(out) + 1}",
            "label": str(item.get("label") or "Watermark")[:60],
            "kind": str(item.get("kind") or "other"),
            "description": str(item.get("description") or "")[:240],
            "confidence": max(0.0, min(1.0, float(item.get("confidence") or 0.5))),
            "moves": bool(item.get("moves")),
            "large": (x1 - x0) * (y1 - y0) > 0.12,
            "box": {"x": x0, "y": y0, "w": x1 - x0, "h": y1 - y0},
        })
    return out


async def detect_watermarks(settings: Settings, frames: list[Path], times: list[float]) -> dict:
    if not (settings.ibm_ica_endpoint and settings.ibm_ica_api_key):
        raise DetectError("IBM ICA is not configured. Set IBM_ICA_ENDPOINT and IBM_ICA_API_KEY in backend/.env.")

    encoded = [await asyncio.to_thread(_encode_for_llm, f) for f in frames]
    img_w, img_h = encoded[0][1], encoded[0][2]

    content: list[dict] = []
    for i, ((data, _, _), t) in enumerate(zip(encoded, times), start=1):
        content.append({"type": "text", "text": f"Frame {i} (t={t:.1f}s):"})
        content.append({"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{data}"}})
    content.append({"type": "text", "text": INSTRUCTIONS.format(n=len(frames), w=img_w, h=img_h)})

    client = IBMICAClient(
        endpoint=settings.ibm_ica_endpoint, api_key=settings.ibm_ica_api_key, model_id=settings.ibm_ica_model_id,
    )
    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": content}]
    try:
        result = await asyncio.to_thread(client.chat, messages, 2500)
    except IBMICAError as err:
        raise DetectError(f"IBM ICA error: {err}") from err
    if not result["text"].strip():
        raise DetectError("The model returned an empty answer. Try again.")

    parsed = _parse_json(result["text"])
    return {
        "watermarks": _normalise(parsed, img_w, img_h, settings.box_padding),
        "summary": str(parsed.get("summary") or ""),
        "model": settings.ibm_ica_model_id,
    }
