"""SVG Image MCP server (stdio).

Tools:
  generate_image(prompt, sizes, style, palette, name, include_svg)  -> PNG file paths
  list_size_presets()                                               -> the size table

IBM ICA has no image model, so a Claude model writes SVG and Chromium rasterises it.
Never print() to stdout in this project: stdout carries the MCP protocol.
"""

import asyncio
import re
import sys
import tempfile
import time
from contextlib import asynccontextmanager
from pathlib import Path

# make sibling modules importable whatever directory the server is launched from
sys.path.insert(0, str(Path(__file__).resolve().parent))

from mcp.server.fastmcp import FastMCP  # noqa: E402

from config import get_settings  # noqa: E402
from llm import build_agent  # noqa: E402
from renderer import Renderer  # noqa: E402
from sizes import DEFAULT_SIZES, PRESETS, RatioGroup, group_by_ratio, resolve_sizes, slugify  # noqa: E402
from svg_gen import SvgError, SvgResult, generate_svg  # noqa: E402
from video import (  # noqa: E402
    capture_size, clamp_duration, encode, ffmpeg_available, frame_times, resolve_formats,
)

settings = get_settings()
renderer = Renderer(settings.max_parallel_renders)

MAX_PROMPT_CHARS = 2000
MAX_STYLE_CHARS = 300
_HEX = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")


@asynccontextmanager
async def lifespan(_server: FastMCP):
    try:
        yield
    finally:
        await renderer.close()


mcp = FastMCP("svg-image", lifespan=lifespan)


def _clean_palette(palette: list[str] | None) -> list[str]:
    colours = [c.strip() for c in (palette or []) if isinstance(c, str)]
    bad = [c for c in colours if not _HEX.match(c)]
    if bad:
        raise ValueError(f"palette entries must be hex colours like #1a73e8, got {bad}")
    return colours[:8]


def _new_job_dir(base: Path, slug: str) -> Path:
    stamp = time.strftime("%Y%m%d-%H%M%S")
    candidate = base / f"{stamp}-{slug}"
    n = 2
    while candidate.exists():
        candidate = base / f"{stamp}-{slug}-{n}"
        n += 1
    candidate.mkdir(parents=True)
    return candidate


@mcp.tool()
def list_size_presets() -> dict:
    """List the available size presets (key, pixels and typical use) for generate_image."""
    return {
        "default": DEFAULT_SIZES,
        "presets": [
            {"key": p.key, "width": p.width, "height": p.height, "aspect": f"{p.ratio[0]}:{p.ratio[1]}", "use": p.use}
            for p in PRESETS.values()
        ],
        "note": "Presets with the same aspect ratio (square + thumb) share one generated design; "
        "different ratios are each designed separately.",
    }


@mcp.tool()
async def generate_image(
    prompt: str,
    sizes: list[str] | None = None,
    style: str = "",
    palette: list[str] | None = None,
    name: str | None = None,
    include_svg: bool = True,
    animate: bool = False,
    duration: float = 4.0,
    formats: list[str] | None = None,
) -> dict:
    """Create an image from a text brief by having a model draw SVG and rendering it to PNG.

    Best for diagrams, infographic and quote cards, abstract or geometric hero art, icons and
    typographic covers. It cannot make photos or realistic scenes.

    Args:
        prompt: What the image should show, including any exact text to render (title, tagline).
        sizes: Preset keys, e.g. ["og", "square"]. Defaults to ["og"]. See list_size_presets.
        style: Optional art direction, e.g. "dark, minimal, blueprint lines".
        palette: Optional hex colours the design should use, e.g. ["#0f172a", "#38bdf8"].
        name: Optional short name used in the folder and file names.
        include_svg: Also keep the generated .svg next to the PNGs.
        animate: Make it a seamless looping animation. You still get a PNG (the first frame, handy
            as a poster or fallback), the animated .svg, and a GIF and/or MP4 per size.
        duration: Loop length in seconds when animate is true (1 to 10, default 4).
        formats: Animated outputs to produce, any of "gif", "mp4". Defaults to both.

    Returns absolute paths. The files stay in the job folder: copy the file you want into your project.
    Animated results list their clips under "animations".
    """
    prompt = (prompt or "").strip()
    if not prompt:
        raise ValueError("prompt is required")
    if len(prompt) > MAX_PROMPT_CHARS:
        raise ValueError(f"prompt is too long ({len(prompt)} chars, max {MAX_PROMPT_CHARS})")
    style = (style or "").strip()[:MAX_STYLE_CHARS]
    colours = _clean_palette(palette)
    presets = resolve_sizes(sizes)
    groups = group_by_ratio(presets)

    agent = build_agent(settings, "svg-image")
    if not agent.configured:
        raise RuntimeError(
            "IBM ICA is not configured. Copy SVG-Image-MCP/.env.example to .env and set "
            "IBM_ICA_ENDPOINT and IBM_ICA_API_KEY."
        )

    warnings: list[str] = []

    clip_formats: list[str] = []
    clip_seconds = clamp_duration(duration)
    if animate:
        clip_formats = resolve_formats(formats)
        if not ffmpeg_available():
            warnings.append("ffmpeg was not found on PATH, so no GIF/MP4 was made (the animated SVG and PNG still are).")
            clip_formats = []
        if clip_seconds != duration:
            warnings.append(f"duration adjusted to {clip_seconds:g}s (allowed range 1 to 10).")

    # one model call per aspect ratio, concurrently
    async def design(group: RatioGroup) -> SvgResult:
        return await generate_svg(
            agent, prompt, group, style, colours, settings.svg_max_tokens, animate=animate, duration=clip_seconds
        )

    outcomes = await asyncio.gather(*(design(g) for g in groups), return_exceptions=True)

    designs: dict[str, SvgResult] = {}
    for group, outcome in zip(groups, outcomes):
        if isinstance(outcome, BaseException):
            if isinstance(outcome, (SvgError, RuntimeError)):
                warnings.append(f"No image for {[p.key for p in group.presets]}: {outcome}")
                continue
            raise outcome
        designs[group.key] = outcome
        warnings.extend(f"[{group.key}] {w}" for w in outcome.warnings)
    if not designs:
        raise RuntimeError("; ".join(warnings) or "no image could be generated")

    slug = slugify(name or prompt)
    job_dir = _new_job_dir(settings.output_dir, slug)

    files: list[dict] = []
    svg_paths: list[str] = []
    jobs = []
    for group in groups:
        design_result = designs.get(group.key)
        if design_result is None:
            continue
        if include_svg:
            svg_path = job_dir / f"{slug}-{group.key.replace('x', '-')}.svg"
            svg_path.write_text(design_result.svg, encoding="utf-8")
            svg_paths.append(str(svg_path))
        for preset in group.presets:
            png_path = job_dir / f"{slug}-{preset.key}-{preset.width}x{preset.height}.png"
            jobs.append((group, design_result, preset, png_path))

    def _still(g: RatioGroup, d: SvgResult, p, path: Path):
        if d.animated:
            # an <img> would catch the animation at a random moment; pin the poster to t=0
            return renderer.render_frames(d.svg, p.width, p.height, [0.0], lambda _i: path)
        return renderer.render(d.svg, g.width, g.height, p.width, p.height, path)

    renders = await asyncio.gather(*(_still(g, d, p, path) for g, d, p, path in jobs), return_exceptions=True)
    for (group, _d, preset, path), outcome in zip(jobs, renders):
        if isinstance(outcome, BaseException):
            warnings.append(f"Render failed for {preset.key}: {outcome}")
            continue
        files.append(
            {"size": preset.key, "width": preset.width, "height": preset.height, "png_path": str(path)}
        )
    if not files:
        raise RuntimeError("Rendering failed for every size. " + "; ".join(warnings))

    animations: list[dict] = []
    if animate and clip_formats:
        rendered = {f["png_path"] for f in files}
        clip_jobs = [
            (design_result, preset, path)
            for _g, design_result, preset, path in jobs
            if design_result.animated and str(path) in rendered
        ]
        if not clip_jobs:
            warnings.append("The model produced no animation, so there is no GIF/MP4 (only still PNGs).")
        clip_results = await asyncio.gather(
            *(
                _make_clips(d.svg, preset, path.with_suffix(""), clip_formats, clip_seconds)
                for d, preset, path in clip_jobs
            ),
            return_exceptions=True,
        )
        for (_d, preset, _path), outcome in zip(clip_jobs, clip_results):
            if isinstance(outcome, BaseException):
                warnings.append(f"Animation failed for {preset.key}: {outcome}")
                continue
            animations.extend(outcome)

    result = {
        "job_dir": str(job_dir),
        "files": files,
        "svg_paths": svg_paths,
        "model": next(iter(designs.values())).model,
        "warnings": warnings,
    }
    if animate:
        result["animated"] = bool(animations) or any(d.animated for d in designs.values())
        result["duration_seconds"] = clip_seconds
        result["animations"] = animations
        result["note"] = "PNG files are the first frame of the animation. Use the GIF or MP4 for motion."
    return result


async def _make_clips(svg: str, preset, stem: Path, formats: list[str], seconds: float) -> list[dict]:
    """Capture frames for one preset, then encode each requested format from them."""
    cap_w, cap_h = capture_size(preset.width, preset.height)
    times = frame_times(seconds)
    out: list[dict] = []
    with tempfile.TemporaryDirectory(prefix="svgimg-frames-") as tmp:
        frames = Path(tmp)
        await renderer.render_frames(svg, cap_w, cap_h, times, lambda i: frames / f"frame_{i:04d}.png")
        for fmt in formats:
            target = stem.parent / f"{stem.name}.{fmt}"
            await encode(frames, fmt, target, cap_w, cap_h)
            out.append(
                {"size": preset.key, "format": fmt, "path": str(target), "frame_width": cap_w, "frame_height": cap_h}
            )
    return out


if __name__ == "__main__":
    mcp.run(transport="stdio")
