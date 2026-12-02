"""LinkedIn share card: build an SVG from structured text, render it to PNG.

The model only supplies *text* (kicker, title, one headline figure, three takeaways).
Layout is fixed code, so nothing can overflow or overlap the way a model-drawn SVG can.

Fonts are system stacks on purpose: an SVG shown through <img> cannot load web fonts, and a
system stack makes the in-app preview and the Chromium PNG render identically. Text width is
estimated with deliberately generous glyph metrics so a wider fallback font still fits.
"""

from __future__ import annotations

import re
from xml.sax.saxutils import escape

from playwright.async_api import async_playwright

W, H = 1080, 1350  # 4:5 portrait: the tallest ratio LinkedIn shows uncropped in the feed
MARGIN = 84
CONTENT_W = W - 2 * MARGIN
FOOTER_TOP = H - 190

SANS = "-apple-system, 'Helvetica Neue', 'Segoe UI', Arial, sans-serif"
SERIF = "Georgia, 'Times New Roman', serif"
MONO = "'SF Mono', Menlo, Consolas, 'Courier New', monospace"

# average glyph width as a fraction of font size (generous)
_GLYPH = {"sans_bold": 0.60, "sans": 0.55, "serif_bold": 0.62, "serif": 0.56, "mono": 0.62}

THEMES = {
    "professional": dict(
        bg="#ffffff", ink="#0f172a", muted="#64748b", accent="#0a66c2", panel="#e6f1fc",
        rule="#e2e8f0", on_accent="#ffffff", title_font=SANS, title_kind="sans_bold",
        body_font=SANS, body_kind="sans", kicker_font=SANS,
    ),
    "editorial": dict(
        bg="#faf6ee", ink="#1c1917", muted="#78716c", accent="#b91c1c", panel="#f1e4d0",
        rule="#d6cfc2", on_accent="#ffffff", title_font=SERIF, title_kind="serif_bold",
        body_font=SERIF, body_kind="serif", kicker_font=SANS,
    ),
    "dark": dict(
        bg="#0b1220", ink="#f1f5f9", muted="#94a3b8", accent="#2dd4bf", panel="#13263f",
        rule="#1e293b", on_accent="#0b1220", title_font=SANS, title_kind="sans_bold",
        body_font=SANS, body_kind="sans", kicker_font=MONO,
    ),
}

_NON_BMP = re.compile(r"[\U00010000-\U0010ffff​-‏⁠﻿]")


def _clean(text) -> str:
    """Single-line plain text: no emoji / zero-width chars (they break width estimates)."""
    return re.sub(r"\s+", " ", _NON_BMP.sub("", str(text or ""))).strip()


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


def _text(x, y, s, size, fill, font, weight="400", anchor="", spacing="") -> str:
    extra = (f' text-anchor="{anchor}"' if anchor else "") + (f' letter-spacing="{spacing}"' if spacing else "")
    return (
        f'<text x="{x:.0f}" y="{y:.0f}" font-family="{font}" font-size="{size:.0f}" '
        f'font-weight="{weight}" fill="{fill}"{extra}>{escape(s)}</text>'
    )


def _lines(x, top, lines, size, line_h, fill, font, weight="400") -> str:
    return "".join(
        _text(x, top + size * 0.88 + i * size * line_h, ln, size, fill, font, weight) for i, ln in enumerate(lines)
    )


def _decor(style: str, t: dict) -> str:
    if style == "editorial":
        return (
            f'<rect x="{MARGIN}" y="52" width="{CONTENT_W}" height="6" fill="{t["ink"]}"/>'
            f'<rect x="{MARGIN}" y="66" width="{CONTENT_W}" height="2" fill="{t["ink"]}"/>'
        )
    if style == "dark":
        return (
            '<defs>'
            f'<radialGradient id="glow" cx="85%" cy="8%" r="60%"><stop offset="0" stop-color="{t["accent"]}" stop-opacity="0.28"/>'
            f'<stop offset="1" stop-color="{t["accent"]}" stop-opacity="0"/></radialGradient>'
            '<pattern id="dots" width="36" height="36" patternUnits="userSpaceOnUse">'
            '<circle cx="2" cy="2" r="1.6" fill="#94a3b8" fill-opacity="0.18"/></pattern></defs>'
            f'<rect width="{W}" height="{H}" fill="url(#dots)"/><rect width="{W}" height="{H}" fill="url(#glow)"/>'
        )
    return (
        f'<rect width="{W}" height="14" fill="{t["accent"]}"/>'
        f'<circle cx="{W - 60}" cy="150" r="300" fill="{t["panel"]}"/>'
        f'<circle cx="{W - 60}" cy="150" r="190" fill="none" stroke="{t["accent"]}" stroke-opacity="0.18" stroke-width="2"/>'
    )


def build_svg(card: dict, style: str = "professional") -> str:
    """Return a complete 1080x1350 SVG string for the card in the given theme."""
    style = style if style in THEMES else "professional"
    t = THEMES[style]

    kicker = _clean(card.get("kicker")).upper()
    title = _clean(card.get("title")) or "Today's tech story"
    points = [p for p in (_clean(p) for p in (card.get("points") or [])) if p][:3]
    site = _clean(card.get("site")) or "Morning Edition"
    date = _clean(card.get("date"))
    stat = card.get("stat") if isinstance(card.get("stat"), dict) else None
    stat_value = _clean(stat.get("value")) if stat else ""
    stat_label = _clean(stat.get("label")) if stat else ""
    if not stat_value:
        stat_value = stat_label = ""

    # kicker is letter-spaced: keep it to one line
    kicker_chars = int(CONTENT_W // (26 * 0.62 + 4))
    if len(kicker) > kicker_chars:
        kicker = kicker[: kicker_chars - 1].rstrip() + "…"

    y0 = 200
    avail = FOOTER_TOP - y0
    chosen = None
    for scale in (1.0, 0.88, 0.76):
        title_sizes = [round(s * scale) for s in (70, 62, 56, 50)]
        t_size, t_lines = _fit(title, t["title_kind"], CONTENT_W, title_sizes, 4)
        t_lh = 1.12
        t_h = len(t_lines) * t_size * t_lh

        sections = [("title", t_h)]

        s_size = min(140 * scale, CONTENT_W - 88)
        if stat_value:
            s_size = min(s_size, (CONTENT_W - 88) / (len(stat_value) * 0.62))
            l_size = 32 * scale
            l_lines = _wrap(stat_label, l_size, t["body_kind"], CONTENT_W - 88)[:2]
            panel_h = 44 + s_size * 0.95 + 12 + len(l_lines) * l_size * 1.3 + 44
            sections.append(("stat", panel_h))

        p_size = 36 * scale
        rows = []
        for p in points:
            ln = _wrap(p, p_size, t["body_kind"], CONTENT_W - 72)
            if len(ln) > 2:
                ln = ln[:2]
                room = _max_chars(p_size, t["body_kind"], CONTENT_W - 72) - 1
                ln[-1] = ln[-1][:room].rstrip(" ,;:-") + "…"
            rows.append((ln, max(48, len(ln) * p_size * 1.3) + 24))
        if rows:
            sections.append(("points", sum(h for _, h in rows)))

        used = sum(h for _, h in sections)
        gaps = len(sections) - 1
        chosen = dict(
            scale=scale, t_size=t_size, t_lines=t_lines, t_lh=t_lh, s_size=s_size,
            l_size=32 * scale, p_size=p_size, rows=rows, sections=sections, used=used, gaps=gaps,
        )
        if used + 36 * gaps <= avail:
            break

    c = chosen
    gap = 0 if c["gaps"] == 0 else max(36, min(80, (avail - c["used"]) / c["gaps"]))
    parts: list[str] = []
    y = y0
    for name, h in c["sections"]:
        if name == "title":
            parts.append(_lines(MARGIN, y, c["t_lines"], c["t_size"], c["t_lh"], t["ink"], t["title_font"], "800"))
        elif name == "stat":
            parts.append(f'<rect x="{MARGIN}" y="{y:.0f}" width="{CONTENT_W}" height="{h:.0f}" rx="24" fill="{t["panel"]}"/>')
            parts.append(f'<rect x="{MARGIN}" y="{y + 24:.0f}" width="8" height="{h - 48:.0f}" rx="4" fill="{t["accent"]}"/>')
            vy = y + 44 + c["s_size"] * 0.82
            parts.append(_text(MARGIN + 44, vy, stat_value, c["s_size"], t["accent"], t["title_font"], "800"))
            l_lines = _wrap(stat_label, c["l_size"], t["body_kind"], CONTENT_W - 88)[:2]
            parts.append(_lines(MARGIN + 44, y + 44 + c["s_size"] * 0.95 + 12, l_lines, c["l_size"], 1.3, t["ink"], t["body_font"]))
        else:  # points
            py = y
            for i, (ln, rh) in enumerate(c["rows"]):
                cy = py + 24
                parts.append(f'<circle cx="{MARGIN + 24}" cy="{cy:.0f}" r="24" fill="{t["accent"]}"/>')
                parts.append(_text(MARGIN + 24, cy + 9, str(i + 1), 26, t["on_accent"], SANS, "800", anchor="middle"))
                parts.append(_lines(MARGIN + 72, py + 2, ln, c["p_size"], 1.3, t["ink"], t["body_font"]))
                py += rh
        y += h + gap

    header = (
        f'<rect x="{MARGIN}" y="104" width="64" height="8" fill="{t["accent"]}"/>'
        + _text(MARGIN, 160, kicker, 26, t["accent"], t["kicker_font"], "700", spacing="4")
    )
    footer = (
        f'<rect x="{MARGIN}" y="{H - 150}" width="{CONTENT_W}" height="2" fill="{t["rule"]}"/>'
        + _text(MARGIN, H - 92, site, 32, t["ink"], t["title_font"], "800")
        + _text(MARGIN, H - 50, "Full story and sources in the comments", 24, t["muted"], SANS)
        + (_text(W - MARGIN, H - 92, date, 26, t["muted"], SANS, anchor="end") if date else "")
    )
    aria = escape(f"{title}. {site}")
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{aria}">'
        f'<title>{escape(title)}</title>'
        f'<rect width="{W}" height="{H}" fill="{t["bg"]}"/>'
        + _decor(style, t) + header + "".join(parts) + footer + "</svg>"
    )


async def render_png(svg: str, scale: int = 2) -> bytes:
    """Rasterise an SVG built by build_svg() to PNG (2160x2700 at scale 2) with headless Chromium."""
    html = (
        '<!doctype html><html><head><meta charset="utf-8"><style>html,body{margin:0;padding:0}svg{display:block}</style>'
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
