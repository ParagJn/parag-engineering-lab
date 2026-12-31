"""X Article cover banner: text-free generative art drawn by fixed code.

The model only chooses an *art spec* (a motif from a fixed library, a mood, a density). Every
shape is drawn here, deterministically, from that spec plus a seed derived from the article, so
the same article always gets the same banner and nothing a model returns can break the layout.

    motif    versus | bars | network | door | waves | grid
    mood     calm | tense | hopeful | somber   (angle, jitter, how much accent colour is used)
    density  1 | 2 | 3                          (how many shapes)

The banner carries no text at all. Palettes are reused from the LinkedIn card themes.
Canvas: 1920 x 368 (about 5.2:1).
"""

from __future__ import annotations

import hashlib
import math
import random
from xml.sax.saxutils import escape

from playwright.async_api import async_playwright

from linkedin_image import THEMES

W, H = 1920, 368
MOTIFS = ("versus", "bars", "network", "door", "waves", "grid")
MOODS = ("calm", "tense", "hopeful", "somber")

# jitter: how irregular shapes are; accent: share of shapes in the accent colour; tilt: slant in degrees-ish
_MOOD = {
    "calm":    dict(jitter=0.08, accent=0.22, tilt=0.0,  smooth=True),
    "tense":   dict(jitter=0.55, accent=0.45, tilt=0.18, smooth=False),
    "hopeful": dict(jitter=0.20, accent=0.40, tilt=-0.12, smooth=True),
    "somber":  dict(jitter=0.15, accent=0.10, tilt=0.06, smooth=True),
}


def normalise_art(art, fallback_motif: str = "waves") -> dict:
    """Coerce whatever the model returned into a valid spec."""
    art = art if isinstance(art, dict) else {}
    motif = str(art.get("motif", "")).strip().lower()
    mood = str(art.get("mood", "")).strip().lower()
    try:
        density = int(art.get("density", 2))
    except (TypeError, ValueError):
        density = 2
    return {
        "motif": motif if motif in MOTIFS else fallback_motif,
        "mood": mood if mood in MOODS else "calm",
        "density": max(1, min(3, density)),
    }


def seed_from(text: str) -> int:
    return int(hashlib.sha256((text or "x").encode("utf-8")).hexdigest()[:12], 16)


def _f(v: float) -> str:
    return f"{v:.1f}"


def _pick(rng: random.Random, t: dict, accent_share: float) -> str:
    return t["accent"] if rng.random() < accent_share else (t["alt"] if rng.random() < 0.55 else t["muted"])


# ── Motifs: each returns SVG fragments and may add <defs> content via the `defs` list ──


def _versus(rng, t, m, density, defs) -> str:
    n = 7 + 5 * density
    split = W * 0.5 + rng.uniform(-90, 90)
    skew = 140 + m["tilt"] * 600
    out = [
        f'<polygon points="0,0 {_f(split + skew)},0 {_f(split - skew)},{H} 0,{H}" fill="{t["accent"]}" fill-opacity="0.14"/>',
        f'<polygon points="{_f(split + skew)},0 {W},0 {W},{H} {_f(split - skew)},{H}" fill="{t["alt"]}" fill-opacity="0.14"/>',
    ]
    for i in range(n):  # left: circles that grow toward the seam (a claim building)
        x = rng.uniform(30, split - skew - 60)
        r = 14 + 70 * (x / max(1, split)) * rng.uniform(0.5, 1.0)
        y = rng.uniform(r * 0.4, H - r * 0.4)
        out.append(f'<circle cx="{_f(x)}" cy="{_f(y)}" r="{_f(r)}" fill="{t["accent"]}" fill-opacity="{rng.uniform(0.25, 0.85):.2f}"/>')
    for i in range(n):  # right: squares that shrink away from the seam (the pushback)
        x = rng.uniform(split + skew + 30, W - 40)
        s = 14 + 80 * (1 - (x - split) / (W - split)) * rng.uniform(0.5, 1.0)
        y = rng.uniform(0, H - s)
        out.append(
            f'<rect x="{_f(x)}" y="{_f(y)}" width="{_f(s)}" height="{_f(s)}" rx="{_f(s * 0.12)}" fill="{t["alt"]}" '
            f'fill-opacity="{rng.uniform(0.25, 0.85):.2f}"/>'
        )
    if m["smooth"]:
        seam = f"M{_f(split + skew)},0 C{_f(split - skew * 0.2)},{H * 0.3:.0f} {_f(split + skew * 0.2)},{H * 0.7:.0f} {_f(split - skew)},{H}"
    else:
        pts, steps = [], 9
        for k in range(steps + 1):
            fy = H * k / steps
            fx = (split + skew) - 2 * skew * k / steps + (rng.uniform(-1, 1) * 38 * m["jitter"] * (1 if 0 < k < steps else 0))
            pts.append(f"{_f(fx)},{_f(fy)}")
        seam = "M" + " L".join(pts)
    out.append(f'<path d="{seam}" fill="none" stroke="{t["ink"]}" stroke-width="6" stroke-linecap="round"/>')
    return "".join(out)


def _bars(rng, t, m, density, defs) -> str:
    n = 14 + 10 * density
    gap = 8
    bw = (W - gap * (n + 1)) / n
    out = []
    base = H - 18
    for i in range(n):
        trend = (i + 1) / n
        if m["mood"] == "somber":
            trend = 1 - trend * 0.6
        h = (0.18 + 0.62 * trend) * H * (1 + rng.uniform(-m["jitter"], m["jitter"]) * 0.8)
        h = max(24, min(H - 40, h))
        x = gap + i * (bw + gap)
        out.append((x, h))
    tallest = max(range(n), key=lambda k: out[k][1])
    parts = [f'<rect x="0" y="{base}" width="{W}" height="2" fill="{t["rule"]}"/>']
    for i, (x, h) in enumerate(out):
        fill = t["accent"] if i == tallest or rng.random() < m["accent"] * 0.5 else (t["alt"] if i % 3 == 0 else t["panel"])
        op = 1.0 if fill == t["accent"] else rng.uniform(0.55, 0.95)
        parts.append(
            f'<rect x="{_f(x)}" y="{_f(base - h)}" width="{_f(bw)}" height="{_f(h)}" rx="{_f(min(10, bw / 3))}" '
            f'fill="{fill}" fill-opacity="{op:.2f}"/>'
        )
    return "".join(parts)


def _network(rng, t, m, density, defs) -> str:
    n = 22 + 16 * density
    pts = [(rng.uniform(40, W - 40), rng.uniform(30, H - 30)) for _ in range(n)]
    reach = 250 + 60 * density
    edges, nodes = [], []
    hub = max(range(n), key=lambda i: sum(1 for j in range(n) if (pts[i][0] - pts[j][0]) ** 2 + (pts[i][1] - pts[j][1]) ** 2 < reach ** 2))
    for i in range(n):
        for j in range(i + 1, n):
            d2 = (pts[i][0] - pts[j][0]) ** 2 + (pts[i][1] - pts[j][1]) ** 2
            if d2 < reach ** 2:
                hot = hub in (i, j)
                edges.append(
                    f'<line x1="{_f(pts[i][0])}" y1="{_f(pts[i][1])}" x2="{_f(pts[j][0])}" y2="{_f(pts[j][1])}" '
                    f'stroke="{t["accent"] if hot else t["muted"]}" stroke-opacity="{0.55 if hot else 0.22}" stroke-width="{3 if hot else 1.6}"/>'
                )
    for i, (x, y) in enumerate(pts):
        r = 16 if i == hub else rng.uniform(4, 11)
        fill = t["accent"] if i == hub else _pick(rng, t, m["accent"])
        nodes.append(f'<circle cx="{_f(x)}" cy="{_f(y)}" r="{_f(r)}" fill="{fill}"/>')
    return "".join(edges) + "".join(nodes)


def _door(rng, t, m, density, defs) -> str:
    n = 3 + 2 * density
    out = []
    cx = W * rng.uniform(0.42, 0.58)
    lit = n // 2
    for i in range(n):  # nested arches receding toward a lit opening
        k = i / max(1, n - 1)
        w = 1180 * (1 - k * 0.82)
        h = H * (1.15 - k * 0.55)
        x, y = cx - w / 2, H - h + 10
        rad = w / 2
        d = f"M{_f(x)},{H + 10} L{_f(x)},{_f(y + rad)} A{_f(rad)},{_f(rad)} 0 0 1 {_f(x + w)},{_f(y + rad)} L{_f(x + w)},{H + 10} Z"
        fill = t["accent"] if i == n - 1 else (t["panel"] if i % 2 == 0 else t["alt"])
        op = 0.9 if i == n - 1 else 0.25 + 0.5 * (1 - k) * (0.6 if i % 2 else 1)
        out.append(f'<path d="{d}" fill="{fill}" fill-opacity="{op:.2f}" stroke="{t["ink"]}" stroke-opacity="0.15" stroke-width="2"/>')
    for s in (-1, 1):  # light spilling out of the opening
        out.append(
            f'<polygon points="{_f(cx)},{H - 40} {_f(cx + s * 420)},{H} {_f(cx + s * 120)},{H}" fill="{t["accent"]}" fill-opacity="0.18"/>'
        )
    # distant flecks on either side so the edges are not empty
    for _ in range(10 + 6 * density):
        x = rng.choice([rng.uniform(20, cx - 650), rng.uniform(cx + 650, W - 20)]) if cx > 700 and cx < W - 700 else rng.uniform(20, W - 20)
        out.append(f'<circle cx="{_f(x)}" cy="{_f(rng.uniform(20, H - 20))}" r="{_f(rng.uniform(2, 6))}" fill="{t["muted"]}" fill-opacity="0.45"/>')
    return "".join(out)


def _waves(rng, t, m, density, defs) -> str:
    layers = 4 + 2 * density
    out = []
    for i in range(layers):
        k = i / max(1, layers - 1)
        amp = (18 + 52 * (1 - k)) * (1 + m["jitter"] * rng.uniform(0, 1.2))
        period = rng.uniform(420, 760) * (0.8 if not m["smooth"] else 1.0)
        phase = rng.uniform(0, 6.28)
        base = H * (0.26 + 0.62 * k)
        pts = []
        step = 24 if m["smooth"] else 60
        x = -step
        while x <= W + step:
            y = base + amp * math.sin(x / period * 6.283 + phase) + (rng.uniform(-1, 1) * 16 * m["jitter"] if not m["smooth"] else 0)
            pts.append(f"{_f(x)},{_f(y)}")
            x += step
        path = "M" + " L".join(pts) + f" L{W + step},{H} L{-step},{H} Z"
        fill = t["accent"] if i == layers - 2 else (t["alt"] if i % 2 == 0 else t["panel"])
        out.append(f'<path d="{path}" fill="{fill}" fill-opacity="{0.2 + 0.6 * k:.2f}"/>')
    return "".join(out)


def _grid(rng, t, m, density, defs) -> str:
    gap = [44, 34, 26][density - 1]
    cols, rows = int(W // gap), int(H // gap)
    fx, fy = rng.uniform(0.25, 0.75) * cols, rng.uniform(0.3, 0.7) * rows  # the focal cluster
    out = []
    for r in range(rows + 1):
        for c in range(cols + 1):
            d = (((c - fx) / cols * 2.2) ** 2 + ((r - fy) / rows * 1.1) ** 2) ** 0.5
            hit = d < 0.34 + rng.uniform(-m["jitter"], m["jitter"]) * 0.25
            x, y = c * gap + gap / 2, r * gap + gap / 2
            if hit:
                size = gap * (0.36 + 0.3 * (1 - d / 0.34))
                out.append(f'<circle cx="{_f(x)}" cy="{_f(y)}" r="{_f(size / 2 + 3)}" fill="{t["accent"] if rng.random() < 0.7 else t["alt"]}"/>')
            else:
                out.append(f'<circle cx="{_f(x)}" cy="{_f(y)}" r="2.6" fill="{t["muted"]}" fill-opacity="{0.2 + 0.25 * rng.random():.2f}"/>')
    return "".join(out)


_DRAW = {"versus": _versus, "bars": _bars, "network": _network, "door": _door, "waves": _waves, "grid": _grid}


def build_banner_svg(art: dict, style: str = "professional", seed_text: str = "") -> str:
    """Complete 1920x368 SVG for the art spec in the given theme. Contains no text."""
    style = style if style in THEMES else "professional"
    t = THEMES[style]
    spec = normalise_art(art)
    rng = random.Random(seed_from(f"{seed_text}|{spec['motif']}|{spec['mood']}|{spec['density']}"))
    mood = dict(_MOOD[spec["mood"]], mood=spec["mood"])
    defs: list[str] = []
    body = _DRAW[spec["motif"]](rng, t, mood, spec["density"], defs)
    wash = (
        f'<defs><radialGradient id="wash" cx="{rng.choice([12, 88])}%" cy="50%" r="75%">'
        f'<stop offset="0" stop-color="{t["accent"]}" stop-opacity="0.22"/><stop offset="1" stop-color="{t["accent"]}" stop-opacity="0"/>'
        "</radialGradient></defs>"
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
        f'aria-label="{escape("Abstract banner: " + spec["motif"] + ", " + spec["mood"])}">'
        f'<rect width="{W}" height="{H}" fill="{t["bg"]}"/>{wash}<rect width="{W}" height="{H}" fill="url(#wash)"/>'
        f"{body}</svg>"
    )


async def render_banner_png(svg: str, scale: int = 1) -> bytes:
    """Rasterise a banner SVG to PNG: 1920x368 at scale 1."""
    html = (
        '<!doctype html><html><head><meta charset="utf-8">'
        f"<style>html,body{{margin:0;padding:0}}svg{{display:block;width:{W}px;height:{H}px}}</style>"
        f"</head><body>{svg}</body></html>"
    )
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        try:
            page = await browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=scale)
            await page.set_content(html)
            return await page.screenshot(type="png", clip={"x": 0, "y": 0, "width": W, "height": H})
        finally:
            await browser.close()
