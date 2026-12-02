from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse

from .db import init_db
from .rooms import router as rooms_router
from .reservations import router as reservations_router
from .availability import router as availability_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="Meeting Room Booking", lifespan=lifespan)

app.include_router(rooms_router, prefix="/api")
app.include_router(reservations_router, prefix="/api")
app.include_router(availability_router, prefix="/api")


@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse(url="/staff/")


# Serve the frontend last so API routes always take precedence
_frontend = Path(__file__).parent.parent / "frontend"
app.mount("/", StaticFiles(directory=str(_frontend), html=True), name="frontend")
