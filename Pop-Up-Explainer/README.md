# Pop-Up Explainer

Type a concept ("How does a jet engine work?") and get an interactive 3D pop-up book model of it, plus a step-by-step text explanation that is synchronised with the animation.

## Run

```bash
./start.sh
```

- App: http://localhost:5260
- API: http://localhost:8080/docs

Copy `backend/.env.example` to `backend/.env` and fill in the IBM ICA endpoint and key (same variables as the other lab apps). The built-in four-stroke engine example works without it.

## How it works

1. **Backend** (`backend/app/`, FastAPI). `prompt.py` asks the model (IBM ICA) for a JSON *scene*: parts (boxes, cylinders, tubes, spheres, cones, panels), their motions, particle flows and a list of explanation steps. The model never writes code. `scene.py` cleans the JSON (clamps numbers, drops broken links and parents, fixes ids) so a sloppy reply still renders; an unusable reply is retried once with the problem described.
2. **Frontend** (`frontend/src/engine/PopupEngine.js`, plain Three.js). The scene is drawn on an open book. Everything animated is a function of one number `u` (0 to 1, the position in a repeating cycle), so each step can play, loop or freeze any slice of the cycle and the slider can scrub it.
3. **Pop-up effect**: parts spring up from the page (`rise`) or unfold on a hinge (`unfold`) as the story reaches them. Links (rods, belts) are re-aimed between two parts every frame, so connected parts cannot drift apart.

`backend/app/example_scene.json` is both the offline example and the worked example inside the prompt. Edit it to change what the model imitates.

## Ports

Backend 8080, frontend 5260.
