# ClearFrame

Upload a video, let Claude Sonnet 5.5 find the watermarks, and get a clean copy saved straight to `~/Downloads`.

## How it works
1. **Load** – the video is uploaded to the local backend. Only a few sampled frames are sent to the model.
2. **Analyse** – ffmpeg pulls 6 full-resolution frames at even intervals; Claude Sonnet 5.5 (via IBM ICA) returns a bounding box for every watermark. Boxes are shown on the frame; untick any you want to keep.
3. **Remove** – ffmpeg's `delogo` filter blends each box from the surrounding pixels. The video is re-encoded with x264 at CRF 14 (visually lossless), same width/height, same frame timing, audio copied when possible.
4. **Save** – `<original name>_clean.mp4` in `~/Downloads`. The result screen confirms the output resolution matches the input.

## Run
```
cp backend/.env.example backend/.env   # then add IBM_ICA_ENDPOINT and IBM_ICA_API_KEY
./start.sh                             # backend 8090, frontend 5270
```
Needs `ffmpeg` (`brew install ffmpeg`).

## Limits
- Output width/height always equals the input. The re-encode is visually lossless, not bit-identical, so file size can differ.
- Removal is interpolation, not true inpainting. Small corner logos and text vanish well; large or busy-background marks may leave a soft blur (the UI warns for those).
- A moving watermark is covered by one box spanning every position, which removes more area than needed.
- Tunables (`SAMPLE_FRAMES`, `VIDEO_CRF`, `VIDEO_PRESET`, `OUTPUT_DIR`) are in `backend/.env.example`.
