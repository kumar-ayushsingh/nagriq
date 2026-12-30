from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
import logging
import json

from app import config
from app.database import engine, Base
from app.routes import auth, users, schemes, digilocker, applications, chat

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="NagrIQ API",
    description="Digital Governance Platform for Indian Government Schemes",
    version="0.1.0"
)

# Add CORS middleware with explicit allowed origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add request logging middleware (redacts sensitive headers/fields)
@app.middleware("http")
async def log_requests(request: Request, call_next):
    redacted_headers = {
        k: ("<redacted>" if k.lower() in ("authorization", "cookie") else v)
        for k, v in request.headers.items()
    }
    logger.info(f"{request.method} {request.url.path} origin={redacted_headers.get('origin', '-')}")

    if request.method in ["POST", "PUT", "PATCH"]:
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

# Include routers (registered once each)
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(schemes.router)
app.include_router(digilocker.router)
app.include_router(applications.router)
app.include_router(chat.router)


@app.get("/")
def root():
    """Root endpoint"""
    return {
        "message": "Welcome to NagrIQ API",
        "description": "Digital Governance Platform for Indian Government Schemes",
        "version": "0.1.0",
        "demo_mode": config.DEMO_MODE,
        "docs": "/docs",
        "redoc": "/redoc"
    }


@app.get("/health")
def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "NagrIQ API",
        "demo_mode": config.DEMO_MODE,
    }
