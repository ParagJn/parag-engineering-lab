"""Ask the model for SVG, then clean it. Model output is untrusted, so it is parsed and
sanitised before it is saved or rendered."""

import re
import sys
from dataclasses import dataclass, field
from xml.etree.ElementTree import ParseError as XmlParseError

from defusedxml import ElementTree as SafeET
from defusedxml.common import DefusedXmlException
from lxml import etree

from llm import IcaCompletionAgent
from sizes import RatioGroup

SVG_NS = "http://www.w3.org/2000/svg"
FONT = "IBM Plex Sans"

SYSTEM_PROMPT = f"""You are an expert SVG illustrator who designs polished graphics for blogs, social cards and slides.

Reply with ONE complete, self-contained SVG document and nothing else: no prose, no markdown fences.

Hard rules:
- The root is <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 W H" width="W" height="H"> with the exact W and H given.
- No <script>, no <foreignObject>, no event-handler attributes, no <image>, no external URLs or files of any kind.
  Draw everything with vector shapes, paths, gradients (<defs>) and text.
- Text uses font-family="{FONT}, Helvetica, Arial, sans-serif". Keep text short, make it large and readable,
  keep it inside the canvas with generous margins, and never let text overlap other text.
  Use text-anchor and explicit x/y; SVG does not wrap text, so split long lines into separate <text> or <tspan> rows yourself.
- Fill the whole canvas with a deliberate background (solid, gradient or pattern); never leave it transparent.
- Compose for the canvas shape: a clear focal point, strong contrast, a restrained palette (3 to 5 colours).
- Prefer clean flat or gradient styling over clutter. Abstract, geometric, diagrammatic and typographic work is
  your strength; do not attempt photorealism."""

STATIC_RULE = "\n- This is a still image: do not include any animation (no <animate>, <set>, or CSS animation)."

ANIMATION_RULES = """

ANIMATION (this graphic must be animated):
- It plays as a seamless loop of exactly {duration:g} seconds. Use SMIL (<animate>, <animateTransform>, <animateMotion>, <set>)
  and/or CSS @keyframes inside a <style> element. No JavaScript.
- Every animation repeats forever (repeatCount="indefinite" or animation-iteration-count: infinite) and lasts {duration:g} seconds
  or an exact divisor of it ({half:g}, {quarter:g}), so the loop restarts cleanly. Make the last state flow into the first.
- The composition must look complete and well balanced at every moment, never blank at the start. The title text stays
  readable the whole time (static, or a very subtle motion).
- Motion is purposeful and calm: drifting or orbiting shapes, pulsing glows, lines drawing on (stroke-dasharray / stroke-dashoffset),
  rotating rings, flowing gradients. No flicker or strobing.
- Animate only transform, opacity, stroke-dashoffset, fill / stroke colours and gradient stops. Never animate href or xlink:href."""


@dataclass
class SvgResult:
    svg: str
    model: str
    warnings: list[str] = field(default_factory=list)
    animated: bool = False


class SvgError(RuntimeError):
    pass


def build_system_prompt(animate: bool, duration: float = 4.0) -> str:
    if not animate:
        return SYSTEM_PROMPT + STATIC_RULE
    return SYSTEM_PROMPT + ANIMATION_RULES.format(duration=duration, half=duration / 2, quarter=duration / 4)


def build_user_prompt(prompt: str, group: RatioGroup, style: str, palette: list[str] | None) -> str:
    lines = [
        f"Canvas: {group.width} x {group.height} px (aspect {group.ratio[0]}:{group.ratio[1]}). "
        f'Use viewBox="0 0 {group.width} {group.height}" width="{group.width}" height="{group.height}".',
        f"Brief: {prompt.strip()}",
    ]
    if style.strip():
        lines.append(f"Style direction: {style.strip()}")
    if palette:
        lines.append("Use this palette (hex): " + ", ".join(palette))
    return "\n".join(lines)


_FENCE = re.compile(r"```(?:svg|xml)?\s*(.*?)```", re.S | re.I)


def extract_svg(text: str) -> str:
    """Pull the <svg>...</svg> block out of a reply (tolerates fences and chatter around it)."""
    for m in _FENCE.finditer(text):
        if "<svg" in m.group(1):
            text = m.group(1)
            break
    start = text.find("<svg")
    end = text.rfind("</svg>")
    if start < 0 or end < 0:
        raise SvgError("reply did not contain a complete <svg>...</svg> block")
    return text[start : end + len("</svg>")]


def _local(tag: object) -> str:
    return tag.split("}", 1)[1] if isinstance(tag, str) and "}" in tag else str(tag)


_ANIMATION_TAGS = {"animate", "set", "animatetransform", "animatemotion"}
_BANNED_TAGS = {
    "script", "foreignobject", "image", "iframe", "object", "embed", "audio", "video", "canvas",
    "animatecolor",
} | _ANIMATION_TAGS
_URL_IN_STYLE = re.compile(r"url\(\s*['\"]?\s*(?!#)", re.I)
_IMPORT = re.compile(r"@import", re.I)
# animation value attributes must never smuggle in a link or script
_EXTERNAL_VALUE = re.compile(r"url\(\s*['\"]?\s*(?!#)|https?:|javascript:|data:", re.I)
_ANIM_VALUE_ATTRS = ("values", "from", "to", "by")


def count_animations(svg: str) -> int:
    """How many animation elements / @keyframes blocks the SVG contains."""
    try:
        root = etree.fromstring(svg.encode("utf-8"), etree.XMLParser(resolve_entities=False, no_network=True))
    except etree.XMLSyntaxError:
        return 0
    n = 0
    for el in root.iter():
        if not isinstance(el.tag, str):
            continue
        name = _local(el.tag).lower()
        if name in _ANIMATION_TAGS:
            n += 1
        elif name == "style" and el.text and "@keyframes" in el.text.lower():
            n += el.text.lower().count("@keyframes")
    return n


def sanitize_svg(svg: str, width: int, height: int, allow_animation: bool = False) -> tuple[str, list[str]]:
    """Parse, strip anything active or external, and pin the canvas size. Returns (svg, warnings).

    With allow_animation, SMIL elements and CSS @keyframes are kept, but an animation that targets
    href or carries an external URL is removed.
    """
    warnings: list[str] = []
    try:
        SafeET.fromstring(svg.encode("utf-8"))  # rejects entity bombs / external entities
        parser = etree.XMLParser(resolve_entities=False, no_network=True, remove_comments=True, remove_pis=True)
        root = etree.fromstring(svg.encode("utf-8"), parser)
    except (etree.XMLSyntaxError, XmlParseError, DefusedXmlException, ValueError) as err:
        raise SvgError(f"SVG is not valid XML: {err}") from err

    if _local(root.tag).lower() != "svg":
        raise SvgError(f"root element is <{_local(root.tag)}>, expected <svg>")

    banned = _BANNED_TAGS - _ANIMATION_TAGS if allow_animation else _BANNED_TAGS
    removed: set[str] = set()
    for el in list(root.iter()):
        if not isinstance(el.tag, str):
            continue
        name = _local(el.tag).lower()
        if name in banned and el is not root:
            removed.add(name)
            el.getparent().remove(el)
            continue
        if name in _ANIMATION_TAGS:
            target = (el.get("attributeName") or "").lower()
            bad_value = any(_EXTERNAL_VALUE.search(el.get(a) or "") for a in _ANIM_VALUE_ATTRS)
            if "href" in target or bad_value:
                removed.add(f"{name} targeting a link")
                el.getparent().remove(el)
                continue
        if name == "style" and el.text and (_URL_IN_STYLE.search(el.text) or _IMPORT.search(el.text)):
            removed.add("style with external url/@import")
            el.getparent().remove(el)
            continue
        for attr in list(el.attrib):
            local = _local(attr).lower()
            value = el.attrib[attr]
            if local.startswith("on"):
                del el.attrib[attr]
                removed.add(f"{local} attribute")
            elif local == "href" and not value.strip().startswith("#"):
                del el.attrib[attr]
                removed.add("external href")
            elif local == "style" and (_URL_IN_STYLE.search(value) or _IMPORT.search(value)):
                del el.attrib[attr]
                removed.add("style with external url")
            elif isinstance(value, str) and re.match(r"\s*url\(\s*['\"]?\s*(?!#)", value, re.I):
                del el.attrib[attr]
                removed.add(f"external url in {local}")

    if removed:
        warnings.append("Removed unsafe content from the SVG: " + ", ".join(sorted(removed)))

    if root.get("viewBox") is None:
        warnings.append("Model omitted viewBox; set to the canvas.")
    root.set("viewBox", f"0 0 {width} {height}")
    root.set("width", str(width))
    root.set("height", str(height))
    if root.nsmap.get(None) != SVG_NS and _local(root.tag) == root.tag:
        root.set("xmlns", SVG_NS)

    out = etree.tostring(root, encoding="unicode")
    return out, warnings


async def generate_svg(
    agent: IcaCompletionAgent,
    prompt: str,
    group: RatioGroup,
    style: str = "",
    palette: list[str] | None = None,
    max_tokens: int = 12000,
    animate: bool = False,
    duration: float = 4.0,
) -> SvgResult:
    """One model call per aspect-ratio group, with a single retry if the reply isn't usable SVG
    (or, when animation was asked for, if it contains no animation)."""
    system = build_system_prompt(animate, duration)
    user = build_user_prompt(prompt, group, style, palette)
    last_error = ""
    fallback: SvgResult | None = None
    for attempt in (1, 2):
        ask = user if attempt == 1 else (
            f"{user}\n\nYour previous reply could not be used ({last_error}). "
            "Reply again with ONLY one complete <svg>...</svg> document, kept compact enough to finish."
        )
        text = await agent.complete(system, ask, max_tokens)
        try:
            svg, warnings = sanitize_svg(extract_svg(text), group.width, group.height, allow_animation=animate)
        except SvgError as err:
            last_error = str(err)
            print(f"[svg_gen] ratio={group.key} attempt={attempt} unusable: {err}", file=sys.stderr, flush=True)
            continue
        animated = animate and count_animations(svg) > 0
        if animate and not animated:
            last_error = "it contained no <animate>/<animateTransform>/<set> elements or @keyframes"
            print(f"[svg_gen] ratio={group.key} attempt={attempt} no animation found", file=sys.stderr, flush=True)
            fallback = SvgResult(svg=svg, model=agent.last_model, warnings=warnings, animated=False)
            continue
        if attempt == 2:
            warnings.append(f"Needed a second attempt (first: {last_error}).")
        return SvgResult(svg=svg, model=agent.last_model, warnings=warnings, animated=animated)
    if fallback is not None:
        fallback.warnings.append(f"The model returned no animation after 2 attempts ({last_error}); rendered as a still image.")
        return fallback
    raise SvgError(f"Model did not return usable SVG for {group.key} after 2 attempts: {last_error}")
