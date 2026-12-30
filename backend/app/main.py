import json
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from app import config
from app.database import Base, engine
from app.routes import applications, auth, chat, digilocker, schemes, users
from seed_schemes import seed_schemes

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Repo root contains index.html and assets/ (works both locally and in Docker)
_BACKEND_DIR = Path(__file__).resolve().parent.parent
_FRONTEND_DIR = _BACKEND_DIR.parent
_ASSETS_DIR = _FRONTEND_DIR / "assets"
_INDEX_HTML = _FRONTEND_DIR / "index.html"
_ALLOWED_ROOT_FILES = {"favicon.png", "manifest.json", "sw.js"}


@asynccontextmanager
async def lifespan(_app: FastAPI):
    config.validate_production_config()
    Base.metadata.create_all(bind=engine)
    seed_schemes()
    logger.info(f"NagrIQ started (env={config.ENV}, demo_mode={config.DEMO_MODE})")
    yield


app = FastAPI(
    title="NagrIQ API",
    description="Digital Governance Platform for Indian Government Schemes",
    version="0.1.0",
    debug=False,
    lifespan=lifespan,
)

# Restrict CORS to explicitly configured origins (empty by default in single-service production)
if config.CORS_ORIGINS:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )


@app.middleware("http")
async def log_requests(request: Request, call_next):
    logger.info(f"{request.method} {request.url.path}")
    if not config.IS_PRODUCTION and request.method in ("POST", "PUT", "PATCH"):
        try:
            body = await request.body()
            if body:
                try:
                    data = json.loads(body.decode("utf-8"))
                    if isinstance(data, dict) and "otp" in data:
                        data = {**data, "otp": "<redacted>"}
                    logger.info(f"Body: {data}")
                except (ValueError, UnicodeDecodeError):
                    logger.info("Body: <non-json>")
        except OSError as exc:
            logger.debug(f"Could not read request body: {exc}")

    response = await call_next(request)
    logger.info(f"Response: {request.method} {request.url.path} -> {response.status_code}")
    return response


# Register API routers first
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(schemes.router)
app.include_router(digilocker.router)
app.include_router(applications.router)
app.include_router(chat.router)


@app.get("/health")
def health_check():
    """Health check endpoint verifying database connectivity."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception as exc:
        logger.error(f"Health check DB failure: {exc}")
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"status": "unhealthy", "database": "error"},
        )
    return {
        "status": "healthy",
        "service": "NagrIQ API",
        "database": "ok",
        "demo_mode": config.DEMO_MODE,
    }


@app.get("/api")
def api_info():
    """API metadata endpoint."""
    return {
        "message": "Welcome to NagrIQ API",
        "version": "0.1.0",
        "demo_mode": config.DEMO_MODE,
        "docs": "/docs",
        "redoc": "/redoc",
    }


# Serve built frontend static assets from the same FastAPI service
if _ASSETS_DIR.is_dir():
    app.mount("/assets", StaticFiles(directory=str(_ASSETS_DIR)), name="assets")


@app.get("/", include_in_schema=False)
def serve_index():
    if _INDEX_HTML.is_file():
        return FileResponse(str(_INDEX_HTML), headers={"Cache-Control": "no-store"})
    return {"message": "NagrIQ API running (frontend bundle not found)"}


@app.get("/{full_path:path}", include_in_schema=False)
def serve_spa(full_path: str):
    # Never swallow unknown API or docs routes into index.html
    if full_path.startswith(("api/", "docs", "redoc", "openapi.json")):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not Found")

    # Block path traversal, dotfiles, and backend files
    if ".." in full_path or full_path.startswith((".", "backend")):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")

    if full_path in _ALLOWED_ROOT_FILES:
        candidate = (_FRONTEND_DIR / full_path).resolve()
        if candidate.is_file() and candidate.parent == _FRONTEND_DIR.resolve():
            return FileResponse(str(candidate))
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not Found")

    # Extension-less routes fall back to index.html for SPA refresh
    if "." not in Path(full_path).name and _INDEX_HTML.is_file():
        return FileResponse(str(_INDEX_HTML), headers={"Cache-Control": "no-store"})

    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not Found")
