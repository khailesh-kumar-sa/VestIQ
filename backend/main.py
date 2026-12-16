"""VESTIQ FastAPI Backend Application Entrypoint."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.config import get_settings
from backend.database import Base, SessionLocal, engine
from backend.routers import (
    admin,
    auth,
    images,
    products,
    recommendations,
    tryon,
    users,
)
from backend.seed import seed_database
from backend.services.cv_analyzer import SKIN_TONE_CATEGORIES
from backend.services.vton import get_vton_capabilities

settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize SQLite schema, directories, and demo seed data on startup."""
    settings.upload_path
    settings.generated_path
    settings.sample_data_path
    settings.models_path
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="VESTIQ API — Intelligence Meets Style",
    description=(
        "AI-powered fashion recommendation and virtual try-on backend for VESTIQ. "
        "Includes JWT authentication, RBAC admin catalogue management, MediaPipe + OpenCV "
        "visual analysis, hybrid Fashion-CLIP recommendations, and interchangeable VTON providers."
    ),
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(images.router)
app.include_router(products.router)
app.include_router(recommendations.router)
app.include_router(tryon.router)
app.include_router(admin.router)


@app.get("/api/health", tags=["System"])
def health_check():
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "tagline": "Intelligence Meets Style",
    }


@app.get("/api/system/capabilities", tags=["System"])
def system_capabilities():
    return {
        "app": settings.APP_NAME,
        "skin_tone_categories": SKIN_TONE_CATEGORIES,
        "vton": get_vton_capabilities(),
        "fashion_embedding_model": settings.FASHION_EMBEDDING_MODEL,
    }
