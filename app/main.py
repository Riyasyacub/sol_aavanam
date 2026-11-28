"""Sol Aavanam: speak in Tamil, get a formatted document."""
from contextlib import asynccontextmanager
from pathlib import Path

import httpx
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.correction_api import router as correction_router
from app.documents_api import router as documents_router
from app.transcribe_api import router as transcribe_router

STATIC_DIR = Path(__file__).parent / "static"


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with httpx.AsyncClient() as client:
        app.state.http = client
        yield


app = FastAPI(title="Sol Aavanam", lifespan=lifespan)
app.include_router(transcribe_router)
app.include_router(documents_router)
app.include_router(correction_router)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/", include_in_schema=False)
def main_screen() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/api/status")
def app_status() -> dict:
    """What the UI needs to know. Never returns the key itself."""
    return {"sarvam_key_set": settings.sarvam_key_set}
