"""LinkedIn share card: a 2in x 2in square SVG that shows the story's argument, not decoration.

The model supplies structured *content* (kicker, title, one visual, optional question). Layout is
fixed code, so nothing can overflow or overlap the way a model-drawn SVG can. The visual is chosen
to show the mechanism or evidence of the story:

    versus  two sides: claim / pushback, before / after, claimed / reality
    stat    one headline figure that carries the story
    bars    2-4 comparable figures from the story, drawn to scale
    flow    a cause -> effect chain (2-3 steps) with arrows
    points  last-resort numbered takeaways

Fonts are system stacks on purpose: an SVG shown through <img> cannot load web fonts, and a
system stack makes the in-app preview and the Chromium PNG render identically. Text width is
estimated with deliberately generous glyph metrics so a wider fallback font still fits.

Physical size: the SVG is declared width="2in" height="2in" over a 600x600 viewBox, so one unit is
1/300 inch. The PNG is rendered at 1200x1200 px (2in at 600 dpi).
"""

from __future__ import annotations

import re
from xml.sax.saxutils import escape

from playwright.async_api import async_playwright

W = H = 600  # viewBox units; the SVG is declared 2in x 2in
MARGIN = 36
CW = W - 2 * MARGIN
ZONE_BOTTOM = 526  # visuals may use space down to here; the footer starts below

SANS = "-apple-system, 'Helvetica Neue', 'Segoe UI', Arial, sans-serif"
SERIF = "Georgia, 'Times New Roman', serif"
MONO = "'SF Mono', Menlo, Consolas, 'Courier New', monospace"

# average glyph width as a fraction of font size (generous)
_GLYPH = {"sans_bold": 0.60, "sans": 0.55, "serif_bold": 0.62, "serif": 0.56, "mono": 0.62}

THEMES = {
    "professional": dict(
        bg="#ffffff", ink="#0f172a", muted="#64748b", accent="#0a66c2", alt="#475569", panel="#e6f1fc",
        rule="#e2e8f0", on_accent="#ffffff", title_font=SANS, title_kind="sans_bold",
        body_font=SANS, body_kind="sans", kicker_font=SANS,
    ),
    "editorial": dict(
        bg="#faf6ee", ink="#1c1917", muted="#78716c", accent="#b91c1c", alt="#1c1917", panel="#f1e4d0",
        rule="#d6cfc2", on_accent="#ffffff", title_font=SERIF, title_kind="serif_bold",
        body_font=SERIF, body_kind="serif", kicker_font=SANS,
    ),
    "dark": dict(
        bg="#0b1220", ink="#f1f5f9", muted="#94a3b8", accent="#2dd4bf", alt="#a78bfa", panel="#13263f",
        rule="#1e293b", on_accent="#0b1220", title_font=SANS, title_kind="sans_bold",
        body_font=SANS, body_kind="sans", kicker_font=MONO,
    ),
    # Used for Hot Takes editions: black, red heat, a cool counter-colour for the pushback side
    "hot": dict(
        bg="#0a0a0b", ink="#fafafa", muted="#a1a1aa", accent="#ef4444", alt="#38bdf8", panel="#1c1315",
        rule="#27272a", on_accent="#ffffff", title_font=SANS, title_kind="sans_bold",
        body_font=SANS, body_kind="sans", kicker_font=SANS,
    ),
}

_NON_BMP = re.compile(r"[\U00010000-\U0010ffff​-‏⁠﻿]")


def _clean(text) -> str:
    """Single-line plain text: no emoji / zero-width chars (they break width estimates)."""
    return re.sub(r"\s+", " ", _NON_BMP.sub("", str(text or ""))).strip()


def _clip(text: str, n: int) -> str:
    text = _clean(text)
    if len(text) <= n:
        return text
    return text[: n - 1].rsplit(" ", 1)[0].rstrip(" ,;:-—") + "…"


def _max_chars(size: float, kind: str, width: float) -> int:
    return max(1, int(width // (_GLYPH[kind] * size)))


def _wrap(text: str, size: float, kind: str, width: float) -> list[str]:
    limit = _max_chars(size, kind, width)
    lines: list[str] = []
    cur = ""
    for word in text.split():
        while len(word) > limit:  # absurdly long token: hard-break it
            if cur:
                lines.append(cur)
                cur = ""
            lines.append(word[: limit - 1] + "-")
            word = word[limit - 1:]
        trial = f"{cur} {word}".strip()
        if len(trial) <= limit:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def _fit(text: str, kind: str, width: float, sizes: list[float], max_lines: int) -> tuple[float, list[str]]:
    """Largest size whose wrapped text fits max_lines; otherwise smallest size, ellipsised."""
    max_lines = max(1, max_lines)
    for s in sizes:
        lines = _wrap(text, s, kind, width)
        if len(lines) <= max_lines:
            return s, lines
    s = sizes[-1]
    lines = _wrap(text, s, kind, width)[:max_lines]
    if lines:
        room = _max_chars(s, kind, width) - 1
        lines[-1] = lines[-1][:room].rstrip(" ,;:-") + "…"
    return s, lines


def _fit_box(text: str, kind: str, width: float, height: float, sizes: list[float], lh: float = 1.22):
    """Largest size whose wrapped text fits a width x height box."""
    for s in sizes:
        lines = _wrap(text, s, kind, width)
        if len(lines) * s * lh <= height:
            return s, lines
    s = sizes[-1]
    return _fit(text, kind, width, [s], int(height // (s * lh)))


def _text(x, y, s, size, fill, font, weight="400", anchor="", spacing="") -> str:
    extra = (f' text-anchor="{anchor}"' if anchor else "") + (f' letter-spacing="{spacing}"' if spacing else "")
    return (
        f'<text x="{x:.0f}" y="{y:.0f}" font-family="{font}" font-size="{size:.0f}" '
        f'font-weight="{weight}" fill="{fill}"{extra}>{escape(s)}</text>'
    )


def _lines(x, top, lines, size, line_h, fill, font, weight="400", anchor="") -> str:
    return "".join(
        _text(x, top + size * 0.88 + i * size * line_h, ln, size, fill, font, weight, anchor)
        for i, ln in enumerate(lines)
    )


def _decor(style: str, t: dict) -> str:
    if style == "editorial":
        return (
            f'<rect x="{MARGIN}" y="14" width="{CW}" height="5" fill="{t["ink"]}"/>'
            f'<rect x="{MARGIN}" y="23" width="{CW}" height="2" fill="{t["ink"]}"/>'
        )
    if style == "dark":
        return (
            '<defs>'
            f'<radialGradient id="glow" cx="90%" cy="0%" r="70%"><stop offset="0" stop-color="{t["accent"]}" stop-opacity="0.26"/>'
            f'<stop offset="1" stop-color="{t["accent"]}" stop-opacity="0"/></radialGradient>'
            '<pattern id="dots" width="24" height="24" patternUnits="userSpaceOnUse">'
            '<circle cx="2" cy="2" r="1.2" fill="#94a3b8" fill-opacity="0.16"/></pattern></defs>'
            f'<rect width="{W}" height="{H}" fill="url(#dots)"/><rect width="{W}" height="{H}" fill="url(#glow)"/>'
        )
    if style == "hot":
        return (
            '<defs>'
            f'<radialGradient id="heat" cx="0%" cy="100%" r="80%"><stop offset="0" stop-color="{t["accent"]}" stop-opacity="0.32"/>'
            f'<stop offset="1" stop-color="{t["accent"]}" stop-opacity="0"/></radialGradient></defs>'
            f'<rect width="{W}" height="{H}" fill="url(#heat)"/>'
            f'<rect width="{W}" height="10" fill="{t["accent"]}"/>'
        )
    return (
        f'<rect width="{W}" height="8" fill="{t["accent"]}"/>'
        f'<circle cx="{W - 10}" cy="20" r="150" fill="{t["panel"]}" fill-opacity="0.7"/>'
    )


# ── Visuals: each draws into the box (x, y, w, h) and returns SVG ──


def _vis_stat(v: dict, t: dict, x: float, y: float, w: float, h: float) -> str:
    value, label = _clean(v.get("value")), _clean(v.get("label"))
    if not value:
        return ""
    pad = 30
    inner = w - 2 * pad - 8
    l_size, l_lines = _fit_box(label, t["body_kind"], inner, h * 0.34, [30, 28, 26, 24])
    l_h = len(l_lines) * l_size * 1.25
    v_size = min(170, inner / (len(value) * 0.62), (h - 2 * pad - l_h - 8) / 0.9)
    block = v_size * 0.95 + 18 + l_h
    top = y + (h - block) / 2
    out = [
        f'<rect x="{x}" y="{y:.0f}" width="{w}" height="{h:.0f}" rx="22" fill="{t["panel"]}"/>',
        f'<rect x="{x + 14}" y="{y + 22:.0f}" width="8" height="{h - 44:.0f}" rx="4" fill="{t["accent"]}"/>',
        _text(x + pad + 8, top + v_size * 0.82, value, v_size, t["accent"], t["title_font"], "800"),
        _lines(x + pad + 8, top + v_size * 0.95 + 18, l_lines, l_size, 1.25, t["ink"], t["body_font"]),
    ]
    return "".join(out)


def _vis_versus(v: dict, t: dict, x: float, y: float, w: float, h: float, question: str = "") -> str:
    left, right = v.get("left") or {}, v.get("right") or {}
    gap = 16
    q_h = 0
    q_size, q_lines = 0, []
    if question:
        q_size, q_lines = _fit(question, "sans_bold", w - 28, [28, 26, 24], 1)
        q_h = 56
    ph = h - (q_h + 12 if q_h else 0)
    pw = (w - gap) / 2
    pad = 22
    out = []
    sides = [
        (x, left, t["accent"], t["on_accent"], t["on_accent"], None),
        (x + pw + gap, right, t["panel"], t["ink"], t["alt"], t["alt"]),
    ]
    for px, side, fill, ink, label_c, stroke in sides:
        stroke_attr = f' stroke="{stroke}" stroke-width="3"' if stroke else ""
        out.append(f'<rect x="{px:.0f}" y="{y:.0f}" width="{pw:.0f}" height="{ph:.0f}" rx="20" fill="{fill}"{stroke_attr}/>')
        label = _clip(side.get("label") or "", 14).upper()
        out.append(_text(px + pad, y + 36, label, 20, label_c, SANS, "800", spacing="2"))
        body = _clean(side.get("text"))
        s, ls = _fit_box(body, "sans_bold", pw - 2 * pad, ph - 62, [30, 28, 26, 24], 1.22)
        out.append(_lines(px + pad, y + 54, ls, s, 1.22, ink, SANS, "700"))
    cx, cy = x + w / 2, y + ph / 2
    out.append(f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="25" fill="{t["ink"]}" stroke="{t["bg"]}" stroke-width="5"/>')
    out.append(_text(cx, cy + 7, "VS", 20, t["bg"], SANS, "800", anchor="middle"))
    if q_lines:
        qy = y + ph + 12
        out.append(f'<rect x="{x}" y="{qy:.0f}" width="{w}" height="{q_h}" rx="16" fill="{t["ink"]}"/>')
        out.append(_text(x + w / 2, qy + q_h / 2 + q_size * 0.34, q_lines[0], q_size, t["bg"], SANS, "800", anchor="middle"))
    return "".join(out)


def _vis_steps(items: list[str], arrows: bool, t: dict, x: float, y: float, w: float, h: float) -> str:
    items = [i for i in (_clean(i) for i in items) if i][:3]
    n = len(items)
    if not n:
        return ""
    gap = 28 if arrows else 14
    row_h = min(104, (h - gap * (n - 1)) / n)
    block = n * row_h + (n - 1) * gap
    top = y + (h - block) / 2
    text_x = x + 88
    text_w = w - 88 - 22
    out = []
    for i, item in enumerate(items):
        ry = top + i * (row_h + gap)
        out.append(f'<rect x="{x}" y="{ry:.0f}" width="{w}" height="{row_h:.0f}" rx="18" fill="{t["panel"]}"/>')
        cy = ry + row_h / 2
        out.append(f'<circle cx="{x + 44}" cy="{cy:.0f}" r="24" fill="{t["accent"]}"/>')
        out.append(_text(x + 44, cy + 9, str(i + 1), 26, t["on_accent"], SANS, "800", anchor="middle"))
        s, ls = _fit_box(item, t["body_kind"], text_w, row_h - 16, [30, 28, 26, 24], 1.18)
        block_h = len(ls) * s * 1.18
        out.append(_lines(text_x, cy - block_h / 2, ls, s, 1.18, t["ink"], t["body_font"], "600"))
        if arrows and i < n - 1:
            ax, ay = x + 44, ry + row_h + gap / 2
            out.append(
                f'<polygon points="{ax - 11:.0f},{ay - 6:.0f} {ax + 11:.0f},{ay - 6:.0f} {ax:.0f},{ay + 8:.0f}" fill="{t["accent"]}"/>'
            )
    return "".join(out)


def _vis_bars(v: dict, t: dict, x: float, y: float, w: float, h: float) -> str:
    items = []
    for it in (v.get("items") or [])[:4]:
        try:
            val = float(it.get("value"))
        except (TypeError, ValueError):
            continue
        label, disp = _clip(it.get("label") or "", 30), _clean(it.get("display"))
        if val > 0 and label and disp:
            items.append((label, val, disp))
    if len(items) < 2:
        return ""
    n = len(items)
    row_h = min(84, h / n)
    top = y + (h - n * row_h) / 2
    vmax = max(v for _, v, _ in items)
    disp_w = max(len(d) for _, _, d in items) * 28 * 0.62 + 12
    track = w - disp_w
    out = []
    for i, (label, val, disp) in enumerate(items):
        ry = top + i * row_h
        out.append(_text(x, ry + 24, label, 24, t["muted"], SANS, "600"))
        bar_w = max(10, track * val / vmax)
        fill = t["accent"] if val == vmax else t["alt"]
        out.append(f'<rect x="{x}" y="{ry + 34:.0f}" width="{track:.0f}" height="{row_h - 46:.0f}" rx="9" fill="{t["panel"]}"/>')
        out.append(f'<rect x="{x}" y="{ry + 34:.0f}" width="{bar_w:.0f}" height="{row_h - 46:.0f}" rx="9" fill="{fill}"/>')
        out.append(_text(x + track + 12, ry + 34 + (row_h - 46) / 2 + 9, disp, 28, t["ink"], SANS, "800"))
    return "".join(out)


def _visual_from_card(card: dict) -> dict | None:
    v = card.get("visual")
    if isinstance(v, dict) and v.get("kind"):
        return v
    # Older cards: headline figure + 3 takeaways
    stat = card.get("stat") if isinstance(card.get("stat"), dict) else None
    if stat and _clean(stat.get("value")):
        return {"kind": "stat", "value": stat.get("value"), "label": stat.get("label")}
    pts = [p for p in (_clean(p) for p in (card.get("points") or [])) if p][:3]
    return {"kind": "points", "items": pts} if pts else None


def build_svg(card: dict, style: str = "professional") -> str:
    """Return a complete 2in x 2in (600x600 viewBox) SVG string for the card in the given theme."""
    style = style if style in THEMES else "professional"
    t = THEMES[style]

    title = _clean(card.get("title")) or "Today's tech story"
    site = _clip(card.get("site") or "Morning Edition", 22)
    date = _clean(card.get("date"))
    question = _clip(card.get("question") or "", 36)
    visual = _visual_from_card(card)
    try:
        heat = max(1, min(5, int(card.get("heat")))) if card.get("heat") is not None else None
    except (TypeError, ValueError):
        heat = None

    # header: kicker on the left, optional heat meter on the right
    kicker = _clean(card.get("kicker")).upper()
    k_chars = 20 if heat else 30
    if len(kicker) > k_chars:
        kicker = kicker[: k_chars - 1].rstrip() + "…"
    header = _text(MARGIN, 56, kicker, 22, t["accent"], t["kicker_font"], "700", spacing="3")
    if heat:
        bx = W - MARGIN - (5 * 18 + 4 * 5)
        header += _text(bx - 10, 56, "HEAT", 20, t["muted"], SANS, "700", anchor="end", spacing="2")
        for i in range(5):
            on = i < heat
            fill = t["accent"] if on else t["rule"]
            header += f'<rect x="{bx + i * 23}" y="40" width="18" height="16" rx="3" fill="{fill}"/>'

    # title
    sizes = [44, 40, 36, 32] if visual else [64, 56, 48, 40]
    t_size, t_lines = _fit(title, t["title_kind"], CW, sizes, 3 if visual else 5)
    t_top = 76
    t_h = len(t_lines) * t_size * 1.12
    title_svg = _lines(MARGIN, t_top, t_lines, t_size, 1.12, t["ink"], t["title_font"], "800")

    # visual
    zy = t_top + t_h + 22
    zh = ZONE_BOTTOM - zy
    vis_svg = ""
    if visual and zh > 90:
        kind = visual.get("kind")
        if kind == "stat":
            vis_svg = _vis_stat(visual, t, MARGIN, zy, CW, zh)
        elif kind == "versus":
            vis_svg = _vis_versus(visual, t, MARGIN, zy, CW, zh, question)
        elif kind == "bars":
            vis_svg = _vis_bars(visual, t, MARGIN, zy, CW, zh)
        elif kind == "flow":
            vis_svg = _vis_steps(visual.get("steps") or [], True, t, MARGIN, zy, CW, zh)
        else:
            vis_svg = _vis_steps(visual.get("items") or [], False, t, MARGIN, zy, CW, zh)

    footer = (
        f'<rect x="{MARGIN}" y="{H - 62}" width="{CW}" height="2" fill="{t["rule"]}"/>'
        + _text(MARGIN, H - 22, site, 24, t["ink"], t["title_font"], "800")
        + (_text(W - MARGIN, H - 22, date, 20, t["muted"], SANS, anchor="end") if date else "")
    )
    aria = escape(f"{title}. {site}")
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="2in" height="2in" viewBox="0 0 {W} {H}" role="img" aria-label="{aria}">'
        f'<title>{escape(title)}</title>'
        f'<rect width="{W}" height="{H}" fill="{t["bg"]}"/>'
        + _decor(style, t) + header + title_svg + vis_svg + footer + "</svg>"
    )


async def render_png(svg: str, scale: int = 2) -> bytes:
    """Rasterise an SVG built by build_svg() to PNG (1200x1200 at scale 2 = 2in at 600 dpi)."""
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
