"""
Turns the model's raw JSON into a scene the renderer can trust.

The model is creative but sloppy: numbers arrive as strings, ids go missing, parents point at nothing.
Everything here is lenient (clamp, default, drop) and only raises SceneError when there is nothing to draw.
"""

from __future__ import annotations

import json
import math
import re
from typing import Any

SHAPES = {"box", "cylinder", "tube", "sphere", "cone", "panel"}
KINDS = {"spin", "slide", "swing", "pulse", "flash"}
AXES = {"x", "y", "z"}
POPS = {"rise", "unfold"}

MAX_PARTS = 60
MAX_FLOWS = 8
MAX_STEPS = 10

_HEX = re.compile(r"^#?([0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")
DEFAULT_CAMERA = {"position": [0.0, 8.0, 14.0], "target": [0.0, 3.0, 0.0]}


class SceneError(ValueError):
    pass


# --- Small coercion helpers ----------------------------------------------------------------------

def _num(value: Any, default: float, lo: float, hi: float) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    if math.isnan(number) or math.isinf(number):
        return default
    return max(lo, min(hi, number))


def _is_vec(value: Any) -> bool:
    return isinstance(value, (list, tuple)) and len(value) >= 3


def _vec(value: Any, default: list[float], lo: float, hi: float) -> list[float]:
    if _is_vec(value):
        return [_num(value[i], default[i], lo, hi) for i in range(3)]
    return list(default)


def _color(value: Any, default: str) -> str:
    if isinstance(value, str):
        match = _HEX.match(value.strip())
        if match:
            digits = match.group(1)
            if len(digits) == 3:
                digits = "".join(ch * 2 for ch in digits)
            return "#" + digits.lower()
    return default


def _text(value: Any, limit: int, default: str = "") -> str:
    if isinstance(value, (str, int, float)):
        return str(value).strip()[:limit]
    return default


def _ident(value: Any) -> str:
    return re.sub(r"[^A-Za-z0-9_-]", "", str(value or ""))[:40]


def _window(value: Any) -> list[float] | None:
    if isinstance(value, (list, tuple)) and len(value) >= 2:
        start = _num(value[0], 0, 0, 1)
        end = _num(value[1], 1, 0, 1)
        if end - start > 0.005:
            return [start, end]
    return None


# --- Parts ---------------------------------------------------------------------------------------

def _motion(raw: Any) -> dict | None:
    if not isinstance(raw, dict) or raw.get("kind") not in KINDS:
        return None
    axis = raw.get("axis")
    return {
        "kind": raw["kind"],
        "axis": axis if axis in AXES else "y",
        "rate": _num(raw.get("rate"), 1, -24, 24),
        "amp": _num(raw.get("amp"), 1, -50, 50),
        "phase": _num(raw.get("phase"), 0, -10, 10),
        "window": _window(raw.get("window")),
    }


def _part(raw: dict, index: int, step_count: int) -> dict:
    shape = raw.get("shape")
    axis = raw.get("axis")
    pop = raw.get("pop")
    link = raw.get("link")
    if isinstance(link, dict):
        link = {"from": _ident(link.get("from")), "to": _ident(link.get("to"))}
    else:
        link = None
    pid = _ident(raw.get("id")) or f"part{index}"
    motions = [m for m in (_motion(item) for item in (raw.get("motions") or [])[:4]) if m]
    return {
        "id": pid,
        "name": _text(raw.get("name"), 60, pid),
        "description": _text(raw.get("description"), 240),
        "shape": shape if shape in SHAPES else "box",
        "size": _vec(raw.get("size"), [1, 1, 1], 0.02, 40),
        "position": _vec(raw.get("position"), [0, 0, 0], -60, 60),
        "rotation": _vec(raw.get("rotation"), [0, 0, 0], -3600, 3600),
        "axis": axis if axis in AXES else "y",
        "color": _color(raw.get("color"), "#c9b99a"),
        "opacity": _num(raw.get("opacity"), 1, 0, 1),
        "emissive": _num(raw.get("emissive"), 0, 0, 1),
        "parent": _ident(raw.get("parent")) or None,
        "appear": int(_num(raw.get("appear"), 0, 0, max(0, step_count - 1))),
        "pop": pop if pop in POPS else "rise",
        "invisible": bool(raw.get("invisible")),
        "motions": motions,
        "link": link if link and link["from"] and link["to"] else None,
    }


def _patch(raw: dict) -> dict:
    out: dict[str, Any] = {}
    if _is_vec(raw.get("position")):
        out["position"] = _vec(raw["position"], [0, 0, 0], -60, 60)
    if _is_vec(raw.get("rotation")):
        out["rotation"] = _vec(raw["rotation"], [0, 0, 0], -3600, 3600)
    scale = raw.get("scale")
    if _is_vec(scale):
        out["scale"] = _vec(scale, [1, 1, 1], 0, 20)
    elif isinstance(scale, (int, float)):
        s = _num(scale, 1, 0, 20)
        out["scale"] = [s, s, s]
    if isinstance(raw.get("color"), str):
        out["color"] = _color(raw["color"], "#c9b99a")
    if "opacity" in raw:
        out["opacity"] = _num(raw["opacity"], 1, 0, 1)
    if "emissive" in raw:
        out["emissive"] = _num(raw["emissive"], 0, 0, 1)
    return out


def _step(raw: dict, ids: set[str]) -> dict:
    states: dict[str, dict] = {}
    if isinstance(raw.get("states"), dict):
        for pid, patch in raw["states"].items():
            pid = _ident(pid)
            if pid in ids and isinstance(patch, dict):
                states[pid] = _patch(patch)
    focus = [_ident(f) for f in (raw.get("focus") or []) if isinstance(f, str)]
    focus = [f for f in focus if f in ids][:8]
    camera = raw.get("camera")
    if isinstance(camera, dict) and _is_vec(camera.get("position")) and _is_vec(camera.get("target")):
        camera = {
            "position": _vec(camera["position"], DEFAULT_CAMERA["position"], -60, 60),
            "target": _vec(camera["target"], DEFAULT_CAMERA["target"], -60, 60),
        }
    else:
        camera = None
    at = raw.get("at")
    return {
        "title": _text(raw.get("title"), 90, "Step"),
        "text": _text(raw.get("text"), 1400),
        "focus": focus,
        "states": states,
        "play": _window(raw.get("play")),
        "at": _num(at, 0, 0, 1) if at is not None else None,
        "speed": _num(raw.get("speed"), 1, 0, 4),
        "camera": camera,
    }


def _flow(raw: Any, index: int, step_count: int) -> dict | None:
    if not isinstance(raw, dict) or not isinstance(raw.get("path"), list):
        return None
    points = [_vec(p, [0, 0, 0], -60, 60) for p in raw["path"] if _is_vec(p)][:12]
    if len(points) < 2:
        return None
    steps = raw.get("steps")
    if isinstance(steps, list):
        steps = sorted({int(_num(s, 0, 0, max(0, step_count - 1))) for s in steps if isinstance(s, (int, float))})
    else:
        steps = None
    return {
        "id": _ident(raw.get("id")) or f"flow{index}",
        "path": points,
        "color": _color(raw.get("color"), "#4fb4ff"),
        "count": int(_num(raw.get("count"), 8, 1, 40)),
        "rate": _num(raw.get("rate"), 4, -40, 40),
        "size": _num(raw.get("size"), 0.12, 0.03, 1),
        "steps": steps,
        "window": _window(raw.get("window")),
    }


# --- Whole scene ---------------------------------------------------------------------------------

def sanitize_scene(raw: Any) -> dict:
    if not isinstance(raw, dict):
        raise SceneError("The scene is not a JSON object.")
    raw_steps = raw.get("steps")
    raw_parts = raw.get("parts")
    if not isinstance(raw_steps, list) or not raw_steps:
        raise SceneError("The scene has no steps.")
    if not isinstance(raw_parts, list) or not raw_parts:
        raise SceneError("The scene has no parts.")
    raw_steps = [s for s in raw_steps if isinstance(s, dict)][:MAX_STEPS]
    if not raw_steps:
        raise SceneError("The scene has no usable steps.")
    step_count = len(raw_steps)

    parts: list[dict] = []
    seen: set[str] = set()
    for index, item in enumerate(raw_parts[:MAX_PARTS]):
        if not isinstance(item, dict):
            continue
        part = _part(item, index, step_count)
        if part["id"] in seen:
            part["id"] = f"{part['id']}_{index}"
        seen.add(part["id"])
        parts.append(part)
    if not parts:
        raise SceneError("The scene has no usable parts.")

    # Links need both ends to exist; dropping one link part can orphan another, so repeat until stable.
    while True:
        ids = {p["id"] for p in parts}
        kept = [p for p in parts if not p["link"] or (p["link"]["from"] in ids and p["link"]["to"] in ids
                                                       and p["id"] not in (p["link"]["from"], p["link"]["to"]))]
        if len(kept) == len(parts):
            break
        parts = kept
    if not parts:
        raise SceneError("The scene has no usable parts.")

    by_id = {p["id"]: p for p in parts}
    for part in parts:
        if part["link"]:
            part["parent"] = None
        parent = part["parent"]
        if parent and (parent not in by_id or parent == part["id"] or by_id[parent]["link"]):
            part["parent"] = None
    for part in parts:  # break parent cycles
        visited = {part["id"]}
        node = part
        while node["parent"]:
            if node["parent"] in visited:
                node["parent"] = None
                break
            visited.add(node["parent"])
            node = by_id[node["parent"]]

    ids = set(by_id)
    steps = [_step(item, ids) for item in raw_steps]

    flows: list[dict] = []
    flow_ids: set[str] = set()
    for index, item in enumerate((raw.get("flows") or [])[:MAX_FLOWS]):
        flow = _flow(item, index, step_count)
        if not flow:
            continue
        if flow["id"] in flow_ids:
            flow["id"] = f"{flow['id']}_{index}"
        flow_ids.add(flow["id"])
        flows.append(flow)

    camera = raw.get("camera")
    if isinstance(camera, dict) and _is_vec(camera.get("position")) and _is_vec(camera.get("target")):
        camera = {
            "position": _vec(camera["position"], DEFAULT_CAMERA["position"], -60, 60),
            "target": _vec(camera["target"], DEFAULT_CAMERA["target"], -60, 60),
        }
    else:
        camera = dict(DEFAULT_CAMERA)

    takeaways = [_text(t, 220) for t in (raw.get("takeaways") or []) if isinstance(t, str)][:6]
    return {
        "title": _text(raw.get("title"), 120, "Untitled concept"),
        "tagline": _text(raw.get("tagline"), 240),
        "overview": _text(raw.get("overview"), 3000),
        "cycleSeconds": _num(raw.get("cycleSeconds"), 12, 2, 60),
        "camera": camera,
        "parts": parts,
        "flows": flows,
        "steps": steps,
        "takeaways": [t for t in takeaways if t],
    }


def extract_json(text: str) -> dict:
    """Pull the JSON object out of a model reply, tolerating code fences and stray prose."""
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```[a-zA-Z]*\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    start, end = cleaned.find("{"), cleaned.rfind("}")
    if start < 0 or end <= start:
        raise SceneError("The reply did not contain a JSON object.")
    try:
        data = json.loads(cleaned[start : end + 1])
    except json.JSONDecodeError as err:
        raise SceneError(f"The reply was not valid JSON ({err}).") from err
    if not isinstance(data, dict):
        raise SceneError("The reply JSON was not an object.")
    return data


def parse_scene(text: str) -> dict:
    return sanitize_scene(extract_json(text))
