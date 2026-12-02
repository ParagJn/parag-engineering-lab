from __future__ import annotations

import asyncio
import shutil
import threading
import uuid
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

from . import video
from .config import get_settings
from .detect import DetectError, detect_watermarks

app = FastAPI(title="ClearFrame API")
settings = get_settings()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5270", "http://127.0.0.1:5270"],
    allow_methods=["*"],
    allow_headers=["*"],
)

VIDEO_SUFFIXES = {".mp4", ".mov", ".m4v", ".mkv", ".webm", ".avi"}
JOBS: dict[str, dict] = {}
LOCK = threading.Lock()


@app.on_event("startup")
def clean_work_dir() -> None:
    # Leftovers from a previous run are never needed again.
    for child in settings.work_dir.iterdir():
        shutil.rmtree(child, ignore_errors=True)


def _job(job_id: str) -> dict:
    job = JOBS.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="This video is no longer loaded. Upload it again.")
    return job


def _unique_output(stem: str) -> Path:
    base = settings.downloads_dir / f"{stem}_clean.mp4"
    n = 2
    while base.exists():
        base = settings.downloads_dir / f"{stem}_clean ({n}).mp4"
        n += 1
    return base


@app.get("/api/health")
def health() -> dict:
    ok = bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))
    return {
        "ffmpeg": ok,
        "ica_configured": bool(settings.ibm_ica_endpoint and settings.ibm_ica_api_key),
        "model": settings.ibm_ica_model_id,
        "output_dir": str(settings.downloads_dir),
    }


@app.post("/api/analyze")
async def analyze(file: UploadFile = File(...)) -> dict:
    """Save the upload, sample frames, and ask the model where the watermarks are."""
    try:
        video.require_tools()
    except video.VideoError as err:
        raise HTTPException(status_code=500, detail=str(err)) from err

    name = Path(file.filename or "video").name
    suffix = Path(name).suffix.lower()
    if suffix not in VIDEO_SUFFIXES:
        raise HTTPException(status_code=400, detail=f"Unsupported file type. Use one of: {', '.join(sorted(VIDEO_SUFFIXES))}")

    job_id = uuid.uuid4().hex[:12]
    job_dir = settings.work_dir / job_id
    job_dir.mkdir(parents=True)
    src = job_dir / f"source{suffix}"

    limit = settings.max_upload_gb * 1024**3
    written = 0
    with open(src, "wb") as out:
        while chunk := await file.read(4 * 1024 * 1024):
            written += len(chunk)
            if written > limit:
                out.close()
                shutil.rmtree(job_dir, ignore_errors=True)
                raise HTTPException(status_code=413, detail=f"File is larger than {settings.max_upload_gb} GB.")
            out.write(chunk)

    try:
        info = await asyncio.to_thread(video.probe, src)
        times = video.sample_times(info["duration"], max(1, settings.sample_frames))
        frames = []
        for i, t in enumerate(times):
            frame = job_dir / f"frame_{i}.jpg"
            await asyncio.to_thread(video.extract_frame, src, t, frame)
            frames.append(frame)
        width, height = await asyncio.to_thread(video.image_size, frames[0])
        info.update(width=width, height=height)
        detection = await detect_watermarks(settings, frames, times)
    except (video.VideoError, DetectError) as err:
        shutil.rmtree(job_dir, ignore_errors=True)
        raise HTTPException(status_code=422, detail=str(err)) from err

    with LOCK:
        JOBS[job_id] = {
            "id": job_id, "dir": job_dir, "src": src, "name": name, "info": info,
            "frames": len(frames), "times": times, "watermarks": detection["watermarks"],
            "status": "ready", "progress": 0.0, "output": None, "error": None, "report": None,
        }
    return {
        "job_id": job_id,
        "name": name,
        "info": info,
        "frame_count": len(frames),
        "frame_times": times,
        "watermarks": detection["watermarks"],
        "summary": detection["summary"],
        "model": detection["model"],
    }


@app.get("/api/jobs/{job_id}/frame/{index}")
def frame(job_id: str, index: int) -> FileResponse:
    job = _job(job_id)
    path = job["dir"] / f"frame_{index}.jpg"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Frame not found.")
    return FileResponse(path, media_type="image/jpeg")


class Box(BaseModel):
    x: float
    y: float
    w: float
    h: float


class RemoveRequest(BaseModel):
    boxes: list[Box]


def _run(job: dict, boxes: list[dict]) -> None:
    info = job["info"]
    try:
        vf = video.build_filter(boxes, info["width"], info["height"])
        tmp = job["dir"] / "output.mp4"
        video.run_removal(
            job["src"], tmp, info, vf, settings.video_crf, settings.video_preset,
            job["dir"] / "ffmpeg.log", lambda p: job.__setitem__("progress", p),
        )
        out_w, out_h = video.resolution(tmp)
        same = (out_w, out_h) == (info["width"], info["height"])
        out_path = _unique_output(Path(job["name"]).stem)
        shutil.move(str(tmp), out_path)
        job["output"] = str(out_path)
        job["report"] = {
            "width": out_w, "height": out_h, "same_resolution": same,
            "fps": info["fps"], "size_bytes": out_path.stat().st_size,
        }
        job["progress"] = 100.0
        job["status"] = "done"
    except Exception as err:  # surfaced to the UI
        job["error"] = str(err)
        job["status"] = "error"
    if job["status"] == "done":
        # The upload and frames are no longer needed; on an error they stay so the run can be retried.
        for item in job["dir"].iterdir():
            if item.name != "ffmpeg.log":
                item.unlink(missing_ok=True)


@app.post("/api/jobs/{job_id}/remove")
def remove(job_id: str, body: RemoveRequest) -> dict:
    job = _job(job_id)
    if job["status"] == "running":
        raise HTTPException(status_code=409, detail="Already running.")
    if job["status"] == "done":
        raise HTTPException(status_code=409, detail="This video is already finished.")
    if not body.boxes:
        raise HTTPException(status_code=400, detail="Select at least one watermark to remove.")
    job.update(status="running", progress=0.0, error=None)
    threading.Thread(target=_run, args=(job, [b.model_dump() for b in body.boxes]), daemon=True).start()
    return {"status": "running"}


@app.get("/api/jobs/{job_id}")
def status(job_id: str) -> dict:
    job = _job(job_id)
    return {
        "status": job["status"],
        "progress": round(job["progress"], 1),
        "output": job["output"],
        "error": job["error"],
        "report": job["report"],
    }
