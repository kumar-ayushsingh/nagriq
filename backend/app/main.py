from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.database import engine, Base
from app.routes import auth, users, schemes, digilocker

# Create tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="NagrIQ API",
    description="Digital Governance Platform for Indian Government Schemes",
    version="0.1.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify allowed origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(schemes.router)
app.include_router(digilocker.router)


@app.get("/")
def root():
    """Root endpoint"""
    return {
        "message": "Welcome to NagrIQ API",
        "description": "Digital Governance Platform for Indian Government Schemes",
        "version": "0.1.0",
        "docs": "/docs",
        "redoc": "/redoc"
    }


@app.get("/health")
def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "NagrIQ API"
    }
