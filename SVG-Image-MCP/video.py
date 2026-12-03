"""Encode captured frames into MP4 / GIF with ffmpeg."""

import asyncio
import shutil
from pathlib import Path

ANIMATED_FORMATS = ("gif", "mp4")
FPS = 15
MIN_DURATION = 1.0
MAX_DURATION = 10.0
DEFAULT_DURATION = 4.0
MAX_CAPTURE_EDGE = 1280  # longest side of captured frames; keeps big presets quick
GIF_MAX_EDGE = 720  # GIFs are heavy, so they are scaled down further
ENCODE_TIMEOUT = 120


class EncodeError(RuntimeError):
    pass


def ffmpeg_available() -> bool:
    return shutil.which("ffmpeg") is not None


def clamp_duration(seconds: float | None) -> float:
    try:
        value = float(seconds) if seconds is not None else DEFAULT_DURATION
    except (TypeError, ValueError):
        value = DEFAULT_DURATION
    return max(MIN_DURATION, min(MAX_DURATION, value))


def resolve_formats(formats: list[str] | None) -> list[str]:
    keys = [f.strip().lower() for f in (formats or ["gif", "mp4"]) if f and f.strip()]
    unknown = [k for k in keys if k not in ANIMATED_FORMATS]
    if unknown:
        raise ValueError(f"Unknown animated format(s) {unknown}. Available: {list(ANIMATED_FORMATS)}")
    return list(dict.fromkeys(keys)) or ["gif", "mp4"]


def _even(n: float) -> int:
    return max(2, int(round(n / 2)) * 2)


def capture_size(width: int, height: int) -> tuple[int, int]:
    """Frame size for a preset: the preset itself, scaled down so its longest side is <= MAX_CAPTURE_EDGE."""
    scale = min(1.0, MAX_CAPTURE_EDGE / max(width, height))
    return _even(width * scale), _even(height * scale)


def frame_times(duration: float) -> list[float]:
    """Frames cover [0, duration) so the loop point doesn't repeat a frame."""
    count = max(1, round(duration * FPS))
    return [i / FPS for i in range(count)]


async def _run(args: list[str]) -> None:
    proc = await asyncio.create_subprocess_exec(
        *args, stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.PIPE
    )
    try:
        _, err = await asyncio.wait_for(proc.communicate(), timeout=ENCODE_TIMEOUT)
    except asyncio.TimeoutError as e:
        proc.kill()
        raise EncodeError("ffmpeg timed out") from e
    if proc.returncode != 0:
        tail = err.decode("utf-8", "replace").strip().splitlines()[-3:]
        raise EncodeError("ffmpeg failed: " + " | ".join(tail))


async def encode(frames_dir: Path, fmt: str, out_path: Path, width: int, height: int) -> None:
    """frames_dir holds frame_0000.png ...; width/height are the captured frame size."""
    pattern = str(frames_dir / "frame_%04d.png")
    base = ["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", pattern]
    if fmt == "mp4":
        args = base + [
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-movflags", "+faststart",
            "-vf", f"scale={_even(width)}:{_even(height)}", str(out_path),
        ]
    elif fmt == "gif":
        scale = min(1.0, GIF_MAX_EDGE / max(width, height))
        gw, gh = max(2, round(width * scale)), max(2, round(height * scale))
        vf = (
            f"scale={gw}:{gh}:flags=lanczos,split[a][b];"
            "[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4"
        )
        args = base + ["-vf", vf, "-loop", "0", str(out_path)]
    else:
        raise EncodeError(f"unsupported format {fmt}")
    await _run(args)
