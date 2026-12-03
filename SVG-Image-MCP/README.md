# SVG Image MCP

A local [MCP](https://modelcontextprotocol.io) server that turns a text prompt into PNG images.

IBM ICA has no image-generation model, so a Claude model on ICA **writes SVG**, the server cleans it, and headless Chromium **renders it to PNG** at common sizes. The tool returns file paths. The calling project copies the PNG it wants into its own folder.

Good for: diagrams, infographic and quote cards, abstract or geometric hero art, icons, typographic covers.
Not for: photos or realistic scenes.

## Tools

| Tool | What it does |
|---|---|
| `generate_image(prompt, sizes, style, palette, name, include_svg, animate, duration, formats)` | Designs and renders the image. Returns `job_dir`, `files[]` (size, width, height, `png_path`), `svg_paths`, `model`, `warnings`. With `animate`, also `animations[]` (size, format, path), `duration_seconds` and `animated`. |
| `list_size_presets()` | Lists the size presets. |

Size presets: `og` 1200x630 (default), `square` 1080x1080, `hero` 1920x1080, `story` 1080x1920, `thumb` 512x512.
Sizes with the same aspect ratio (`square` + `thumb`) share one design. Each different ratio is designed separately, so the default costs one model call and `["og","square","story"]` costs three.

Output goes to `OUTPUT_DIR` from `.env` (default `output/`, git-ignored), in a `<timestamp>-<slug>/` folder per request.

## Animation

Set `animate: true` (say "animated" or "looping" in the prompt) for a seamless loop. The model writes SVG with SMIL or CSS animation, and you get, per size:
- the animated `.svg` (plays in browsers, keeps it small and sharp),
- a `.gif` and/or `.mp4` (`formats`, default both),
- the `.png`, which is the **first frame** (a poster or fallback).

`duration` is 1 to 10 seconds (default 4). Frames are captured by pausing the animation and stepping through exact timestamps at 15 fps, then encoded with ffmpeg, so playback is smooth and deterministic. Capture is capped at 1280 px on the longest side, and GIFs are scaled to 720 px. Needs `ffmpeg` on PATH (without it you still get the animated SVG and PNG, plus a warning). If the model returns no animation after one retry, you get a still image and a warning. Animated runs take longer: expect about 20 to 60 seconds.

## Setup

```bash
/Users/paragjain/dev-works/myenv/bin/pip install -r requirements.txt
/Users/paragjain/dev-works/myenv/bin/python -m playwright install chromium   # skip if already installed
cp .env.example .env     # then set IBM_ICA_ENDPOINT and IBM_ICA_API_KEY
```

## Register with Claude Code

```bash
claude mcp add svg-image --scope user -- \
  /Users/paragjain/dev-works/myenv/bin/python \
  /Users/paragjain/dev-works/parag-engineering-lab/SVG-Image-MCP/server.py
```

Restart Claude Code, then check `/mcp`: `svg-image` should be connected with 2 tools. In any project, ask for example: *"Use the svg-image tool to make an OG image titled 'Why SVG beats stock art', dark and minimal, then copy it into ./public/."*

This is a stdio server: it has no port and no `start.sh`, so it is not in the lab launcher.

## Layout

```
server.py          FastMCP stdio server, the two tools
config.py          settings from .env (absolute path, so cwd doesn't matter)
ibm_ica_client.py  lab ICA client (logs go to stderr, stdout is the MCP protocol)
llm.py             ICA completion agent with content-filter fallback
svg_gen.py         prompt, extract <svg>, sanitise, one retry
renderer.py        Playwright renderer: PNG, plus stepped frame capture for animation (blocks all network)
video.py           ffmpeg encoding to GIF / MP4, duration and format rules
sizes.py           presets, grouping by aspect ratio, slugs
tests/             pure-function tests (python -m pytest tests)
```

## Notes

- Model-written SVG is untrusted: it is parsed, and `<script>`, `<foreignObject>`, `<image>`, event handlers and external links are stripped before saving or rendering. Removals are reported in `warnings`. Animation tags are kept only when `animate` is on, and any animation that targets a link or carries an external URL is removed.
- Text uses IBM Plex Sans (installed system-wide on this Mac) with Helvetica/Arial fallback.
- Never `print()` to stdout anywhere in this project: it would corrupt the MCP stream.
