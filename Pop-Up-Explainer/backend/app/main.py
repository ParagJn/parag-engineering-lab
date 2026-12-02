from __future__ import annotations

import time

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .config import get_settings
from .llm import ContentFilterError, IcaLLM, LLMError
from .prompt import build_messages, example_text, retry_messages
from .scene import SceneError, extract_json, parse_scene, sanitize_scene

app = FastAPI(title="Pop-Up Explainer API")
settings = get_settings()
llm = IcaLLM(settings)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5260", "http://127.0.0.1:5260"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class GenerateRequest(BaseModel):
    concept: str = Field(min_length=3, max_length=300)


@app.get("/api/health")
def health() -> dict:
    return {"ok": True}


@app.get("/api/status")
def status() -> dict:
    """Lets the UI warn up front when IBM ICA credentials are missing."""
    return {"configured": llm.configured, "model": settings.ibm_ica_model_id}


@app.get("/api/example")
def example() -> dict:
    """A ready-made scene (four-stroke engine) that works without any LLM call."""
    try:
        return {"scene": sanitize_scene(extract_json(example_text())), "model": "built-in example", "seconds": 0}
    except SceneError as err:
        raise HTTPException(status_code=500, detail=f"The built-in example is broken: {err}") from err


@app.post("/api/generate")
async def generate(req: GenerateRequest) -> dict:
    concept = " ".join(req.concept.split())
    if len(concept) < 3:
        raise HTTPException(status_code=422, detail="Please enter a concept.")

    started = time.monotonic()
    messages = build_messages(concept)
    try:
        text, model = await llm.complete(messages)
    except ContentFilterError as err:
        raise HTTPException(status_code=422, detail="The model declined this concept. Try rewording it.") from err
    except LLMError as err:
        raise HTTPException(status_code=502, detail=str(err)) from err

    try:
        scene = parse_scene(text)
    except SceneError as first:
        print(f"[scene] first reply rejected: {first}; head={text[:200]!r}", flush=True)
        try:
            text, model = await llm.complete(retry_messages(messages, text, str(first)))
            scene = parse_scene(text)
        except ContentFilterError as err:
            raise HTTPException(status_code=422, detail="The model declined this concept. Try rewording it.") from err
        except LLMError as err:
            raise HTTPException(status_code=502, detail=str(err)) from err
        except SceneError as second:
            print(f"[scene] retry rejected: {second}; head={text[:200]!r}", flush=True)
            raise HTTPException(
                status_code=502,
                detail=f"The model's scene could not be understood ({second}). Try again or simplify the concept.",
            ) from second

    return {"scene": scene, "model": model, "seconds": round(time.monotonic() - started, 1), "concept": concept}
