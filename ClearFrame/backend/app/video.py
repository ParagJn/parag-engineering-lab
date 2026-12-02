"""ffmpeg / ffprobe helpers: probe, sample frames, build the delogo filter, run the re-encode."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path
from typing import Callable

AUDIO_COPY_CODECS = {"aac", "mp3", "ac3", "eac3", "alac"}


class VideoError(RuntimeError):
    pass


def require_tools() -> None:
    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            raise VideoError(f"{tool} is not installed. Run: brew install ffmpeg")


def probe(path: Path) -> dict:
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-print_format", "json", "-show_streams", "-show_format", str(path)],
        capture_output=True, text=True,
    )
    if result.returncode != 0:
        raise VideoError("This file could not be read as a video.")
    data = json.loads(result.stdout or "{}")
    video = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), None)
    if not video:
        raise VideoError("No video stream found in this file.")
    audio = next((s for s in data.get("streams", []) if s.get("codec_type") == "audio"), None)

    duration = float(data.get("format", {}).get("duration") or video.get("duration") or 0)
    fps = 0.0
    m = re.match(r"(\d+)/(\d+)", video.get("avg_frame_rate") or "")
    if m and int(m.group(2)):
        fps = int(m.group(1)) / int(m.group(2))
    return {
        "duration": duration,
        "fps": round(fps, 3),
        "codec": video.get("codec_name"),
        "pix_fmt": video.get("pix_fmt") or "yuv420p",
        "audio_codec": audio.get("codec_name") if audio else None,
        "size_bytes": int(data.get("format", {}).get("size") or path.stat().st_size),
    }


def sample_times(duration: float, count: int) -> list[float]:
    if duration <= 0:
        return [0.0]
    return [round(duration * (i + 0.5) / count, 3) for i in range(count)]


def extract_frame(src: Path, t: float, out: Path) -> None:
    """Full-resolution JPEG of one frame (ffmpeg applies rotation metadata, so this is the displayed orientation)."""
    result = subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", str(src), "-frames:v", "1", "-q:v", "2", str(out)],
        capture_output=True, text=True,
    )
    if result.returncode != 0 or not out.exists():
        raise VideoError(f"Could not read a frame at {t:.1f}s: {result.stderr.strip()[-200:]}")


def box_to_pixels(box: dict, width: int, height: int) -> tuple[int, int, int, int] | None:
    """Normalised box -> pixel box that delogo accepts (strictly inside the frame)."""
    x = max(1, round(box["x"] * width))
    y = max(1, round(box["y"] * height))
    w = min(round(box["w"] * width), width - 1 - x)
    h = min(round(box["h"] * height), height - 1 - y)
    if w < 4 or h < 4:
        return None
    return x, y, w, h


def build_filter(boxes: list[dict], width: int, height: int) -> str:
    parts = []
    for box in boxes:
        px = box_to_pixels(box, width, height)
        if px:
            parts.append("delogo=x={}:y={}:w={}:h={}".format(*px))
    if not parts:
        raise VideoError("None of the selected areas are large enough to remove.")
    return ",".join(parts)


def run_removal(
    src: Path,
    out: Path,
    info: dict,
    vf: str,
    crf: int,
    preset: str,
    log_path: Path,
    on_progress: Callable[[float], None],
) -> None:
    """Re-encode with the delogo filter. Same resolution and frame timing; audio is copied when possible."""
    audio = ["-c:a", "copy"] if info["audio_codec"] in AUDIO_COPY_CODECS else ["-c:a", "aac", "-b:a", "320k"]
    cmd = [
        "ffmpeg", "-v", "error", "-y", "-nostdin", "-i", str(src),
        "-map", "0:v:0", "-map", "0:a?",
        "-vf", vf,
        "-c:v", "libx264", "-preset", preset, "-crf", str(crf),
        "-pix_fmt", "yuv420p",
        "-fps_mode", "passthrough",
        *audio,
        "-map_metadata", "0", "-movflags", "+faststart",
        "-progress", "pipe:1", "-nostats",
        str(out),
    ]
    duration = info["duration"] or 0
    with open(log_path, "w") as log:
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=log, text=True)
        assert proc.stdout is not None
        for line in proc.stdout:
            if line.startswith("out_time_us=") and duration > 0:
                try:
                    on_progress(min(99.0, int(line.split("=", 1)[1]) / 1_000_000 / duration * 100))
                except ValueError:
                    pass
        proc.wait()
    if proc.returncode != 0:
        tail = log_path.read_text(errors="replace").strip()[-400:]
        raise VideoError(f"ffmpeg failed: {tail or 'unknown error'}")


def resolution(path: Path) -> tuple[int, int]:
    """Displayed width/height of the first frame."""
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
         "-of", "csv=p=0:s=x", str(path)],
        capture_output=True, text=True,
    )
    w, h = result.stdout.strip().split("x")
    return int(w), int(h)


def image_size(path: Path) -> tuple[int, int]:
    from PIL import Image

    with Image.open(path) as image:
        return image.width, image.height
