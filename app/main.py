"""Sol Aavanam: speak in Tamil, get a formatted document."""
from contextlib import asynccontextmanager
from pathlib import Path

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app import db
from app.config import settings
from app.correction_api import router as correction_router
from app.documents_api import router as documents_router
from app.flow import build_graph
from app.safety import RateLimiter, SpendingCap, valid_access_code
from app.sessions_api import router as sessions_router
from app.templates_api import router as templates_router
from app.transcribe_api import router as transcribe_router
from app.tts_api import router as tts_router
from app.typists_api import router as typists_router

STATIC_DIR = Path(__file__).parent / "static"


def _estimated_cost_inr(method: str, path: str) -> float:
    if method != "POST":
        return 0.0
    if path == "/api/transcribe":
        return 0.50
    if path in ("/api/correct", "/api/templates/draft", "/api/templates/recommend", "/api/speech/tts") or path.endswith(
        ("/extract", "/session", "/answer")
    ):
        return 0.25
    return 0.0


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with httpx.AsyncClient() as client:
        app.state.http = client
        app.state.flow = build_graph(client)
        app.state.settings = settings
        app.state.db_path = settings.db_path
        db.init_db(settings.db_path)
        app.state.rate_limiter = RateLimiter(settings.rate_limit_per_minute)
        app.state.spending_cap = SpendingCap(settings.daily_spend_cap_inr)
        yield


app = FastAPI(title="Sol Aavanam", lifespan=lifespan)
app.include_router(transcribe_router)
app.include_router(documents_router)
app.include_router(sessions_router)
app.include_router(correction_router)
app.include_router(templates_router)
app.include_router(tts_router)
app.include_router(typists_router)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.middleware("http")
async def guard_and_cache_headers(request: Request, call_next):
    path = request.url.path
    if path.startswith("/api/") and path != "/api/status":
        active_settings = getattr(request.app.state, "settings", settings)
        if not valid_access_code(
            active_settings.access_code, request.headers.get("X-Access-Code")
        ):
            return JSONResponse({"error": "access_code_required"}, status_code=401)
        limiter = getattr(request.app.state, "rate_limiter", None)
        client_ip = request.client.host if request.client else "unknown"
        if limiter and not limiter.allow(client_ip):
            return JSONResponse({"error": "rate_limited"}, status_code=429)
        cost = _estimated_cost_inr(request.method, path)
        cap = getattr(request.app.state, "spending_cap", None)
        if cost > 0 and cap and not cap.can_spend():
            return JSONResponse({"error": "spending_cap_reached"}, status_code=429)
        response = await call_next(request)
        if cost > 0 and cap and response.status_code < 400:
            cap.record(cost)
        return response

    response = await call_next(request)
    if path in ("/", "/templates") or path.startswith("/static/"):
        response.headers.setdefault("Cache-Control", "no-cache")
    return response


@app.get("/", include_in_schema=False)
def main_screen() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/templates", include_in_schema=False)
def templates_index_screen() -> FileResponse:
    return FileResponse(STATIC_DIR / "templates_index.html")


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/api/status")
def app_status(request: Request) -> dict:
    """What the UI needs to know. Never returns the key or access code."""
    active_settings = getattr(request.app.state, "settings", settings)
    return {
        "sarvam_key_set": active_settings.sarvam_key_set,
        "access_code_required": bool(active_settings.access_code),
    }
